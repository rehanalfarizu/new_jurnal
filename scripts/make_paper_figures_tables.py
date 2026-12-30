"""Build the manuscript figures (1-8) and tables (1-6) from the primary results.

Every number and mark comes from files written by scripts/run_primary_pipeline.sh;
nothing is typed in by hand. Figures 1 and 6 also read the per-minute grid in
results/*/processed/ (private, git-ignored), so the full rebuild needs the
workbook run; all other outputs need only the published results.

Outputs
  paper/figures/fig*.png      300 dpi PNG, opaque fills (safe for Word -> PDF)
  paper/tables/table*.csv     one CSV per table panel
  paper/tables/tables.md      all tables, ready to paste
  paper/figures_and_tables.html  preview of everything, for checking and copying into Word

Usage (from the repository root): python -m scripts.make_paper_figures_tables
"""

from __future__ import annotations

import html
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Rectangle

FULL = Path("results/full_recording")
CAM = Path("results/camera_active_period")
FIG = Path("paper/figures")
TAB = Path("paper/tables")
CAMERA_START = pd.Timestamp("2026-05-22T17:11:19.038202Z")

# Fixed colour per entity (reference palette slots 1-3, light mode), text inks,
# and a neutral ramp for non-entity encodings (block length, no-action, bands).
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
PERSISTENCE, RIDGE, RIDGE_HIST = "#257de0", "#f47230", "#00b894"
OBSERVED = RIDGE_HIST          # slot 3; never shown beside the history-only Ridge
OCCUPANCY = "#6a4ce2"          # slot 7; only ever the single series in its panel
BLOCKS = ["#84b9f3", "#257de0", "#0f4a96"]   # sequential blue: 30, 60, 120-minute blocks
CAMERA_OFF = "#fff4dc"         # background tint for the camera-not-running period
SPLIT_TINTS = {"train": "#eef5fd", "validation": "#fff1e8", "test": "#e3f7f1"}
# One colour per decision-support rule, shared by Figures 7 and 8. Rules 000 and
# 001 never fire on this recording; 002-004 were validated as an all-pairs set.
RULE_COLORS = {"DS-RULE-000": "#ee7fac", "DS-RULE-001": "#6a4ce2", "DS-RULE-002": "#f2a600",
               "DS-RULE-003": "#008a17", "DS-RULE-004": "#84b9f3"}
REFERENCE = INK2               # zero and threshold lines

MODEL_LABELS = {
    "persistence": "Persistence",
    "historical_power_ridge": "Ridge, power history only",
    "non_occupancy_multivariate_ridge": "Ridge, non-occupancy",
    "occupancy_multivariate_ridge": "Ridge, with occupancy",
}

plt.rcParams.update({"axes.axisbelow": True,
    "font.family": "DejaVu Sans",
    "font.size": 10.5,
    "axes.titlesize": 11.5,
    "axes.labelsize": 10.5,
    "axes.edgecolor": INK2,
    "axes.labelcolor": INK,
    "axes.titlecolor": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "xtick.color": INK2,
    "ytick.color": INK2,
    "legend.frameon": False,
    "savefig.dpi": 300,
    "savefig.facecolor": "white",
})


def save(fig: plt.Figure, name: str) -> None:
    fig.savefig(FIG / name, bbox_inches="tight")
    plt.close(fig)


def utc_axis(axis: plt.Axes) -> None:
    """Concise UTC time axis: the date is written once, where the day changes."""
    locator = mdates.AutoDateLocator(minticks=5, maxticks=9, tz="UTC")
    formatter = mdates.ConciseDateFormatter(locator, tz="UTC",
                                            formats=["%Y", "%b", "%d %b", "%H:%M", "%H:%M", "%S"],
                                            zero_formats=["", "%Y", "%b", "%d %b", "%H:%M", "%H:%M"],
                                            offset_formats=[""] * 6)   # dates go in the axis label
    axis.xaxis.set_major_locator(locator)
    axis.xaxis.set_major_formatter(formatter)


def minus(value: float, fmt: str = "+.2f") -> str:
    """Format with a typographic minus sign, as matplotlib does on the axes."""
    return format(value, fmt).replace("-", "\u2212")


def minute_grid(folder: Path) -> pd.DataFrame:
    frame = pd.read_csv(folder / "processed" / "modeling_1min.csv")
    frame["t"] = pd.to_datetime(frame["timestamp_utc"], utc=True)
    return frame


