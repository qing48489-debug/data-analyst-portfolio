"""Reproducible analysis of UCI Online Retail transactions.

Run from repository root:
    python 01-python-data-analysis/src/analyze.py
"""
from __future__ import annotations
import io
import urllib.request
import zipfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import ttest_ind

ROOT = Path(__file__).resolve().parents[3]
PROJECT = ROOT / "01-python-data-analysis"
RAW_DIR = PROJECT / "data" / "raw"
OUT_DIR = PROJECT / "outputs"
ZIP_URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
ZIP_PATH = RAW_DIR / "online-retail.zip"


def load_data() -> pd.DataFrame:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if not ZIP_PATH.exists():
        print("Downloading dataset from UCI...")
        request = urllib.request.Request(ZIP_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=120) as response:
            ZIP_PATH.write_bytes(response.read())
    with zipfile.ZipFile(ZIP_PATH) as archive:
        candidates = [n for n in archive.namelist() if n.lower().endswith(".xlsx")]
        if not candidates:
            raise FileNotFoundError("No .xlsx workbook found in the UCI archive.")
        with archive.open(candidates[0]) as workbook:
            return pd.read_excel(io.BytesIO(workbook.read()), engine="openpyxl")


def clean_data(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    df = raw.copy()
    df.columns = [str(c).strip() for c in df.columns]
    required = {"InvoiceNo", "StockCode", "Description", "Quantity",
                "InvoiceDate", "UnitPrice", "CustomerID", "Country"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Dataset is missing columns: {sorted(missing)}")
    df["InvoiceNo"] = df["InvoiceNo"].astype(str).str.strip()
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    for col in ["Quantity", "UnitPrice"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    metrics = {
        "raw_rows": int(len(df)),
        "missing_customer_rows": int(df["CustomerID"].isna().sum()),
        "cancellation_rows": int(df["InvoiceNo"].str.upper().str.startswith("C").sum()),
        "nonpositive_quantity_rows": int((df["Quantity"] <= 0).sum()),
        "nonpositive_price_rows": int((df["UnitPrice"] <= 0).sum()),
    }
    df = df.dropna(subset=["InvoiceNo", "InvoiceDate", "Quantity", "UnitPrice",
                           "CustomerID", "StockCode", "Country"])
    df = df[~df["InvoiceNo"].str.upper().str.startswith("C")]
    df = df[(df["Quantity"] > 0) & (df["UnitPrice"] > 0)].copy()
    df["CustomerID"] = df["CustomerID"].astype("int64").astype(str)
    df["Sales"] = df["Quantity"] * df["UnitPrice"]
    df["Month"] = df["InvoiceDate"].dt.to_period("M").astype(str)
    metrics.update({
        "clean_rows": int(len(df)),
        "clean_customers": int(df["CustomerID"].nunique()),
        "clean_invoices": int(df["InvoiceNo"].nunique()),
        "clean_products": int(df["StockCode"].nunique()),
        "clean_countries": int(df["Country"].nunique()),
    })
    return df, metrics


def save_plot(path: Path) -> None:
    plt.tight_layout()
    plt.savefig(path, dpi=160, bbox_inches="tight")
    plt.close()


def run_analysis(df: pd.DataFrame, metrics: dict) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_DIR / "clean_transactions.csv", index=False)

    monthly = df.groupby("Month", as_index=False)["Sales"].sum()
    monthly.to_csv(OUT_DIR / "monthly_sales.csv", index=False)
    plt.figure(figsize=(11, 5))
    plt.plot(monthly["Month"], monthly["Sales"], marker="o")
    plt.xticks(rotation=45, ha="right")
    plt.title("Monthly Revenue (GBP)")
    plt.xlabel("Month")
    plt.ylabel("Revenue (£)")
    save_plot(OUT_DIR / "monthly_sales.png")

    country = (df.groupby("Country", as_index=False)["Sales"].sum()
                 .sort_values("Sales", ascending=False).head(10))
    country.to_csv(OUT_DIR / "top_countries.csv", index=False)
    plt.figure(figsize=(9, 5))
    plt.barh(country["Country"][::-1], country["Sales"][::-1])
    plt.title("Top 10 Countries by Revenue")
    plt.xlabel("Revenue (£)")
    save_plot(OUT_DIR / "top_countries.png")

    product = (df.groupby("Description", as_index=False)["Sales"].sum()
                 .sort_values("Sales", ascending=False).head(20))
    product.to_csv(OUT_DIR / "top_products.csv", index=False)

    invoice = (df.groupby(["InvoiceNo", "CustomerID"], as_index=False)
                 .agg(OrderValue=("Sales", "sum"), InvoiceDate=("InvoiceDate", "min")))
    invoice["IsWeekend"] = invoice["InvoiceDate"].dt.dayofweek >= 5
    weekday = invoice.loc[~invoice["IsWeekend"], "OrderValue"]
    weekend = invoice.loc[invoice["IsWeekend"], "OrderValue"]
    test = ttest_ind(weekday, weekend, equal_var=False, nan_policy="omit")

    snapshot = df["InvoiceDate"].max().normalize() + pd.Timedelta(days=1)
    rfm = (df.groupby("CustomerID")
             .agg(Recency=("InvoiceDate", lambda x: (snapshot - x.max()).days),
                  Frequency=("InvoiceNo", "nunique"), Monetary=("Sales", "sum"))
             .reset_index())
    rfm.to_csv(OUT_DIR / "rfm_customers.csv", index=False)

    summary = {
        **metrics,
        "date_min": str(df["InvoiceDate"].min()),
        "date_max": str(df["InvoiceDate"].max()),
        "total_revenue_gbp": round(float(df["Sales"].sum()), 2),
        "weekday_order_count": int(len(weekday)),
        "weekend_order_count": int(len(weekend)),
        "weekday_mean_order_value": round(float(weekday.mean()), 2),
        "weekend_mean_order_value": round(float(weekend.mean()), 2),
        "welch_t_statistic": float(test.statistic),
        "welch_p_value": float(test.pvalue),
        "rfm_snapshot_date": str(snapshot.date()),
    }
    pd.Series(summary, name="value").to_csv(OUT_DIR / "analysis_summary.csv", header=True)
    print(pd.Series(summary).to_string())
    print(f"\nOutputs saved to: {OUT_DIR}")


def main() -> None:
    raw = load_data()
    clean, metrics = clean_data(raw)
    run_analysis(clean, metrics)


if __name__ == "__main__":
    main()
