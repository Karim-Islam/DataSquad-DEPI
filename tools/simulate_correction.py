"""Phase 8 helper - simulate a data provider correcting a past price.

Writes ONE corrected row to raw/prices/corrections/<ticker>_<date>.csv with a newer
extracted_at. Spark keeps the newest version of each ticker+date, so after one pipeline run
the corrected close flows into Silver and, through the dbt lookback, into Gold.

  python tools/simulate_correction.py --ticker AAPL --date 2026-12-01 --delta 5
  python tools/simulate_correction.py --ticker AAPL --date 2026-12-01 --undo   (after the demo)

Run the pipeline WITHOUT the extract step afterwards (Synapse pl_daily, then dbt build),
or trigger the Airflow DAG: a later extract does not overwrite the corrections folder.
"""
import argparse, io, os, sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

# Blank AZURE_* lines in .env would make DefaultAzureCredential try a service principal and fail.
# Drop them so the `az login` session is used on a laptop.
for _var in ("AZURE_TENANT_ID", "AZURE_CLIENT_ID", "AZURE_CLIENT_SECRET"):
    if not os.environ.get(_var):
        os.environ.pop(_var, None)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ticker", required=True)
    p.add_argument("--date", required=True, help="trade date to correct, YYYY-MM-DD")
    p.add_argument("--delta", type=float, default=5.0, help="amount added to close")
    p.add_argument("--undo", action="store_true", help="delete the correction file")
    a = p.parse_args()

    from azure.identity import DefaultAzureCredential
    from azure.storage.filedatalake import DataLakeServiceClient
    svc = DataLakeServiceClient(f"https://{os.environ['AZ_STORAGE_ACCOUNT']}.dfs.core.windows.net",
                                credential=DefaultAzureCredential())
    fs = svc.get_file_system_client(os.getenv("AZ_RAW_CONTAINER", "raw"))
    target = f"prices/corrections/{a.ticker}_{a.date}.csv"

    if a.undo:
        fs.get_file_client(target).delete_file()
        print(f"deleted {target}; the next run restores the provider's original value")
        return 0

    # find the newest run folder that contains this ticker and date
    folders = sorted({p.name.split("/")[1] for p in fs.get_paths("prices", recursive=True)
                      if p.name.count("/") == 2 and p.name.endswith(f"/{a.ticker}.csv")
                      and "corrections" not in p.name}, reverse=True)
    for folder in folders:
        data = fs.get_file_client(f"prices/{folder}/{a.ticker}.csv").download_file().readall()
        df = pd.read_csv(io.BytesIO(data))
        row = df[df["trade_date"] == a.date]
        if not row.empty:
            break
    else:
        print(f"{a.ticker} {a.date} not found in raw/prices/", file=sys.stderr)
        return 1

    row = row.copy()
    old = float(row["close"].iloc[0])
    row["close"] = old + a.delta
    row["extracted_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    fs.get_file_client(target).upload_data(row.to_csv(index=False).encode(), overwrite=True)
    print(f"{a.ticker} {a.date}: close {old:.2f} -> {old + a.delta:.2f}  (source folder {folder})")
    print(f"wrote raw/{target}. Now run Spark + load + dbt once and run the AFTER queries.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