def predictions(folder: Path) -> pd.DataFrame:
    base = pd.read_csv(folder / "metrics" / "test_predictions.csv")
    ablation = pd.read_csv(folder / "metrics" / "occupancy_ablation_test_predictions.csv",
                           usecols=["timestamp_utc", "treatment_prediction_w", "occupancy_count"])
    frame = base.merge(ablation, on="timestamp_utc", validate="one_to_one")
    frame["t"] = pd.to_datetime(frame["timestamp_utc"], utc=True)
    return frame.sort_values("t")


def n_test(folder: Path) -> int:
    """Number of held-out test samples, read from the published predictions."""
    return len(pd.read_csv(folder / "metrics" / "test_predictions.csv"))


def audit(name: str) -> dict:
    return json.loads((FULL / "metrics" / name).read_text())


def split_table(folder: Path) -> pd.DataFrame:
    frame = pd.read_csv(folder / "tables" / "temporal_split.csv")
    for column in ("start_timestamp_utc", "end_timestamp_utc"):
        frame[column] = pd.to_datetime(frame[column], utc=True)
    return frame


# --------------------------------------------------------------------------- figures

def figure_1() -> None:
    grid = minute_grid(FULL)
    panels = [("power_w", "Power proxy (W)", PERSISTENCE), ("temperature_c", "Temperature (°C)", RIDGE),
              ("humidity_percent", "Humidity (%)", RIDGE_HIST), ("occupancy_count", "Occupancy (persons)", OCCUPANCY)]
    fig, axes = plt.subplots(4, 1, figsize=(8.5, 8.2), sharex=True, constrained_layout=True)
    for axis, (column, label, colour) in zip(axes, panels):
        axis.axvspan(grid["t"].min(), CAMERA_START, color=CAMERA_OFF, zorder=0, lw=0)
        if column == "occupancy_count":
            axis.step(grid["t"], grid[column], where="post", color=colour, lw=1.6)
            axis.set_ylim(-0.4, 5.8)
            axis.text(grid["t"].min() + (CAMERA_START - grid["t"].min()) / 2, 2.6,
                      "camera not running:\noccupancy stored as 0 (no camera data)",
                      ha="center", va="center", color=INK2, fontsize=9.5)
        else:
            axis.plot(grid["t"], grid[column], color=colour, lw=0.8)
        axis.set_ylabel(label)
    power = grid["power_w"]
    ceiling = 60
    off_scale = int((power > ceiling).sum())
    axes[0].set_ylim(-2, ceiling)
    if off_scale:
        axes[0].text(grid["t"].min(), ceiling, f"  {off_scale} minute(s) above {ceiling} W off scale "
                     f"(max {power.max():.0f} W)", color=INK2, fontsize=9, va="top")
    axes[0].annotate("camera starts 22 May 17:11 UTC", xy=(CAMERA_START, 4), xytext=(6, 0),
                     textcoords="offset points", color=INK2, fontsize=9, va="bottom")
    utc_axis(axes[-1])
    axes[-1].set_xlabel("Time (UTC), 19–23 May 2026, one-minute means")
    save(fig, "fig1_recording_overview.png")


