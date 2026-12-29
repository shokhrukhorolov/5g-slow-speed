import csv
from pathlib import Path

RAW = Path("data/raw/5G-production-dataset")
OUT = Path("data/measurements_raw.csv")

files = sorted(p for p in RAW.rglob("*.csv") if "__MACOSX" not in p.parts)
if not files:
    raise SystemExit(f"No CSV files under {RAW}. Did you unzip the dataset there?")

rows = 0
with OUT.open("w", newline="") as out:
    writer = None
    for path in files:
        parts = path.relative_to(RAW).parts
        with path.open(newline="") as f:
            reader = csv.DictReader(f)
            if writer is None:
                header = ["app", "mobility", "trace"] + [c.lower() for c in reader.fieldnames]
                writer = csv.writer(out)
                writer.writerow(header)
            for row in reader:
                writer.writerow([parts[0], parts[1], "/".join(parts), *row.values()])
                rows += 1

print(f"{len(files)} files, {rows} rows -> {OUT}")