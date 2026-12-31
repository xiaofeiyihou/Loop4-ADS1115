"""Verify the bundled SIMULATED example with Python 3. No board is required."""
import csv
from math import isclose
from pathlib import Path


def check(condition, message):
    if not condition:
        raise ValueError(message)


def expect(row, field, expected):
    value = float(row[field])
    check(isclose(value, expected, abs_tol=1e-6, rel_tol=0),
          f"{row['time_ms']} ms: {field} = {value}, expected {expected}")


def main():
    path = Path(__file__).with_name("Loop4_SIMULATED.csv")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    check(len(rows) == 401, "Example must have 401 frames")
    for i, row in enumerate(rows):
        check(row["model"] == "Loop4" and row["origin"] == "SIMULATED",
              f"Unexpected source at frame {i}")
        check(int(row["time_ms"]) == 200 * i, f"Unexpected time at frame {i}")
        for ch in range(1, 5):
            ma = int(row[f"raw{ch}"]) * 0.00125
            expect(row, f"nom{ch}_mA", ma)
            expect(row, f"I{ch}_mA", ma)
    expect(rows[0], "I1_mA", 11.75)
    print("Loop4 | SIMULATED | 401 frames | 80.0 s")
    for ch in range(1, 5):
        ma = float(rows[0][f"I{ch}_mA"])
        print(f"I{ch}  {ma:.4f} mA  {(ma - 4) / 16:.4%}")


if __name__ == "__main__":
    main()