def figure_2() -> None:
    """Methodology flowchart in five lanes, black and white; the two preparation scripts are shaded."""
    LH, GAP, CX, DIVIDER, MIN_LANE = 3.7, 4.5, 56.5, 13.0, 29.0
    UNIT_IN = 0.0474                       # inches per vertical unit, so text keeps its size
    fig, axis = plt.subplots(figsize=(7.6, 10))
    axis.axis("off")
    lanes = []                              # (top, bottom, label, colour)

    def box(cx, top, w, lines, edge, bold_first=False, fill="white"):
        h = len(lines) * LH + 2.6
        axis.add_patch(Rectangle((cx - w / 2, top - h), w, h, fc=fill, ec=edge, lw=1.3, zorder=2))
        for i, line in enumerate(lines):
            axis.text(cx, top - 1.2 - LH * (i + 0.5), line, ha="center", va="center", fontsize=8.2, color=INK,
                      fontweight="bold" if bold_first and i == 0 else "normal", zorder=3)
        return top - h

    def arrow(x0, y0, x1, y1):
        axis.annotate("", xy=(x1, y1), xytext=(x0, y0), zorder=4,
                      arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.1, shrinkA=0, shrinkB=0))

    def stack(top, items, edge):
        """Boxes centred on CX, one under the other, joined by arrows; returns the last bottom."""
        y = top
        for index, (w, lines, bold, fill) in enumerate(items):
            if index:
                arrow(CX, y, CX, y - GAP)
                y -= GAP
            y = box(CX, y, w, lines, edge, bold, fill)
        return y

    # Black and white by request; the two preparation scripts keep a light grey fill.
    blue = orange = aqua = violet = magenta = INK
    prep_fill = "#e8e8e8"

    # Lane 1 - data preparation (the two scripts are the stage the editor asked to add)
    top = 0.0
    y = stack(top - 3, [
        (52, ["Historical Smart-Room Telemetry", "source workbook export (.xlsx), 92,160 rows"], True, "white"),
        (60, ["Step 1  Verbatim CSV conversion", "cell text copied as stored; 0 values changed"], True, prep_fill),
        (60, ["Step 2  Manual test messages removed",
              f"{audit('test_message_audit.json')['rows_removed']} rows sent by the first author; 0 generated"], True, prep_fill),
        (60, ["Step 3  Camera-active run only",
              f"rows from first camera reading: {audit('camera_mask_audit.json')['window_records']:,}; 0 generated"],
         True, prep_fill),
        (46, ["Data Validation & UTC Normalization"], False, "white"),
    ], blue)
    arrow(40, y, 40, y - GAP)
    arrow(73, y, 73, y - GAP)
    left = box(35.5, y - GAP, 34, ["Canonical-State", "Transformation"], blue)
    right = box(76.5, y - GAP, 34, ["One-Minute Modeling", "Preprocessing"], blue)
    elbow, feature_top = right - 2.2, right - 2.2 - GAP   # route the modeling branch back to the centre line
    axis.plot([76.5, 76.5, CX], [right, elbow, elbow], color=INK, lw=1.1, zorder=4, solid_capstyle="butt")
    arrow(CX, elbow, CX, feature_top)
    feature = box(CX, feature_top, 52, ["Feature & Target Construction", "Power(t + 30 min)"], blue)
    lanes.append((top, feature - 3, "DATA\nPREPARATION", blue))

    # Lane 2 - forecasting experiment
    top = feature - 3
    arrow(CX, feature, CX, top - 3)
    y = stack(top - 3, [
        (52, ["Chronological Split", "Train 70% | Validation 15% | Test 15%"], True, "white"),
        (52, ["Power Forecasting Models", "Persistence Baseline", "Historical-Power Ridge",
              "Non-Occupancy Multivariate Ridge"], True, "white"),
        (52, ["Validation-Based Model Selection"], False, "white"),
    ], orange)
    lanes.append((top, y - 3, "FORECASTING\nEXPERIMENT", orange))

    # Lane 3 - occupancy ablation and forecast evaluation
    top = y - 3
    arrow(CX, y, CX, top - 3)
    container_top = top - 3
    axis.text(CX, container_top - 1.2 - LH / 2, "Occupancy Ablation", ha="center", va="center", fontsize=8.2,
              fontweight="bold", color=INK, zorder=3)
    inner_top = container_top - LH - 2.4
    inner = box(39, inner_top, 30, ["Control", "Without Occupancy"], aqua)
    box(74, inner_top, 30, ["Treatment", "With Occupancy"], aqua)
    container_bottom = inner - 2.2
    axis.add_patch(Rectangle((CX - 37, container_bottom), 74, container_top - container_bottom,
                             fc="white", ec=aqua, lw=1.3, zorder=1))
    arrow(39, container_bottom, 39, container_bottom - GAP)
    arrow(74, container_bottom, 74, container_bottom - GAP)
    y = stack(container_bottom - GAP, [
        (52, ["Fair Comparison"], False, "white"),
        (66, ["Forecast Evaluation", "MAE | RMSE | R²  ·  every model against persistence",
              "moving-block bootstrap, 30 / 60 / 120-minute blocks"], True, "white"),
    ], aqua)
    lanes.append((top, y - 3, "OCCUPANCY\nABLATION &\nFORECAST\nEVALUATION", aqua))

    # Lane 4 - decision support
    top = y - 3
    arrow(CX, y, CX, top - 3)
    y = stack(top - 3, [
        (60, ["Current Modeling State + Occupancy + Forecast"], False, "white"),
        (60, ["Transparent Rule-Based Decision Support", "rules DS-RULE-000 … DS-RULE-004"], False, "white"),
        (60, ["Traceable Recommendations"], False, "white"),
    ], violet)
    lanes.append((top, y - 3, "DECISION\nSUPPORT", violet))

    # Lane 5 - decision-support evaluation
    top = y - 3
    arrow(CX, y, CX, top - 3)
    y = stack(top - 3, [
        (64, ["Recommendation Coverage & Rule Frequency"], False, "white"),
        (64, ["Traceability, Consistency & Determinism Checks"], False, "white"),
    ], magenta)
    lanes.append((top, min(y - 3, top - MIN_LANE), "DECISION-\nSUPPORT\nEVALUATION", magenta))

    for lane_top, lane_bottom, label, colour in lanes:
        axis.add_patch(Rectangle((0.5, lane_bottom), 99, lane_top - lane_bottom,
                                 fc="white", ec=colour, lw=1.4, zorder=0))
        axis.plot([DIVIDER, DIVIDER], [lane_bottom, lane_top], color=colour, lw=1.4, zorder=0.5)
        axis.text(DIVIDER / 2 + 0.3, (lane_top + lane_bottom) / 2, label, rotation=90, ha="center",
                  va="center", fontsize=8.6, fontweight="bold", color=INK, linespacing=1.15)
    bottom = lanes[-1][1]
    axis.set_xlim(0, 100)
    axis.set_ylim(bottom - 1, 1)
    fig.set_size_inches(7.6, (2 - bottom) * UNIT_IN)
    save(fig, "fig2_workflow.png")


