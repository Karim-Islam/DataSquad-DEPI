"""Phase 1 - Bronze: rate-limited daily price extract for 50 tickers.

What it does
  * Reads config/tickers.csv.
  * For each ticker, downloads daily prices from Yahoo Finance (yfinance)
    between --start-date and --run-date (inclusive).
  * Writes one CSV per ticker per run date:
        data/raw/prices/<run_date>/<ticker>.csv        (local copy)
        raw container: prices/<run_date>/<ticker>.csv   (ADLS Gen2, unless --local-only)
    Files are overwritten, so running the same date twice gives the same result (idempotent).
  * Pauses between tickers and retries with exponential backoff (1, 2, 4, 8, 16 s).
  * Logs every attempt to logs/extract_<run_date>.log and uploads that log to raw/logs/.

Usage
  Backfill 2 years :  python extract/extract_prices.py --run-date 2026-12-04 --years-back 2
  Daily run        :  python extract/extract_prices.py --run-date 2026-12-07 --days-back 7
  One ticker test  :  python extract/extract_prices.py --run-date 2026-12-04 --days-back 30 --tickers AAPL --local-only
"""
from __future__ import annotations

import argparse
import csv
import logging
import os
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT_COLUMNS = ["ticker", "trade_date", "open", "high", "low", "close",
               "adj_close", "volume", "extracted_at"]

try:  # .env is optional; inside Airflow the variables come from the container
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

# Blank AZURE_* lines in .env would make DefaultAzureCredential try a service principal and fail.
# Drop them so the `az login` session is used on a laptop.
for _var in ("AZURE_TENANT_ID", "AZURE_CLIENT_ID", "AZURE_CLIENT_SECRET"):
    if not os.environ.get(_var):
        os.environ.pop(_var, None)

PAUSE_SECONDS = float(os.getenv("EXTRACT_PAUSE_SECONDS", "2"))
MAX_ATTEMPTS = int(os.getenv("EXTRACT_MAX_ATTEMPTS", "5"))


