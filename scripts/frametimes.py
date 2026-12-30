"""Summarize local MangoHud per-frame CSVs. Use log_interval=0, frametime in ms."""
import argparse
import csv
import math
from pathlib import Path
from statistics import fmean


def summarize(path, budget):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f)
        header = next((row for row in rows if "frametime" in row and "fps" in row), None)
        if not header:
            raise ValueError("missing MangoHud frame header")
        i = header.index("frametime")
        if "elapsed" not in header:
            raise ValueError("missing MangoHud elapsed column (nanoseconds)")
        j = header.index("elapsed")
        first = last = None
        times = []
        for row in rows:
            if not row:
                continue
            if len(row) <= max(i, j):
                raise ValueError(f"truncated row {rows.line_num}")
            t = float(row[i])
            if not math.isfinite(t) or t <= 0:
                raise ValueError(f"bad frame time on row {rows.line_num}")
            stamp = int(row[j])
            if stamp < 0 or (last is not None and stamp <= last):
                raise ValueError(f"invalid elapsed timestamp on row {rows.line_num}")
            if first is None:
                first = stamp
            last = stamp
            times.append(t)
    n = len(times)
    if n < 1000:
        raise ValueError("need at least 1000 frames for the 0.1% tail")
    # MangoHud 0.8.4 logs elapsed ns at the end of each frame. The first
    # frame starts before the first timestamp, so exclude it only here.
    span_ms = (last - first) / 1_000_000
    if not math.isclose(math.fsum(times[1:]), span_ms, rel_tol=0.02):
        raise ValueError("frame times and elapsed time disagree by over 2%, "
                         "check log_interval=0 and capture continuity")
    times.sort()

    def low(divisor):
        # Reciprocal mean frame time over the slowest ceil(n / divisor) frames.
        count = (n + divisor - 1) // divisor
        return 1000 / fmean(times[-count:])

    def percentile(permille):
        return times[(n * permille + 999) // 1000 - 1]

    return (n, sum(times) / 1000, 1000 / fmean(times), low(100), low(1000),
            percentile(500), percentile(990), percentile(999), times[-1],
            100 * sum(t > budget for t in times) / n)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget-ms", required=True, type=float)
    parser.add_argument("logs", type=Path, nargs="+")
    args = parser.parse_args()
    if not math.isfinite(args.budget_ms) or args.budget_ms <= 0:
        parser.error("budget must be finite and positive")
    print("frames seconds avgFPS 1%low 0.1%low p50ms p99ms p99.9ms maxms overBudget% file")
    for path in args.logs:
        try:
            n, *values = summarize(path, args.budget_ms)
        except (OSError, ValueError, csv.Error) as exc:
            parser.error(f"{path}: {exc}")
        print(n, *(f"{x:.3f}" for x in values), path)