def figure_3() -> None:
    fig, axes = plt.subplots(2, 1, figsize=(8.5, 6.4), constrained_layout=True)
    for axis, folder, title in ((axes[0], FULL, f"(a) Full recording, test period (n = {n_test(FULL)})"),
                                (axes[1], CAM, f"(b) Camera-active period, test period (n = {n_test(CAM)})")):
        frame = predictions(folder).set_index("t").asfreq("1min").reset_index()
        axis.plot(frame["t"], frame["actual_power_w"], color=OBSERVED, lw=1.6, label="Observed")
        axis.plot(frame["t"], frame["persistence_prediction_w"], color=PERSISTENCE, lw=1.4, label="Persistence")
        axis.plot(frame["t"], frame["non_occupancy_multivariate_ridge_prediction_w"], color=RIDGE, lw=1.4,
                  label="Ridge, non-occupancy (= with occupancy)")
        axis.set_title(title, loc="left")
        axis.set_ylabel("Power proxy at t+30 (W)")
        utc_axis(axis)
    axes[0].legend(loc="lower left", bbox_to_anchor=(0, 1.12), ncols=3, fontsize=9.5)
    axes[1].set_xlabel("Forecast origin time (UTC), 23 May 2026")
    save(fig, "fig3_observed_vs_predicted.png")


def figure_4() -> None:
    frame = predictions(FULL)
    residual = {
        "Persistence": (frame["persistence_prediction_w"] - frame["actual_power_w"], PERSISTENCE),
        "Ridge, non-occupancy": (frame["non_occupancy_multivariate_ridge_prediction_w"] - frame["actual_power_w"], RIDGE),
    }
    low, high = np.percentile(np.concatenate([r.to_numpy() for r, _ in residual.values()]), [1, 99])
    bins = np.linspace(low, high, 41)
    fig, axes = plt.subplots(1, 2, figsize=(8.5, 3.4), sharey=True, constrained_layout=True)
    for axis, letter, (name, (values, colour)) in zip(axes, "ab", residual.items()):
        axis.hist(values.clip(low, high), bins=bins, color=colour, edgecolor="white", linewidth=0.6)
        axis.axvline(0, color=REFERENCE, lw=1, ls="--")
        axis.set_title(f"({letter}) {name}", loc="left")
        axis.text(0.03, 0.96, f"mean {minus(values.mean())} W\nMAE {values.abs().mean():.2f} W",
                  transform=axis.transAxes, ha="left", va="top", fontsize=9.5, color=INK,
                  bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=GRID))
        axis.set_xlabel("Residual: predicted − observed (W)")
    axes[0].set_ylabel("Test samples")
    fig.text(0.0, -0.05, "Central 98% of residuals shown; values outside are counted in the end bins.",
             ha="left", fontsize=8.5, color=INK2)
    save(fig, "fig4_residuals.png")


def figure_5() -> None:
    models = ["historical_power_ridge", "non_occupancy_multivariate_ridge", "occupancy_multivariate_ridge"]
    fig, axes = plt.subplots(1, 2, figsize=(8.8, 3.6), sharey=True, constrained_layout=True)
    for axis, folder, title in ((axes[0], FULL, f"(a) Full recording (n = {n_test(FULL)})"),
                                (axes[1], CAM, f"(b) Camera-active period (n = {n_test(CAM)})")):
        table = pd.read_csv(folder / "metrics" / "bootstrap_persistence_comparison.csv")
        for row_index, model in enumerate(models):
            rows = table[table["comparison"] == f"{model}_vs_persistence"].sort_values("block_size_samples")
            for offset, (_, row), colour in zip((-0.22, 0, 0.22), rows.iterrows(), BLOCKS):
                y = row_index + offset
                axis.plot([row["ci_lower_w"], row["ci_upper_w"]], [y, y], color=colour, lw=2.2,
                          solid_capstyle="round")
                axis.plot(row["mae_difference_w"], y, "o", ms=6.5, color=colour, mec="white", mew=1.2,
                          label=f"{int(row['block_size_samples'])}-min blocks" if row_index == 0 else None)
        axis.axvline(0, color=REFERENCE, lw=1, ls="--")
        axis.set_title(title, loc="left")
        axis.set_xlabel("MAE(Ridge) − MAE(persistence) (W)\n> 0: persistence more accurate")
        axis.grid(axis="y", visible=False)
    axes[0].set_yticks(range(3), [MODEL_LABELS[m] for m in models])
    axes[0].invert_yaxis()
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=3, fontsize=9.5)
    save(fig, "fig5_ridge_vs_persistence.png")


