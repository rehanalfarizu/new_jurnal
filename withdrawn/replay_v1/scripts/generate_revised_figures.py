#!/usr/bin/env python3
"""Generate revised Figure 4 and Figure 7 for journal manuscript.

Specifications:
- Width: 6.0 inches (fits A4 column with 3cm margins)
- Font: DejaVu Sans (sans-serif)
- Title: 10pt, axis labels: 10pt, tick labels: 9pt, annotations: 8.5-9pt
- No text < 8pt
- Save PNG 600dpi + PDF vector, bbox_inches="tight", white background
- R² with proper superscript

Figure 4: 2x2 grid (MAE, RMSE, R², Bootstrap CI)
Figure 7: 2x1 grid (Outcomes by occupancy, Forecast delta by rule)

Does NOT retrain models or recalculate bootstrap - reads from frozen artifacts.
"""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/new_jurnal_matplotlib")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# Colorblind-safe palette (Okabe-Ito family)
NAVY = "#264653"
BLUE = "#0072B2"
SKY = "#56B4E9"
TEAL = "#009E73"
ORANGE = "#E69F00"
VERMILLION = "#D55E00"
PURPLE = "#CC79A7"
INK = "#24323D"
GRID = "#D9E2E8"
RULE_COLORS = (SKY, ORANGE, TEAL, PURPLE)

ABLATION_LABELS = {"control": "Control", "treatment": "Occupancy-aware"}
METRICS = [("mae", "MAE (W)"), ("rmse", "RMSE (W)"), ("r2", "R²")]


def _configure_style() -> None:
    """Configure matplotlib for publication-quality figures."""
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "axes.labelsize": 10,
        "axes.titlesize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 8.5,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": INK,
        "axes.linewidth": 0.7,
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.55,
        "grid.alpha": 0.7,
        "pdf.fonttype": 42,  # TrueType for PDF
        "ps.fonttype": 42,
    })


def _clean_axis(axis: plt.Axes, grid_axis: str = "y") -> None:
    """Remove top/right spines and add grid."""
    axis.spines["top"].set_visible(False)
    axis.spines["right"].set_visible(False)
    axis.tick_params(axis="both", which="both", length=3)
    if grid_axis:
        axis.grid(axis=grid_axis, color=GRID, linewidth=0.6, zorder=0)


