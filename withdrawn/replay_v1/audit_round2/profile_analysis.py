#!/usr/bin/env python3
"""Reviewer round 2, items B6-B9 (read-only analysis).

Reads data/raw/sensor_data.csv and writes ONLY into review_round2/.
Does not call scripts/build_hourly_profile.py, because that script overwrites
results/tables/hourly_profile*.csv.

Timestamp rule matches the pipeline (configs/experiment.yaml:
timezone_policy = localize_naive_clock_value_as_utc): naive -> UTC, no shift.

Each statistic is produced twice:
  full   = all 2,027,520 records (what the pipeline consumes)
  block0 = first 92,160 records only (the unique block; the file is 22 value-identical
           repeats of this block, see replication_check.csv)
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", os.path.join(os.environ.get("TMPDIR", "/tmp"), "mpl"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "review_round2"
RAW = ROOT / "data" / "raw" / "sensor_data.csv"
BLOCK = 92_160
VALUE_COLS = ["Suhu (C)", "Kelembaban (%)", "Tegangan (V)", "Arus (A)", "Daya (W)", "Jumlah Orang"]
P_LIST = [1, 5, 25, 50, 75, 95, 99]


def load() -> pd.DataFrame:
    df = pd.read_csv(RAW)
    ts = pd.to_datetime(df["Timestamp"], format="ISO8601")
    if ts.dt.tz is None:
        ts = ts.dt.tz_localize("UTC")  # naive clock value interpreted as UTC
    else:
        ts = ts.dt.tz_convert("UTC")
    df["ts_utc"] = ts
    df["hour_utc"] = ts.dt.hour
    df["hour_wib"] = ts.dt.tz_convert("Asia/Jakarta").dt.hour  # UTC+7, no DST
    df["date_utc"] = ts.dt.date
    df["date_wib"] = ts.dt.tz_convert("Asia/Jakarta").dt.date
    return df


def replication_check(df: pd.DataFrame) -> pd.DataFrame:
    n = len(df)
    b0 = df[VALUE_COLS].iloc[:BLOCK].to_numpy()
    t0 = df["ts_utc"].iloc[:BLOCK].reset_index(drop=True)
    rows = []
    for k in range(n // BLOCK):
        blk = df.iloc[k * BLOCK:(k + 1) * BLOCK]
        off = blk["ts_utc"].reset_index(drop=True) - t0
        rows.append({
            "block": k,
            "first_ts_utc": blk["ts_utc"].iloc[0],
            "last_ts_utc": blk["ts_utc"].iloc[-1],
            "values_identical_to_block0": bool(np.array_equal(blk[VALUE_COLS].to_numpy(), b0)),
            "ts_offset_vs_block0_min": off.min(),
            "ts_offset_vs_block0_max": off.max(),
        })
    return pd.DataFrame(rows)


def hourly_table(df: pd.DataFrame, hour_col: str) -> pd.DataFrame:
    g = df.groupby(hour_col)
    p = g["Daya (W)"]
    occ = g["Jumlah Orang"]
    t = pd.DataFrame({
        "record_count": g.size(),
        "power_mean_w": p.mean(),
        "power_median_w": p.median(),
        "power_p5_w": p.quantile(0.05),
        "power_p25_w": p.quantile(0.25),
        "power_p75_w": p.quantile(0.75),
        "power_p95_w": p.quantile(0.95),
        "power_max_w": p.max(),
        "occupancy_mean": occ.mean(),
        "occupancy_std": occ.std(ddof=1),
        "occupancy_p25": occ.quantile(0.25),
        "occupancy_p75": occ.quantile(0.75),
        "occupancy_zero_fraction": g["Jumlah Orang"].apply(lambda s: float((s == 0).mean())),
    }).reindex(range(24))
    t.index.name = hour_col
    return t.reset_index()


def overall_percentiles(df: pd.DataFrame, label: str) -> list[dict]:
    p = df["Daya (W)"]
    rows = [{"subset": label, "metric": f"P{q}", "value": float(np.percentile(p, q)), "unit": "W"} for q in P_LIST]
    rows += [
        {"subset": label, "metric": "max", "value": float(p.max()), "unit": "W"},
        {"subset": label, "metric": "count_gt_100W", "value": int((p > 100).sum()), "unit": "records"},
        {"subset": label, "metric": "fraction_gt_100W", "value": float((p > 100).mean()), "unit": "fraction"},
        {"subset": label, "metric": "count_eq_0W", "value": int((p == 0).sum()), "unit": "records"},
        {"subset": label, "metric": "n_records", "value": int(len(p)), "unit": "records"},
    ]
    return rows


def occupancy_variability(df: pd.DataFrame, label: str) -> tuple[pd.DataFrame, list[dict]]:
    per_day = df.groupby("date_utc")["Jumlah Orang"].agg(
        n="size", mean="mean", std=lambda s: s.std(ddof=1), min="min", max="max",
        zero_fraction=lambda s: float((s == 0).mean()),
    ).reset_index()
    per_day.insert(0, "subset", label)
    night_utc = df[df["hour_utc"].between(0, 5)]["Jumlah Orang"]
    night_wib = df[df["hour_wib"].between(0, 5)]["Jumlah Orang"]
    summary = [
        {"subset": label, "metric": "occ_std_overall", "value": float(df["Jumlah Orang"].std(ddof=1))},
        {"subset": label, "metric": "occ_std_of_daily_means", "value": float(per_day["mean"].std(ddof=1))},
        {"subset": label, "metric": "occ_std_of_hourly_means_utc",
         "value": float(df.groupby("hour_utc")["Jumlah Orang"].mean().std(ddof=1))},
        {"subset": label, "metric": "occ_min_overall", "value": int(df["Jumlah Orang"].min())},
        {"subset": label, "metric": "occ_zero_count_overall", "value": int((df["Jumlah Orang"] == 0).sum())},
        {"subset": label, "metric": "occ_zero_count_00_05_UTC", "value": int((night_utc == 0).sum())},
        {"subset": label, "metric": "occ_n_00_05_UTC", "value": int(len(night_utc))},
        {"subset": label, "metric": "occ_min_00_05_UTC", "value": int(night_utc.min())},
        {"subset": label, "metric": "occ_zero_count_00_05_WIB", "value": int((night_wib == 0).sum())},
        {"subset": label, "metric": "occ_n_00_05_WIB", "value": int(len(night_wib))},
        {"subset": label, "metric": "occ_min_00_05_WIB", "value": int(night_wib.min())},
    ]
    return per_day, summary


def vxi_check(df: pd.DataFrame) -> dict:
    diff = (df["Tegangan (V)"] * df["Arus (A)"] - df["Daya (W)"]).abs()
    # rounding bound: I rounded to 0.01 A (+-0.005), P rounded to 0.1 W (+-0.05), V to 0.1 V (+-0.05)
    bound = 0.005 * df["Tegangan (V)"] + 0.05 * df["Arus (A)"] + 0.05
    return {
        "max_abs_diff_w": float(diff.max()),
        "mean_abs_diff_w": float(diff.mean()),
        "share_within_rounding_bound": float((diff <= bound + 1e-9).mean()),
    }


def figure(hourly: pd.DataFrame, path: Path) -> None:
    plt.rcParams.update({"font.size": 11, "axes.titlesize": 12, "axes.labelsize": 11,
                         "xtick.labelsize": 10, "ytick.labelsize": 10})
    color = "#2a6fb0"
    h = hourly["hour_utc"]
    fig, axes = plt.subplots(2, 1, figsize=(7.0, 6.0), sharex=True)
    panels = [
        (axes[0], "power_mean_w", "power_p25_w", "power_p75_w", "Power (W)", "(a) Power by hour of day"),
        (axes[1], "occupancy_mean", "occupancy_p25", "occupancy_p75", "Occupancy (persons)",
         "(b) Occupancy by hour of day"),
    ]
    for ax, mean_c, lo_c, hi_c, ylabel, title in panels:
        ax.fill_between(h, hourly[lo_c], hourly[hi_c], color=color, alpha=0.18, linewidth=0,
                        label="P25–P75")
        ax.plot(h, hourly[mean_c], color=color, linewidth=2, marker="o", markersize=4, label="Mean")
        ax.set_ylabel(ylabel)
        ax.set_title(title, loc="left")
        ax.grid(axis="y", color="#d9d9d9", linewidth=0.6)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.legend(frameon=False, loc="upper right", fontsize=10)
    axes[1].set_xlabel("Hour of day (UTC)")
    axes[1].set_xticks(range(0, 24, 2))
    axes[1].set_xlim(-0.5, 23.5)
    fig.tight_layout()
    fig.savefig(path, dpi=300)
    plt.close(fig)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    df = load()
    b0 = df.iloc[:BLOCK]

    rep = replication_check(df)
    rep.to_csv(OUT / "replication_check.csv", index=False)

    for label, d in (("full", df), ("block0", b0)):
        hourly_table(d, "hour_utc").to_csv(OUT / f"hourly_profile_utc_{label}.csv", index=False)
    hourly_table(df, "hour_wib").to_csv(OUT / "hourly_profile_wib_full.csv", index=False)

    pct = overall_percentiles(df, "full") + overall_percentiles(b0, "block0")
    pd.DataFrame(pct).to_csv(OUT / "power_percentiles.csv", index=False)

    day_frames, summaries = [], []
    for label, d in (("full", df), ("block0", b0)):
        per_day, summ = occupancy_variability(d, label)
        day_frames.append(per_day)
        summaries += summ
    pd.concat(day_frames).to_csv(OUT / "occupancy_per_day.csv", index=False)
    pd.DataFrame(summaries).to_csv(OUT / "occupancy_summary.csv", index=False)

    vx = vxi_check(df)
    pd.DataFrame([vx]).to_csv(OUT / "power_vs_vxi_check.csv", index=False)

    figure(hourly_table(df, "hour_utc"), OUT / "hourly_profile.png")
    figure(hourly_table(b0, "hour_utc"), OUT / "hourly_profile_block0.png")

    print("replication:", int(rep["values_identical_to_block0"].sum()), "/", len(rep))
    print("V*I check:", vx)
    print(pd.DataFrame(pct).to_string(index=False))
    print(pd.DataFrame(summaries).to_string(index=False))


if __name__ == "__main__":
    main()