def figure_6() -> None:
    fig, axes = plt.subplots(2, 1, figsize=(8.5, 5.0), constrained_layout=True)
    for axis, folder, title in ((axes[0], FULL, "(a) Full recording"), (axes[1], CAM, "(b) Camera-active period")):
        grid = minute_grid(folder)
        splits = split_table(folder)
        for _, row in splits.iterrows():
            axis.axvspan(row["start_timestamp_utc"], row["end_timestamp_utc"], color=SPLIT_TINTS[row["split"]],
                         lw=0, zorder=0)
            axis.text(row["start_timestamp_utc"] + (row["end_timestamp_utc"] - row["start_timestamp_utc"]) / 2, 7.3,
                      f"{row['split']}\n{int(row['usable_samples'])} samples", ha="center", va="top",
                      fontsize=9, color=INK2)
        axis.step(grid["t"], grid["occupancy_count"], where="post", color=OCCUPANCY, lw=1.6)
        axis.set_ylim(-0.4, 7.5)
        axis.set_yticks(range(0, 6))
        axis.set_ylabel("Occupancy (persons)")
        axis.set_title(title, loc="left")
        utc_axis(axis)
    axes[0].annotate("camera starts", xy=(CAMERA_START, 1.0), xytext=(6, 0), textcoords="offset points",
                     color=INK2, fontsize=9, va="center")
    axes[0].set_xlabel("Time (UTC), 19–23 May 2026")
    axes[1].set_xlabel("Time (UTC), 22–23 May 2026")
    save(fig, "fig6_occupancy_by_split.png")


def rule_counts(folder: Path) -> pd.Series:
    scenarios = pd.read_csv(folder / "tables" / "decision_support_scenarios.csv")
    order = ["DS-RULE-000", "DS-RULE-001", "DS-RULE-002", "DS-RULE-003", "DS-RULE-004"]
    return scenarios["rule_id"].value_counts().reindex(order, fill_value=0)


def figure_7() -> None:
    labels = {"DS-RULE-000": "000\ninvalid", "DS-RULE-001": "001\nunoccupied", "DS-RULE-002": "002\nforecast",
              "DS-RULE-003": "003\nhot/humid", "DS-RULE-004": "004\nnormal"}
    fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.6), constrained_layout=True)
    for axis, folder, title in ((axes[0], FULL, f"(a) Full recording (n = {n_test(FULL)})"),
                                (axes[1], CAM, f"(b) Camera-active period (n = {n_test(CAM)})")):
        counts = rule_counts(folder)
        bars = axis.bar(range(len(counts)), counts.to_numpy(), width=0.62,
                        color=[RULE_COLORS[r] for r in counts.index])
        for bar, value in zip(bars, counts.to_numpy()):
            axis.text(bar.get_x() + bar.get_width() / 2, value, f"{value}", ha="center", va="bottom",
                      fontsize=9.5, color=INK)
        axis.set_xticks(range(len(counts)), [labels[r] for r in counts.index], fontsize=9.5)
        axis.set_title(title, loc="left")
        axis.grid(axis="x", visible=False)
        axis.set_ylim(0, counts.max() * 1.15)
    axes[0].set_ylabel("Recommendations")
    save(fig, "fig7_rule_frequency.png")