# ----------------------------------------------------------------------------- helpers
def setup_logging(run_date: str) -> Path:
    log_dir = ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    log_path = log_dir / f"extract_{run_date}.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(message)s",
        handlers=[logging.FileHandler(log_path, mode="a", encoding="utf-8"),
                  logging.StreamHandler(sys.stdout)],
        force=True,
    )
    # Keep the log readable: hide the Azure SDK's per-request HTTP lines and yfinance chatter.
    for noisy in ("azure", "yfinance", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    return log_path


def read_tickers(only: list[str] | None) -> list[str]:
    with open(ROOT / "config" / "tickers.csv", newline="", encoding="utf-8") as f:
        tickers = [row["ticker"].strip() for row in csv.DictReader(f)]
    if only:
        tickers = [t for t in tickers if t in only]
    return tickers


def fetch_yahoo(ticker: str, start: date, end_inclusive: date) -> pd.DataFrame:
    """Download daily prices for one ticker. Raises on any error so the caller can retry."""
    import yfinance as yf

    raw = yf.Ticker(ticker).history(
        start=start.isoformat(),
        end=(end_inclusive + timedelta(days=1)).isoformat(),  # yfinance 'end' is exclusive
        interval="1d",
        auto_adjust=False,
        actions=False,
        raise_errors=True,
    )
    return normalise(raw, ticker)


def normalise(raw: pd.DataFrame, ticker: str) -> pd.DataFrame:
    """Turn the yfinance frame into our fixed Bronze layout."""
    if raw is None or raw.empty:
        return pd.DataFrame(columns=OUT_COLUMNS)
    df = raw.reset_index()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    date_col = "date" if "date" in df.columns else df.columns[0]
    # Yahoo returns exchange-local timestamps; keep the calendar date only
    df["trade_date"] = pd.to_datetime(df[date_col]).dt.strftime("%Y-%m-%d")
    if "adj_close" not in df.columns:
        df["adj_close"] = df["close"]
    df["ticker"] = ticker
    df["extracted_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    df = df.dropna(subset=["close"])
    df["volume"] = df["volume"].fillna(0).astype("int64")
    return df[OUT_COLUMNS]


def fetch_with_retry(ticker: str, start: date, end: date) -> pd.DataFrame | None:
    """Exponential backoff: wait 1, 2, 4, 8, 16 s between failed attempts."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            df = fetch_yahoo(ticker, start, end)
            logging.info("ticker=%s attempt=%d status=OK rows=%d", ticker, attempt, len(df))
            return df
        except Exception as exc:  # rate limit (HTTP 429), network, empty response...
            wait = 2 ** (attempt - 1) if attempt < MAX_ATTEMPTS else 0
            kind = "RATE_LIMIT" if ("429" in str(exc) or "rate" in str(exc).lower()) else "ERROR"
            logging.warning("ticker=%s attempt=%d status=%s wait=%ss error=%s",
                            ticker, attempt, kind, wait, str(exc)[:200])
            if wait:
                time.sleep(wait)
    logging.error("ticker=%s status=FAILED after %d attempts", ticker, MAX_ATTEMPTS)
    return None


# ----------------------------------------------------------------------------- lake upload
def lake_client():
    """ADLS Gen2 client. Uses `az login` on a laptop, or AZURE_* service principal variables."""
    from azure.identity import DefaultAzureCredential
    from azure.storage.filedatalake import DataLakeServiceClient

    account = os.environ["AZ_STORAGE_ACCOUNT"]
    return DataLakeServiceClient(f"https://{account}.dfs.core.windows.net",
                                 credential=DefaultAzureCredential())


def upload(service, container: str, lake_path: str, local_path: Path) -> None:
    fs = service.get_file_system_client(container)
    with open(local_path, "rb") as f:
        fs.get_file_client(lake_path).upload_data(f, overwrite=True)


# ----------------------------------------------------------------------------- main
def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Rate-limited daily price extract (Bronze).")
    p.add_argument("--run-date", required=True, help="YYYY-MM-DD, last date to include")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--days-back", type=int, default=7,
                   help="daily mode: re-pull this many calendar days (default 7) to catch corrections")
    g.add_argument("--years-back", type=int, help="backfill mode, e.g. 2")
    p.add_argument("--tickers", nargs="*", help="optional subset, e.g. AAPL MSFT")
    p.add_argument("--local-only", action="store_true", help="do not upload to ADLS")
    args = p.parse_args(argv)

    run_date = date.fromisoformat(args.run_date)
    start = (run_date.replace(year=run_date.year - args.years_back) if args.years_back
             else run_date - timedelta(days=args.days_back))
    log_path = setup_logging(args.run_date)
    tickers = read_tickers(args.tickers)
    logging.info("run_date=%s start=%s tickers=%d pause=%ss max_attempts=%d",
                 run_date, start, len(tickers), PAUSE_SECONDS, MAX_ATTEMPTS)

    out_dir = ROOT / "data" / "raw" / "prices" / args.run_date
    out_dir.mkdir(parents=True, exist_ok=True)
    service = None if args.local_only else lake_client()
    raw_container = os.getenv("AZ_RAW_CONTAINER", "raw")

    ok, failed, total_rows = 0, [], 0
    for i, ticker in enumerate(tickers):
        df = fetch_with_retry(ticker, start, run_date)
        if df is None:
            failed.append(ticker)
        else:
            local_file = out_dir / f"{ticker}.csv"
            df.to_csv(local_file, index=False)
            if service:
                upload(service, raw_container, f"prices/{args.run_date}/{ticker}.csv", local_file)
            ok += 1
            total_rows += len(df)
        if i < len(tickers) - 1:
            time.sleep(PAUSE_SECONDS)  # stay polite: one ticker every few seconds

    logging.info("SUMMARY run_date=%s ok=%d failed=%d rows=%d failed_tickers=%s",
                 args.run_date, ok, len(failed), total_rows, ",".join(failed) or "-")
    if service:
        upload(service, raw_container, f"logs/extract_{args.run_date}.log", log_path)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
