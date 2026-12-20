# CloudAllocator

Independent, reduced replication of **Forecast-Driven Allocation, Placement and Power Management of Virtual Machines Using Calibrated Error Margins** by Dhruv Mohanty, Arnav Maggon, Abhishek Tirkey and Rajeev Kumar (NSUT project manuscript). This repository implements a subset from the method description. The original code, trained models and dataset are excluded because redistribution permission was not established.

## Quick start

Python 3.11 or 3.12, standard library only. Tested on Windows with Python 3.12.7. Download and extract the repository, open a terminal in its root and run

```sh
python allocator.py
python -m unittest -v
```

The default demonstration generates 12 synthetic VMs with seed 42 over 360 five-minute intervals. The five tests cover conservation, repeatability, placement, capacity, missing inputs and idle power.

## Real workload

Obtain GWA-T-12 Bitbrains fastStorage from the [Grid Workloads Archive](https://atlarge-research.com/gwa-t-12/) under the provider's terms. Extract the VM CSV files under fastStorage and run

```sh
python allocator.py --data fastStorage --vms 12
```

The reader uses the first 12 eligible files in path order with at least 8,000 valid five-minute bins. It intersects timestamps, derives demand from CPU usage and capacity in MHz, and uses the maximum recorded core count as the ceiling. Missing bins are omitted. Adjacent observations may span gaps.

## Method and measured results

The first 70% sets the static peak. The next 15% calibrates the 95th percentile of persistence errors. The final 15% scores static peak, reactive demand divided by 0.7 and last demand plus the calibrated margin. Allocations are rounded up, bounded by sold cores and stabilized with a four-recommendation maximum.

| Run | Reactive unmet core-hours | Persistence plus margin unmet core-hours |
|---|---:|---:|
| Synthetic demo | 4.8265 | 4.5247 |
| Local fastStorage subset, 12 VMs and 8,597 aligned steps | 0.7370 | 1.0295 |

The predictive policy had larger shortfalls on the real subset. Placement compares fixed 2:1 overcommit with minimizing joint historical peak growth on 32-core hosts. The optional idle-off rule powers down only when the previous aggregate plus a nonnegative 99th-percentile error allowance is zero. Power ranges from 120 to 300 W with capped CPU utilization.

This small simulator does not reproduce the full 150-VM study, XGBoost, ridge, LSTM, migration, RAM constraints or the original web interface. No original allocator package is required. The full study would require authorized access to the authors' implementation and trained artifacts.