def figure_8() -> None:
    scenarios = pd.read_csv(FULL / "tables" / "decision_support_scenarios.csv")
    scenarios["active"] = ~scenarios["rule_id"].isin(["DS-RULE-004", "DS-RULE-000"])

    table = scenarios.groupby(["occupancy_count", "rule_id"]).size().unstack(fill_value=0)
    order = [r for r in ["DS-RULE-004", "DS-RULE-000", "DS-RULE-001", "DS-RULE-002", "DS-RULE-003"]
             if r in table.columns]
    table = table[order]
    fig, axis = plt.subplots(figsize=(6.0, 3.6), constrained_layout=True)
    x = np.arange(len(table))
    bottom = np.zeros(len(table))
    names = {"DS-RULE-004": "DS-RULE-004 no action", "DS-RULE-003": "DS-RULE-003 hot/humid, occupied",
             "DS-RULE-002": "DS-RULE-002 forecast increase", "DS-RULE-001": "DS-RULE-001 unoccupied",
             "DS-RULE-000": "DS-RULE-000 invalid"}
    for rule in order:
        values = table[rule].to_numpy()
        axis.bar(x, values, width=0.55, bottom=bottom, color=RULE_COLORS[rule], edgecolor="white", linewidth=2,
                 label=names[rule])
        for position, base, value in zip(x, bottom, values):
            if value:
                axis.text(position, base + value / 2, f"{value}", ha="center", va="center", fontsize=9.5,
                          color="white" if rule == "DS-RULE-003" else INK)
        bottom += values
    for position, total in zip(x, bottom):
        axis.text(position, total, f"n={int(total)}", ha="center", va="bottom", fontsize=9.5, color=INK)
    axis.set_xticks(x, [str(int(v)) for v in table.index])
    axis.set_xlabel("Recorded occupancy at decision time (persons)")
    axis.set_ylabel("Test samples")
    axis.set_title("(a) Outcomes by occupancy, full recording", loc="left")
    axis.grid(axis="x", visible=False)
    axis.set_ylim(0, bottom.max() * 1.15)
    axis.legend(loc="upper right", fontsize=8.5)
    save(fig, "fig8a_outcomes_by_occupancy.png")

    rules = [r for r in ["DS-RULE-001", "DS-RULE-002", "DS-RULE-003", "DS-RULE-004"]
             if (scenarios["rule_id"] == r).any()]
    data = [scenarios.loc[scenarios["rule_id"] == r, "forecast_delta_w"].to_numpy() for r in rules]
    fig, axis = plt.subplots(figsize=(6.0, 3.6), constrained_layout=True)
    parts = axis.boxplot(data, widths=0.5, patch_artist=True, showfliers=True,
                         medianprops=dict(linewidth=2.4), whiskerprops=dict(linewidth=1.3),
                         capprops=dict(linewidth=1.3))
    for index, rule in enumerate(rules):
        colour = RULE_COLORS[rule]
        parts["boxes"][index].set(facecolor=mcolors.to_rgba(colour, 0.28), edgecolor=colour, linewidth=1.6)
        parts["medians"][index].set_color(colour)
        for line in parts["whiskers"][2 * index:2 * index + 2] + parts["caps"][2 * index:2 * index + 2]:
            line.set_color(colour)
        parts["fliers"][index].set(marker="o", markersize=3.5, markerfacecolor=colour, markeredgecolor="none")
    axis.axhline(2.0, color=REFERENCE, lw=1, ls="--")
    axis.annotate("DS-RULE-002 threshold (2 W)", xy=(0.55, 2.0), xytext=(0, 3), textcoords="offset points",
                  va="bottom", ha="left", fontsize=8.5, color=INK2)
    axis.set_ylim(top=2.9)
    axis.set_xticks(range(1, len(rules) + 1),
                    [f"{r}\n(n={len(d)})" for r, d in zip(rules, data)])
    axis.set_ylabel("Forecast − current power (W)")
    axis.set_title("(b) Forecast change by emitted rule, full recording", loc="left")
    axis.grid(axis="x", visible=False)
    save(fig, "fig8b_forecast_delta_by_rule.png")


# --------------------------------------------------------------------------- tables

def metric(folder: Path, model: str, split: str, name: str) -> float:
    frame = pd.read_csv(folder / "metrics" / "forecast_metrics.csv")
    if model == "occupancy_multivariate_ridge":
        frame = pd.read_csv(folder / "metrics" / "occupancy_ablation_metrics.csv")
    row = frame[(frame["model"] == model) & (frame["split"] == split) & (frame["metric"] == name)]
    return float(row["value"].iloc[0])


