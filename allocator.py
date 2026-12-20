"""Independent CPU-only simulation. All readings are in cores at five-minute steps."""
import argparse
import csv
import math
import random
from pathlib import Path
from statistics import quantiles


def percentile(xs, q):
    return quantiles(xs, n=100, method="inclusive")[q-1]


def demo():
    rng = random.Random(42)
    return [[round(min(8, 0.5 + rng.random() + (5 if (t+3*i)%40 < 9 else 0)), 3)
             for t in range(360)] for i in range(12)], [8]*12


def load(folder, count):
    """Read a deterministic subset of fastStorage CSVs on common timestamps."""
    series, limits = [], []
    for path in sorted(Path(folder).rglob("*.csv")):
        values = {}
        with path.open(encoding="utf-8-sig") as stream:
            rows = csv.reader(stream, delimiter=";")
            next(rows, None)
            for row in rows:
                if not row:
                    continue
                stamp, cores, capacity, usage = map(float, row[:4])
                if cores > 0 and capacity > 0 and math.isfinite(usage):
                    values[int(stamp / (1000 if stamp > 1e11 else 1)) // 300] = (min(cores, max(0, cores*usage/capacity)), int(cores))
        if len(values) >= 8000:
            series.append(values)
            limits.append(max(c for _, c in values.values()))
            if len(series) == count: break
    if not series:
        raise ValueError("No usable fastStorage CSV files")
    stamps = sorted(set.intersection(*(set(s) for s in series)))
    if len(stamps) < 30:
        raise ValueError("Need at least 30 common timestamps")
    return [[s[t][0] for t in stamps] for s in series], limits


def pack(history, limits, capacity, joint):
    """Pack by combined historical peak or by fixed 2:1 oversubscription."""
    hosts = []
    for i in sorted(range(len(limits)), key=lambda i: -limits[i]):
        if limits[i] > capacity:
            raise ValueError("VM exceeds physical host capacity")
        options = []
        for j, group in enumerate(hosts):
            if joint:
                load = [sum(row) for row in zip(*(history[k] for k in group))]
                peak = max(a+b for a, b in zip(load, history[i]))
                if peak <= capacity:
                    options.append((peak-max(load), j))
            elif sum(limits[k] for k in group)+limits[i] <= 2*capacity:
                options.append((0, j))
        if options:
            hosts[min(options)[1]].append(i)
        else:
            hosts.append([i])
    return hosts


def evaluate(data, limits, capacity=32):
    n = len(data[0])
    a, b = int(.7*n), int(.85*n)
    errors = [[v[t]-v[t-1] for t in range(a, b)] for v in data]
    margins = [percentile(e, 95) for e in errors]
    for mode in ("peak", "reactive", "persistence+margin"):
        allocated = unmet = waste = misses = 0
        for i, v in enumerate(data):
            peak = max(v[:a])
            window = []
            for t in range(b, n):
                raw = {"peak": peak, "reactive": v[t-1]/.7,
                       "persistence+margin": v[t-1]+margins[i]}[mode]
                window.append(max(1, min(limits[i], math.ceil(raw))))
                size = max(window[-4:])
                allocated += size
                unmet += max(0, v[t]-size)
                waste += max(0, size-v[t])
                misses += v[t] > size
        yield mode, allocated/12, unmet/12, waste/12, misses
    for joint in (False, True):
        groups = pack([v[:b] for v in data], limits, capacity, joint)
        for switch in (False, True):
            energy = overloads = deficit = 0
            for g in groups:
                margin = max(0, percentile([sum(z) for z in zip(*(errors[i] for i in g))],99))
                for t in range(b, n):
                    previous = sum(data[i][t-1] for i in g)
                    on = not switch or previous+margin > 0
                    actual = sum(data[i][t] for i in g)
                    deficit += max(0, actual-capacity*on)
                    overloads += actual > capacity*on
                    if on:
                        energy += (120+180*min(actual/capacity, 1))/12000
            yield ("joint" if joint else "fixed-2:1")+("-idle-off" if switch else "-on"), len(groups), energy, deficit/12, overloads


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", help="directory of extracted fastStorage CSV files")
    p.add_argument("--vms", type=int, default=12)
    args = p.parse_args()
    if args.vms < 1:
        p.error("--vms must be positive")
    try:
        data, limits = load(args.data, args.vms) if args.data else demo()
        print("fastStorage" if args.data else "Synthetic demo", len(data), "VMs", len(data[0]), "steps")
        for index, row in enumerate(evaluate(data, limits)):
            if index == 0:
                print("Policy | allocated core-h | unmet core-h | wasted core-h | violations")
            if index == 3:
                print("Placement | hosts | kWh | unmet core-h | overloaded host steps")
            print(row[0], *(round(x, 4) for x in row[1:]), sep=" | ")
    except (OSError, ValueError) as exc:
        p.error(str(exc))
