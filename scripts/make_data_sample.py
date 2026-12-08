"""Write small, committed samples of the generated data.

The full CSVs in data/raw and data/processed are gitignored because
data/processed/sessions_clean.csv is over GitHub's 100 MB file limit. This
script writes a reproducible random sample to data/samples/ so the data can be
read on GitHub without running the whole pipeline.

Run after 02_clean_etl.py:

    python scripts/make_data_sample.py
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "processed"
OUT = ROOT / "data" / "samples"
SEED = 42

SPECS = {
    "sessions_sample.csv": ("sessions_clean.csv", 10_000),
    "events_sample.csv": ("events_clean.csv", 50_000),
    "orders_sample.csv": ("orders_clean.csv", 5_000),
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    for out_name, (src_name, n_rows) in SPECS.items():
        df = pd.read_csv(SRC / src_name)
        sample = df.sample(n=min(n_rows, len(df)), random_state=SEED).sort_index()
        sample.to_csv(OUT / out_name, index=False)
        print(f"{out_name:<24} {len(sample):>7,} rows")

    products = pd.read_csv(SRC / "products_clean.csv")
    products.to_csv(OUT / "products.csv", index=False)
    print(f"{'products.csv':<24} {len(products):>7,} rows")

    total = sum(p.stat().st_size for p in OUT.glob("*.csv"))
    print(f"total sample size        {total / (1024 * 1024):>10.2f} MB")


if __name__ == "__main__":
    main()