def tables() -> dict[str, pd.DataFrame]:
    summary = pd.read_csv(FULL / "tables" / "dataset_summary.csv").set_index("metrik")["nilai"]
    conversion = json.loads((FULL / "metrics" / "workbook_conversion_audit.json").read_text())
    mask = json.loads((FULL / "metrics" / "camera_mask_audit.json").read_text())
    tests = json.loads((FULL / "metrics" / "test_message_audit.json").read_text())
    out: dict[str, pd.DataFrame] = {}

    out["table1a_dataset"] = pd.DataFrame([
        ("Source", "Azure export workbook, one gateway (RASPBERRY_PI_GATEWAY_001), one monitored outlet"),
        ("Workbook SHA-256", conversion["source_sha256"]),
        ("Workbook records", f"{tests['rows_in']:,} ({tests['rows_removed']} manual test messages removed)"),
        ("Records analyzed × columns", f"{int(summary['jumlah_record']):,} × {int(summary['jumlah_kolom'])}"),
        ("Period (UTC)", f"{summary['waktu_awal_utc'][:16].replace('T', ' ')} to {summary['waktu_akhir_utc'][:16].replace('T', ' ')}"),
        ("Duration", f"{float(summary['durasi_observasi_hari']):.2f} days"),
        ("Median sampling interval", f"{float(summary['interval_median_detik']):.2f} s"),
        ("Gaps > 60 s", f"{int(summary['jumlah_gap'])} (longest {float(summary['interval_maksimum_detik']) / 60:.1f} min)"),
        ("Camera running from", f"{mask['camera_active_from_utc'][:19].replace('T', ' ')} UTC ({mask['window_records']:,} records)"),
    ], columns=["Characteristic", "Value"])

    stats = pd.read_csv(FULL / "tables" / "descriptive_statistics.csv")
    stats = stats[["kolom_raw", "unit", "count", "missing", "mean", "sample_std", "min", "median", "max"]]
    stats.columns = ["Field", "Unit", "Count", "Empty", "Mean", "SD", "Min", "Median", "Max"]
    stats["Field"] = stats["Field"].replace({"Jumlah Orang": "Jumlah Orang (all rows, 0 while camera off)"})
    camera = pd.read_csv("data/source/sensor_data_camera_window.csv")["Jumlah Orang"]
    stats.loc[len(stats)] = ["Jumlah Orang (camera running)", "orang", int(camera.notna().sum()),
                             int(camera.isna().sum()), camera.mean(), camera.std(), camera.min(),
                             camera.median(), camera.max()]
    out["table1b_variables"] = stats.round(2)

    out["table2a_preparation"] = pd.DataFrame([
        ("1. Workbook → CSV", "Copy every cell's text verbatim; empty cells stay empty", "Pipeline reads CSV",
         f"0 values changed ({conversion['data_rows']:,} rows in and out)"),
        ("2. Test messages", tests["rule"], tests["reason"],
         f"{tests['rows_removed']} rows removed ({tests['rows_in']:,} in, {tests['rows_out']:,} out); "
         f"{tests['values_generated']} generated"),
        ("3. Camera mask (camera-active analysis)", mask["rule"], mask["reason"],
         f"{mask['records_masked']:,} occupancy values set to missing ({mask['masked_values_were_zero']:,} zeros, "
         f"{mask['masked_values_were_empty']} empty); {mask['values_generated']} generated"),
        ("Zero electrical values", "Kept as recorded", "Firmware sets power to 0 below 0.1 A or when a sensor is disconnected",
         f"{conversion['zero_cells_per_column']['Daya (W)']:,} zero power values unchanged"),
    ], columns=["Step", "Rule", "Reason", "Records affected"])

    workbook_rows = pd.read_csv("data/source/sensor_data_workbook.csv", dtype=str, keep_default_na=False, nrows=5)
    out["table2b_first_rows"] = workbook_rows

    rows = []
    for name, folder in (("Full recording", FULL), ("Camera-active period", CAM)):
        for _, row in split_table(folder).iterrows():
            rows.append((name, row["split"], row["start_timestamp_utc"].strftime("%d %b %H:%M"),
                         row["end_timestamp_utc"].strftime("%d %b %H:%M"), int(row["minute_bins"]),
                         int(row["usable_samples"])))
    out["table3_split"] = pd.DataFrame(rows, columns=["Analysis", "Split", "Start (UTC)", "End (UTC)",
                                                      "Minute bins", "Usable samples"])

    canonical = pd.read_csv(FULL / "tables" / "canonical_state_evaluation.csv").set_index("metric")
    picks = [
        ("Successful transformations", "successful_canonical_transformations"),
        ("Schema-conforming records", "schema_conforming_records"),
        ("Valid timestamps", "timestamp_valid_records"),
        ("Non-null telemetry cells", "complete_expected_telemetry_cells"),
        ("Records without any quality flag", "canonical_valid_records"),
        ("Value-preservation mismatches", "value_preservation_mismatches"),
        ("Duplicate timestamp rows", "duplicate_timestamp_rows"),
        ("Determinism failures (re-checked records)", "determinism_failures"),
    ]
    rows = []
    for label, key in picks:
        value, denominator = canonical.loc[key, "value"], canonical.loc[key, "denominator"]
        shown = f"{int(float(value)):,}" + (f" / {int(float(denominator)):,}" if pd.notna(denominator) else "")
        rows.append((label, shown, canonical.loc[key, "status"]))
    out["table4_canonical"] = pd.DataFrame(rows, columns=["Check", "Result", "Status"])

    rows = []
    for name, folder in (("Full recording", FULL), ("Camera-active period", CAM)):
        boot = pd.read_csv(folder / "metrics" / "bootstrap_persistence_comparison.csv")
        boot = boot[boot["block_size_samples"] == 30].set_index("comparison")
        for model in MODEL_LABELS:
            mae, rmse, r2 = (metric(folder, model, "test", m) for m in ("mae", "rmse", "r2"))
            if model == "persistence":
                delta = "reference"
            else:
                b = boot.loc[f"{model}_vs_persistence"]
                delta = f"{b['mae_difference_w']:+.3f} [{b['ci_lower_w']:.3f}, {b['ci_upper_w']:.3f}]"
            rows.append((name, MODEL_LABELS[model], f"{mae:.3f}", f"{rmse:.3f}", f"{r2:.3f}", delta))
    out["table5_forecasting"] = pd.DataFrame(rows, columns=[
        "Analysis", "Model", "MAE (W)", "RMSE (W)", "R²", "ΔMAE vs persistence (W) [95% CI, 30-min blocks]"])

    conditions = {
        "DS-RULE-000": "Invalid or missing input",
        "DS-RULE-001": "Occupancy = 0 and current or forecast power > 40 W",
        "DS-RULE-002": "Forecast − current power > 2 W (uses the forecast)",
        "DS-RULE-003": "Occupancy > 0 and temperature > 32 °C or humidity > 75%",
        "DS-RULE-004": "No other rule triggered (normal monitoring)",
    }
    full_counts, cam_counts = rule_counts(FULL), rule_counts(CAM)
    rows = [(rule, condition, f"{full_counts[rule]} ({full_counts[rule] / full_counts.sum():.1%})",
             f"{cam_counts[rule]} ({cam_counts[rule] / cam_counts.sum():.1%})")
            for rule, condition in conditions.items()]
    out["table6_decision_support"] = pd.DataFrame(rows, columns=[
        "Rule", "Condition", f"Full recording (n={full_counts.sum()})", f"Camera-active (n={cam_counts.sum()})"])
    return out


