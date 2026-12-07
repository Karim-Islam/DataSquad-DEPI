# %% [parameters]
# Phase 2 - Silver: Spark window indicators.
# In Synapse Studio import spark/nb_indicators.ipynb (Develop > + > Import). This cell is the
# PARAMETERS cell: the Synapse pipeline (and Airflow through it) overrides these values.
run_date = "2026-12-04"            # the run being processed (only used for logging here)
storage_account = "<storage account name>"
raw_container = "raw"
curated_container = "curated"

# %%
from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F
from pyspark.sql import types as T

spark = SparkSession.builder.getOrCreate()

RAW_SCHEMA = T.StructType([
    T.StructField("ticker", T.StringType()),
    T.StructField("trade_date", T.DateType()),
    T.StructField("open", T.DoubleType()),
    T.StructField("high", T.DoubleType()),
    T.StructField("low", T.DoubleType()),
    T.StructField("close", T.DoubleType()),
    T.StructField("adj_close", T.DoubleType()),
    T.StructField("volume", T.LongType()),
    T.StructField("extracted_at", T.StringType()),
])

# Column order MUST match raw.indicators in sql/02_raw_tables.sql (COPY INTO maps by position).
OUTPUT_COLUMNS = ["ticker", "trade_date", "open", "high", "low", "close", "adj_close", "volume",
                  "ret", "ma20", "ma50", "vol20", "rsi14", "rn", "is_warm", "extracted_at"]


def latest_version_per_day(prices: DataFrame) -> DataFrame:
    """Daily runs re-pull the last 7 days, so the same ticker+date sits in several run folders.
    Keep the most recently extracted row: this is how a provider's correction wins."""
    w = Window.partitionBy("ticker", "trade_date").orderBy(F.col("extracted_at").desc())
    return (prices.withColumn("_v", F.row_number().over(w))
                  .filter("_v = 1").drop("_v"))


def compute_indicators(prices: DataFrame) -> DataFrame:
    """All windows are ROW based (trading days), never calendar ranges."""
    w = Window.partitionBy("ticker").orderBy("trade_date")
    w20 = w.rowsBetween(-19, 0)
    w50 = w.rowsBetween(-49, 0)
    w14 = w.rowsBetween(-13, 0)

    df = (prices
          .withColumn("prev_close", F.lag("close").over(w))
          .withColumn("ret", F.col("close") / F.col("prev_close") - 1)
          .withColumn("ma20", F.avg("close").over(w20))
          .withColumn("ma50", F.avg("close").over(w50))
          .withColumn("vol20", F.stddev_samp("ret").over(w20))
          .withColumn("chg", F.col("close") - F.col("prev_close"))
          .withColumn("gain", F.when(F.col("chg") > 0, F.col("chg")).otherwise(F.lit(0.0)))
          .withColumn("loss", F.when(F.col("chg") < 0, -F.col("chg")).otherwise(F.lit(0.0)))
          # first row has no previous close -> no gain/loss
          .withColumn("gain", F.when(F.col("prev_close").isNull(), None).otherwise(F.col("gain")))
          .withColumn("loss", F.when(F.col("prev_close").isNull(), None).otherwise(F.col("loss")))
          .withColumn("avg_gain", F.avg("gain").over(w14))
          .withColumn("avg_loss", F.avg("loss").over(w14))
          # simple-average RSI-14 (documented in docs/data_dictionary.md)
          .withColumn("rsi14",
                      F.when(F.col("avg_gain").isNull(), None)
                       .when(F.col("avg_loss") == 0, F.lit(100.0))
                       .otherwise(100 - 100 / (1 + F.col("avg_gain") / F.col("avg_loss"))))
          .withColumn("rn", F.row_number().over(w))
          .withColumn("is_warm", F.col("rn") >= 50))  # first 49 rows: MA50 not yet reliable
    return df.select(*OUTPUT_COLUMNS)


# %%
base_raw = f"abfss://{raw_container}@{storage_account}.dfs.core.windows.net/"
base_cur = f"abfss://{curated_container}@{storage_account}.dfs.core.windows.net/"

raw = (spark.read.option("header", True).schema(RAW_SCHEMA)
       .csv(base_raw + "prices/*/*.csv"))
print(f"run_date={run_date} raw rows (all run folders) = {raw.count()}")

prices = latest_version_per_day(raw)
indicators = compute_indicators(prices)
n = indicators.count()
print(f"distinct ticker+date rows = {n}, tickers = {indicators.select('ticker').distinct().count()}")

# %%
# Quality checks before writing: stop the run instead of publishing bad data.
dups = indicators.groupBy("ticker", "trade_date").count().filter("count > 1").count()
bad_rsi = indicators.filter("rsi14 < 0 OR rsi14 > 100").count()
assert dups == 0, f"{dups} duplicate ticker+date rows"
assert bad_rsi == 0, f"{bad_rsi} rows with RSI outside 0-100"

(indicators.coalesce(4)
 .write.mode("overwrite").parquet(base_cur + "indicators/"))
print(f"wrote {n} rows to {base_cur}indicators/")

# %%
# Show a sample for the report screenshot
display(indicators.filter("ticker = 'AAPL'").orderBy(F.col("trade_date").desc()).limit(10))