def _save(fig: plt.Figure, output_dir: Path, stem: str) -> None:
    """Save figure as PNG (600 dpi) and PDF (vector)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    metadata = {"Creator": "generate_revised_figures.py"}

    # PNG 600 dpi
    fig.savefig(
        output_dir / f"{stem}.png",
        dpi=600,
        bbox_inches="tight",
        facecolor="white",
        metadata=metadata,
    )

    # PDF vector
    fig.savefig(
        output_dir / f"{stem}.pdf",
        bbox_inches="tight",
        facecolor="white",
        metadata=metadata,
    )
    plt.close(fig)
    print(f"Wrote: {output_dir / stem}.png and .pdf")


def figure4_revised(metrics_path: Path, bootstrap_path: Path, output_dir: Path) -> dict:
    """
    Figure 4 (Manuscript): Paired comparison control vs occupancy-aware.

    Layout: 2x2 grid
    - (a) MAE
    - (b) RMSE
    - (c) R²
    - (d) Paired MAE improvement with bootstrap CI

    Values preserved from frozen artifacts:
    - MAE: 1.080 vs 1.069
    - RMSE: 1.621 vs 1.601
    - R²: 0.647 vs 0.656
    - Improvement: 0.011 W, 95% CI [-0.006, +0.022]
    """
    metrics = pd.read_csv(metrics_path)
    bootstrap = pd.read_csv(bootstrap_path)

    # Extract test metrics
    test = metrics.loc[
        metrics["split"].eq("test") &
        metrics["role"].isin(ABLATION_LABELS) &
        metrics["metric"].isin([m[0] for m in METRICS])
    ]
    table = test.pivot(index="role", columns="metric", values="value").reindex(list(ABLATION_LABELS))

    # Bootstrap CI
    row = bootstrap.iloc[0]
    estimate = float(row["observed_mae_improvement_w"])
    lower = float(row["mae_improvement_ci_lower_w"])
    upper = float(row["mae_improvement_ci_upper_w"])
    confidence = int(round(float(row["confidence_level"]) * 100))

    # Create 2x2 figure
    fig, axes = plt.subplots(2, 2, figsize=(6.0, 5.0), constrained_layout=True)

    roles = list(ABLATION_LABELS)
    role_labels = ("Control", "Occupancy-\naware")
    markers = ("o", "D")
    panel_letters = ["(a)", "(b)", "(c)", "(d)"]

    # Panels (a), (b), (c): MAE, RMSE, R²
    for index, (metric, ylabel) in enumerate(METRICS):
        ax = axes.flat[index]
        values = table.loc[roles, metric].to_numpy(dtype=float)

        # Connecting line
        ax.plot((0, 1), values, color=SKY, linewidth=1.3, zorder=1)

        # Scatter points with annotations
        for x_pos, value, marker, color in zip((0, 1), values, markers, (BLUE, ORANGE)):
            ax.scatter(x_pos, value, marker=marker, s=55, facecolor=color,
                      edgecolor="white", linewidth=1.0, zorder=2)
            ax.annotate(
                f"{value:.3f}",
                (x_pos, value),
                xytext=(6 if x_pos == 0 else -6, 8),
                textcoords="offset points",
                ha="left" if x_pos == 0 else "right",
                fontsize=9
            )

        ax.set_xticks([0, 1])
        ax.set_xticklabels(role_labels, fontsize=9)
        ax.set_ylabel(ylabel, fontsize=10)
        ax.set_title(f"{panel_letters[index]} {metric.upper() if metric != 'r2' else 'R²'}", fontsize=10)
        ax.set_ylim(0, float(values.max()) * 1.25)
        ax.set_xlim(-0.4, 1.4)
        _clean_axis(ax)

    # Panel (d): Bootstrap CI
    ax = axes.flat[3]
    ax.axvline(0, color=NAVY, linestyle="--", linewidth=1.0, zorder=1)
    ax.errorbar(
        estimate, 0,
        xerr=np.array([[estimate - lower], [upper - estimate]]),
        fmt="D", color=PURPLE, markerfacecolor=PURPLE,
        markersize=7, elinewidth=1.4, capsize=5, zorder=2
    )

    margin = max(abs(lower), abs(upper)) * 0.35
    ax.set_xlim(lower - margin, upper + margin)
    ax.set_ylim(-0.6, 0.6)
    ax.set_yticks([])
    ax.set_xlabel("MAE improvement\n(control − occupancy-aware) (W)", fontsize=10)
    ax.set_title("(d) Paired MAE improvement", fontsize=10)
    ax.tick_params(axis='x', labelsize=9)

    # Annotation box with values
    ax.text(
        0.5, 0.80,
        f"{estimate:.3f} W\n{confidence}% CI [{lower:.3f}, {upper:+.3f}]",
        transform=ax.transAxes, ha="center", va="top", fontsize=8.5,
        bbox={"facecolor": "white", "edgecolor": GRID, "pad": 2, "linewidth": 0.5}
    )
    _clean_axis(ax, grid_axis="x")

    _save(fig, output_dir, "figure4_revised")

    return {
        "control_mae": float(table.loc["control", "mae"]),
        "control_rmse": float(table.loc["control", "rmse"]),
        "control_r2": float(table.loc["control", "r2"]),
        "treatment_mae": float(table.loc["treatment", "mae"]),
        "treatment_rmse": float(table.loc["treatment", "rmse"]),
        "treatment_r2": float(table.loc["treatment", "r2"]),
        "bootstrap_estimate": estimate,
        "bootstrap_ci_lower": lower,
        "bootstrap_ci_upper": upper,
        "confidence_level": confidence,
    }


def figure7_revised(scenarios_path: Path, rule_path: Path, output_dir: Path) -> dict:
    """
    Figure 7 (Manuscript): Rule outcomes combined in single figure.

    Layout: 2x1 (two rows)
    - (a) Decision-support outcomes by occupancy level (stacked bar)
    - (b) Forecast-power delta by emitted recommendation rule (boxplot)

    Panel (a) totals: n=899, 1437, 3363, 5115, 4071, 3241 (occupancy 0-5)
    Panel (b) rules: DS-RULE-001 (n=45), DS-RULE-002 (n=45), DS-RULE-003 (n=4228), DS-RULE-004 (n=13808)
    Note: DS-RULE-000: n=0 (not shown)
    """
    scenarios = pd.read_csv(scenarios_path)
    rules = pd.read_csv(rule_path)

    # ===== PANEL (a): Outcomes by occupancy =====
    samples = scenarios.assign(
        outcome=np.where(
            scenarios["action_class"].eq("no_action"),
            "Normal monitoring",
            "Active recommendation"
        )
    )
    distribution = (
        samples.groupby(["occupancy_count", "outcome"])
        .size()
        .unstack(fill_value=0)
        .sort_index()
    )
    for col in ("Normal monitoring", "Active recommendation"):
        if col not in distribution:
            distribution[col] = 0
    distribution = distribution[["Normal monitoring", "Active recommendation"]]

    x = np.arange(len(distribution))
    normal = distribution["Normal monitoring"].to_numpy(dtype=int)
    active = distribution["Active recommendation"].to_numpy(dtype=int)
    totals = normal + active

    # ===== PANEL (b): Forecast delta by rule =====
    rule_counts = rules.set_index("rule_id")["recommendation_count"].astype(int)
    displayed_rules = [
        rid for rid in ("DS-RULE-001", "DS-RULE-002", "DS-RULE-003", "DS-RULE-004")
        if rule_counts.get(rid, 0) > 0
    ]
    groups = [
        scenarios.loc[scenarios["rule_id"].eq(rid), "forecast_delta_w"].dropna().to_numpy()
        for rid in displayed_rules
    ]

    # Create 2x1 figure
    fig, axes = plt.subplots(2, 1, figsize=(6.0, 6.2), constrained_layout=True)

    # ----- Panel (a) -----
    ax_a = axes[0]
    bars_normal = ax_a.bar(
        x, normal, color=BLUE, edgecolor="white",
        linewidth=0.6, label="Normal monitoring"
    )
    bars_active = ax_a.bar(
        x, active, bottom=normal, color=ORANGE,
        edgecolor="white", linewidth=0.6, label="Active recommendation"
    )

    # Annotations: segment counts and total n
    for pos, n_count, a_count, total in zip(x, normal, active, totals):
        # Total n above bar
        ax_a.text(
            pos, total + totals.max() * 0.018,
            f"n={total:,}",
            ha="center", va="bottom", fontsize=8.5
        )
        # Segment counts inside bars (if large enough)
        if n_count / total >= 0.08:
            ax_a.text(
                pos, n_count / 2,
                f"{n_count:,}",
                color="white", ha="center", va="center", fontsize=8
            )
        if a_count / total >= 0.08:
            ax_a.text(
                pos, n_count + a_count / 2,
                f"{a_count:,}",
                color=INK, ha="center", va="center", fontsize=8
            )

    ax_a.set_xticks(x)
    ax_a.set_xticklabels(distribution.index.astype(int), fontsize=9)
    ax_a.set_xlabel("Occupancy count at decision origin", fontsize=10)
    ax_a.set_ylabel("Held-out test samples", fontsize=10)
    ax_a.set_title("(a) Decision-support outcomes by occupancy level", fontsize=10)
    ax_a.set_ylim(0, totals.max() * 1.12)
    ax_a.legend(loc="upper left", ncols=1, frameon=False, fontsize=8.5)
    _clean_axis(ax_a)

    # ----- Panel (b) -----
    ax_b = axes[1]
    tick_labels = [f"{rid}\n(n={len(g):,})" for rid, g in zip(displayed_rules, groups)]

    box = ax_b.boxplot(
        groups,
        tick_labels=tick_labels,
        patch_artist=True,
        widths=0.55,
        medianprops={"color": "white", "linewidth": 1.6},
        whiskerprops={"color": INK, "linewidth": 0.9},
        capprops={"color": INK, "linewidth": 0.9},
        flierprops={
            "marker": "o", "markersize": 2.0,
            "markerfacecolor": INK, "markeredgecolor": "none",
            "alpha": 0.22
        },
    )

    # Color boxes
    for patch, color in zip(box["boxes"], RULE_COLORS[:len(groups)]):
        patch.set_facecolor(color)
        patch.set_edgecolor(INK)
        patch.set_alpha(0.88)

    ax_b.axhline(0, color=NAVY, linestyle="--", linewidth=1.0)
    ax_b.set_xlabel("Decision-support rule", fontsize=10)
    ax_b.set_ylabel("Forecast power delta (W)", fontsize=10)
    ax_b.set_title("(b) Forecast-power delta by emitted recommendation rule", fontsize=10)
    ax_b.tick_params(axis='both', labelsize=9)

    # Note about DS-RULE-000
    ax_b.text(
        0.99, 0.97,
        f"DS-RULE-000: n={int(rule_counts.get('DS-RULE-000', 0)):,} (not shown)",
        transform=ax_b.transAxes, ha="right", va="top", fontsize=8.5,
        color=NAVY,
        bbox={"facecolor": "white", "edgecolor": GRID, "pad": 2, "linewidth": 0.5}
    )
    _clean_axis(ax_b)

    _save(fig, output_dir, "figure7_revised")

    return {
        "panel_a_distribution": {
            int(k): {"normal": int(v1), "active": int(v2), "total": int(v1 + v2)}
            for k, v1, v2 in zip(distribution.index, normal, active)
        },
        "panel_b_rule_counts": {rid: len(g) for rid, g in zip(displayed_rules, groups)},
        "ds_rule_000_count": int(rule_counts.get("DS-RULE-000", 0)),
    }


def main() -> None:
    _configure_style()

    root = Path(__file__).resolve().parent.parent
    output_dir = root / "paper" / "figures_revised"
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("GENERATING REVISED FIGURES FOR JOURNAL MANUSCRIPT")
    print("Specifications: 6.0\" width, 600 dpi PNG + PDF vector")
    print("=" * 70)

    # ===== FIGURE 4 =====
    print("\n--- FIGURE 4: Paired comparison (2x2 grid) ---")
    fig4_data = figure4_revised(
        root / "results" / "metrics" / "occupancy_ablation_metrics.csv",
        root / "results" / "metrics" / "occupancy_ablation_bootstrap.csv",
        output_dir
    )

    print("\nPanel (a) MAE:")
    print(f"  Control:         {fig4_data['control_mae']:.3f} W")
    print(f"  Occupancy-aware: {fig4_data['treatment_mae']:.3f} W")
    print("\nPanel (b) RMSE:")
    print(f"  Control:         {fig4_data['control_rmse']:.3f} W")
    print(f"  Occupancy-aware: {fig4_data['treatment_rmse']:.3f} W")
    print("\nPanel (c) R²:")
    print(f"  Control:         {fig4_data['control_r2']:.3f}")
    print(f"  Occupancy-aware: {fig4_data['treatment_r2']:.3f}")
    print("\nPanel (d) Paired MAE improvement:")
    print(f"  Estimate:        {fig4_data['bootstrap_estimate']:.3f} W")
    print(f"  {fig4_data['confidence_level']}% CI:         [{fig4_data['bootstrap_ci_lower']:.3f}, {fig4_data['bootstrap_ci_upper']:+.3f}]")

    # ===== FIGURE 7 =====
    print("\n" + "-" * 70)
    print("--- FIGURE 7: Rule outcomes (2x1 combined) ---")
    fig7_data = figure7_revised(
        root / "results" / "tables" / "decision_support_scenarios.csv",
        root / "results" / "tables" / "decision_support_rule_summary.csv",
        output_dir
    )

    print("\nPanel (a) - Decision-support outcomes by occupancy level:")
    print("  Occ | Normal | Active | Total")
    print("  ----|--------|--------|------")
    for occ, counts in sorted(fig7_data["panel_a_distribution"].items()):
        print(f"   {occ}  | {counts['normal']:5,} | {counts['active']:5,} | n={counts['total']:,}")

    print("\nPanel (b) - Forecast delta by rule:")
    for rid, cnt in fig7_data["panel_b_rule_counts"].items():
        print(f"  {rid}: n={cnt:,}")
    print(f"  DS-RULE-000: n={fig7_data['ds_rule_000_count']} (not shown)")

    print("\n" + "=" * 70)
    print("OUTPUT FILES:")
    print(f"  {output_dir / 'figure4_revised.png'}")
    print(f"  {output_dir / 'figure4_revised.pdf'}")
    print(f"  {output_dir / 'figure7_revised.png'}")
    print(f"  {output_dir / 'figure7_revised.pdf'}")
    print("=" * 70)


if __name__ == "__main__":
    main()