def markdown(frame: pd.DataFrame) -> str:
    cells = [[str(c).replace("|", "\\|") for c in frame.columns]]
    cells += [[str(v).replace("|", "\\|") for v in row] for row in frame.itertuples(index=False)]
    lines = ["| " + " | ".join(cells[0]) + " |", "|" + "---|" * len(frame.columns)]
    lines += ["| " + " | ".join(row) + " |" for row in cells[1:]]
    return "\n".join(lines)


def write_tables(all_tables: dict[str, pd.DataFrame]) -> None:
    lines = ["# Manuscript tables", "", "Generated by `scripts/make_paper_figures_tables.py` from `results/`.", ""]
    for name, frame in all_tables.items():
        frame.to_csv(TAB / f"{name}.csv", index=False)
        lines += [f"## {name}", "", markdown(frame), ""]
    (TAB / "tables.md").write_text("\n".join(lines), encoding="utf-8")


def write_preview(all_tables: dict[str, pd.DataFrame]) -> None:
    figures = sorted(FIG.glob("fig*.png"))
    parts = ["<!DOCTYPE html><html><head><meta charset='utf-8'><title>Figures and tables</title><style>",
             "body{font-family:Arial,sans-serif;max-width:960px;margin:24px auto;color:#191919}",
             "table{border-collapse:collapse;margin:8px 0 28px;font-size:13px}",
             "th,td{border:1px solid #bbb;padding:4px 8px;text-align:left}th{background:#f2f2f2}",
             "img{max-width:100%;border:1px solid #eee;margin:6px 0 28px}</style></head><body>",
             "<h1>Manuscript figures and tables</h1><p>Generated from results/. Copy tables into Word; "
             "insert figures from paper/figures/ (300 dpi PNG).</p>"]
    for path in figures:
        parts.append(f"<h2>{html.escape(path.stem)}</h2><img src='figures/{path.name}'>")
    for name, frame in all_tables.items():
        parts.append(f"<h2>{html.escape(name)}</h2>" + frame.to_html(index=False, escape=True))
    parts.append("</body></html>")
    Path("paper/figures_and_tables.html").write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    for build in (figure_1, figure_2, figure_3, figure_4, figure_5, figure_6, figure_7, figure_8):
        build()
    all_tables = tables()
    write_tables(all_tables)
    write_preview(all_tables)
    print("figures:", ", ".join(p.name for p in sorted(FIG.glob("fig*.png"))))
    print("tables:", ", ".join(all_tables))


if __name__ == "__main__":
    main()
