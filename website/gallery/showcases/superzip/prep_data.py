"""Prepare data/zips.parquet: the 10,000-zip sample the app displays.

The full superzip CSV (31,713 zips, ~3 MB) was compiled for Charles Murray's
"Coming Apart: The State of White America, 1960-2010" by an R script in
rstudio/shinycoreci-apps and used to live in this repo's top-level examples/.
The app only ever shows a fixed 10,000-row sample of it, so commit just that
sample and download the full CSV (from the last commit that carried it) only
when the parquet needs rebuilding.
"""

from pathlib import Path

import pandas as pd

CSV_URL = "https://raw.githubusercontent.com/posit-dev/py-shinywidgets/356df0d5/examples/superzip/superzip.csv"
DATA = Path(__file__).parent / "data"
OUT = DATA / "zips.parquet"


def main() -> None:
    DATA.mkdir(exist_ok=True)
    zips = pd.read_csv(CSV_URL).sample(n=10_000, random_state=42)
    # 5 decimal places is ~1 m precision; more than a zip centroid needs. The
    # CSV's Rank column is the score's rank, which the app never uses.
    zips = zips.drop(columns="Rank")
    zips = zips.round({"Lat": 5, "Long": 5, "Score": 3, "College": 3, "Income": 3})
    tmp = OUT.with_suffix(".tmp")
    zips.reset_index(drop=True).to_parquet(tmp, index=False, compression="zstd")
    tmp.rename(OUT)
    print(f"{len(zips):,} zips -> {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
