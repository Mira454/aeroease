"""Run with the raw_data directory as the first argument to rebuild the lookup."""
from pathlib import Path
import sys
import pandas as pd
import pyarrow.parquet as pq


def build(folder):
    counts = []
    cols = ["Origin", "Dest", "Distance"]
    for name in ["Combined_Flights_2021_optimized.parquet", "Combined_Flights_2022.parquet"]:
        for batch in pq.ParquetFile(folder / name).iter_batches(columns=cols, batch_size=100_000):
            df = batch.to_pandas().dropna()
            df = df[(df.Distance > 0) & (df.Origin.astype(str) != df.Dest.astype(str))]
            counts.append(df.groupby(cols, observed=True).size().reset_index(name="count"))
    totals = pd.concat(counts).groupby(cols, observed=True, as_index=False)["count"].sum()
    # Use the most commonly reported mileage for each direction.
    routes = totals.sort_values(["Origin", "Dest", "count", "Distance"],
                                ascending=[True, True, False, True]).drop_duplicates(["Origin", "Dest"])
    routes[cols].to_csv(Path(__file__).with_name("route_distances.csv"), index=False)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
