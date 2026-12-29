#!/usr/bin/env python3
"""Generate Figure 4, 5, and 7 with larger font labels.

Manuscript mapping:
- Figure 4 (naskah) = _figure_3 (skrip) = occupancy_ablation_comparison.png
- Figure 5 (naskah) = _figure_4 (skrip) = occupancy_level_error.png
- Figure 7 (naskah) = _decision_support_supplementary (skrip):
    - Panel (a) = decision_support_occupancy_distribution.png
    - Panel (b) = decision_support_forecast_delta.png

Output: paper/figures_larger_fonts/
Does NOT modify frozen artifacts in results/figures/.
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


# Colors from original script
BLUE = "#1f77b4"
ORANGE = "#ff7f0e"
SKY = "#87ceeb"
TEAL = "#2ca02c"
PURPLE = "#9467bd"
NAVY = "#000080"
INK = "#333333"
GRID = "#cccccc"
RULE_COLORS = (SKY, ORANGE, TEAL, BLUE)

ABLATION_LABELS = {"control": "Control", "treatment": "Occupancy-aware"}
METRICS = [("mae", "MAE (W)"), ("rmse", "RMSE (W)"), ("r2", "R²")]


def _clean_axis(axis: plt.Axes, grid_axis: str = "y") -> None:
    axis.spines["top"].set_visible(False)
    axis.spines["right"].set_visible(False)
    axis.tick_params(axis="both", which="both", length=3)
    if grid_axis:
        axis.grid(axis=grid_axis, color="#e0e0e0", linewidth=0.6, zorder=0)


def figure4_larger(metrics_path: Path, bootstrap_path: Path, output_dir: Path) -> dict:
    """Manuscript Figure 4: Paired comparison (MAE, RMSE, R², bootstrap CI)."""
    metrics = pd.read_csv(metrics_path)
    bootstrap = pd.read_csv(bootstrap_path)

    test = metrics.loc[
        metrics["split"].eq("test") &
        metrics["role"].isin(ABLATION_LABELS) &
        metrics["metric"].isin([m[0] for m in METRICS])
    ]
    table = test.pivot(index="role", columns="metric", values="value").reindex(list(ABLATION_LABELS))

    row = bootstrap.iloc[0]
    estimate = float(row["observed_mae_improvement_w"])
    lower = float(row["mae_improvement_ci_lower_w"])
    upper = float(row["mae_improvement_ci_upper_w"])
    confidence = int(round(float(row["confidence_level"]) * 100))

    # LARGER FIGURE
    fig = plt.figure(figsize=(8.5, 3.5), constrained_layout=True)
    grid = fig.add_gridspec(1, 4, width_ratios=(1, 1, 1, 1.55))
    roles = list(ABLATION_LABELS)
    role_labels = ("Control", "Occupancy-\naware")
    markers = ("o", "D")

    for index, (metric, ylabel) in enumerate(METRICS):
        axis = fig.add_subplot(grid[0, index])
        values = table.loc[roles, metric].to_numpy(dtype=float)
        axis.plot((0, 1), values, color=SKY, linewidth=1.5, zorder=1)
        for x_pos, value, marker, color in zip((0, 1), values, markers, (BLUE, ORANGE)):
            axis.scatter(x_pos, value, marker=marker, s=50, facecolor=color,
                        edgecolor="white", linewidth=1.0, zorder=2)
            axis.annotate(f"{value:.3f}", (x_pos, value),
                         xytext=(6 if x_pos == 0 else -6, 8),
                         textcoords="offset points",
                         ha="left" if x_pos == 0 else "right",
                         fontsize=10)  # LARGER
        axis.set_xticks((0, 1), role_labels, fontsize=10)  # LARGER
        axis.set_ylabel(ylabel, fontsize=12)  # LARGER
        axis.set_title(f"{'(a) ' if index == 0 else ''}{metric.upper() if metric != 'r2' else 'R²'}",
                      fontsize=12)  # LARGER
        axis.tick_params(axis='y', labelsize=10)  # LARGER
        axis.set_ylim(0, float(values.max()) * 1.20)
        _clean_axis(axis)

    # Bootstrap CI panel
    axis = fig.add_subplot(grid[0, 3])
    axis.axvline(0, color=NAVY, linestyle="--", linewidth=0.9, zorder=1)
    axis.errorbar(estimate, 0, xerr=np.array([[estimate - lower], [upper - estimate]]),
                 fmt="D", color=PURPLE, markerfacecolor=PURPLE, markersize=7,
                 elinewidth=1.5, capsize=5, zorder=2)
    margin = max(abs(lower), abs(upper)) * 0.32
    axis.set_xlim(lower - margin, upper + margin)
    axis.set_ylim(-0.65, 0.65)
    axis.set_yticks([])
    axis.set_xlabel("MAE improvement\n(control − occupancy-aware) (W)", fontsize=11)  # LARGER
    axis.set_title("(b) Paired MAE improvement", fontsize=12)  # LARGER
    axis.tick_params(axis='x', labelsize=10)  # LARGER
    axis.text(0.5, 0.82, f"{estimate:.3f} W\n{confidence}% CI [{lower:.3f}, {upper:+.3f}]",
             transform=axis.transAxes, ha="center", va="top", fontsize=9,  # LARGER
             bbox={"facecolor": "white", "edgecolor": "none", "pad": 2})
    _clean_axis(axis, grid_axis="x")

    output_path = output_dir / "figure4_occupancy_ablation_comparison_larger_fonts.png"
    fig.savefig(output_path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Wrote: {output_path}")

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


def figure5_larger(level_path: Path, output_dir: Path) -> dict:
    """Manuscript Figure 5: MAE per occupancy level."""
    levels = pd.read_csv(level_path).sort_values("occupancy_count")

    x = np.arange(len(levels))
    control = levels["control_mae_w"].to_numpy(dtype=float)
    treatment = levels["treatment_mae_w"].to_numpy(dtype=float)

    # LARGER FIGURE
    fig, axis = plt.subplots(figsize=(8.0, 4.0), constrained_layout=True)
    axis.vlines(x, np.minimum(control, treatment), np.maximum(control, treatment),
                color=SKY, linewidth=1.5)
    axis.scatter(x, control, marker="o", s=70, color=BLUE, edgecolor="white",
                linewidth=0.8, label="Control (no occupancy)", zorder=3)
    axis.scatter(x, treatment, marker="D", s=65, color=ORANGE, edgecolor="white",
                linewidth=0.8, label="Occupancy-aware", zorder=3)

    tick_labels = [f"{int(occ)}\nn={int(cnt):,}"
                  for occ, cnt in zip(levels["occupancy_count"], levels["sample_count"])]
    axis.set_xticks(x, tick_labels, fontsize=11)  # LARGER
    axis.set_xlabel("Occupancy count at forecast origin", fontsize=13)  # LARGER
    axis.set_ylabel("MAE (W)", fontsize=13)  # LARGER
    axis.tick_params(axis='y', labelsize=11)  # LARGER
    axis.set_ylim(0, max(control.max(), treatment.max()) * 1.18)
    axis.legend(frameon=False, ncols=2, loc="upper right", fontsize=11)  # LARGER
    _clean_axis(axis)

    output_path = output_dir / "figure5_occupancy_level_error_larger_fonts.png"
    fig.savefig(output_path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Wrote: {output_path}")

    return {
        "levels": levels["occupancy_count"].tolist(),
        "sample_counts": levels["sample_count"].tolist(),
        "control_mae": control.tolist(),
        "treatment_mae": treatment.tolist(),
    }


def figure7_larger(scenarios_path: Path, rule_path: Path, output_dir: Path) -> dict:
    """Manuscript Figure 7: (a) outcomes by occupancy, (b) forecast delta by rule."""
    scenarios = pd.read_csv(scenarios_path)
    rules = pd.read_csv(rule_path)

    # Panel (a): Outcomes by occupancy
    samples = scenarios.assign(
        outcome=np.where(scenarios["action_class"].eq("no_action"), "Normal monitoring", "Active recommendation")
    )
    distribution = samples.groupby(["occupancy_count", "outcome"]).size().unstack(fill_value=0).sort_index()
    for col in ("Normal monitoring", "Active recommendation"):
        if col not in distribution:
            distribution[col] = 0
    distribution = distribution[["Normal monitoring", "Active recommendation"]]

    x = np.arange(len(distribution))
    normal = distribution["Normal monitoring"].to_numpy(dtype=int)
    active = distribution["Active recommendation"].to_numpy(dtype=int)
    totals = normal + active

    fig, axis = plt.subplots(figsize=(8.5, 4.0), constrained_layout=True)
    axis.bar(x, normal, color=BLUE, edgecolor="white", linewidth=0.7, label="Normal monitoring")
    axis.bar(x, active, bottom=normal, color=ORANGE, edgecolor="white", linewidth=0.7, label="Active recommendation")
    for pos, n_count, a_count, total in zip(x, normal, active, totals):
        axis.text(pos, total + totals.max() * 0.02, f"n={total:,}", ha="center", va="bottom", fontsize=10)  # LARGER
        if n_count / total >= 0.08:
            axis.text(pos, n_count / 2, f"{n_count:,}", color="white", ha="center", va="center", fontsize=9)  # LARGER
        if a_count / total >= 0.08:
            axis.text(pos, n_count + a_count / 2, f"{a_count:,}", color=INK, ha="center", va="center", fontsize=9)  # LARGER
    axis.set_xticks(x, distribution.index.astype(int), fontsize=11)  # LARGER
    axis.set_xlabel("Occupancy count at decision origin", fontsize=13)  # LARGER
    axis.set_ylabel("Held-out test samples", fontsize=13)  # LARGER
    axis.tick_params(axis='y', labelsize=11)  # LARGER
    axis.set_title("(a) Decision-Support Outcomes by Occupancy Level", fontsize=13)  # LARGER
    axis.set_ylim(0, totals.max() * 1.12)
    axis.legend(loc="upper left", ncols=1, frameon=False, fontsize=11)  # LARGER
    _clean_axis(axis)

    output_path_a = output_dir / "figure7a_decision_support_occupancy_larger_fonts.png"
    fig.savefig(output_path_a, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Wrote: {output_path_a}")

    # Panel (b): Forecast delta by rule
    rule_counts = rules.set_index("rule_id")["recommendation_count"].astype(int)
    displayed_rules = [rid for rid in ("DS-RULE-001", "DS-RULE-002", "DS-RULE-003", "DS-RULE-004")
                       if rule_counts.get(rid, 0) > 0]
    groups = [scenarios.loc[scenarios["rule_id"].eq(rid), "forecast_delta_w"].dropna().to_numpy()
              for rid in displayed_rules]

    fig, axis = plt.subplots(figsize=(8.5, 4.0), constrained_layout=True)
    box = axis.boxplot(
        groups,
        tick_labels=[f"{rid}\nn={len(g):,}" for rid, g in zip(displayed_rules, groups)],
        patch_artist=True, widths=0.58,
        medianprops={"color": "white", "linewidth": 1.8},
        whiskerprops={"color": INK, "linewidth": 1.0},
        capprops={"color": INK, "linewidth": 1.0},
        flierprops={"marker": "o", "markersize": 2.2, "markerfacecolor": INK, "markeredgecolor": "none", "alpha": 0.25},
    )
    for patch, color in zip(box["boxes"], RULE_COLORS):
        patch.set_facecolor(color)
        patch.set_edgecolor(INK)
        patch.set_alpha(0.88)
    axis.axhline(0, color=NAVY, linestyle="--", linewidth=1.0)
    axis.set_xlabel("Decision-support rule", fontsize=13)  # LARGER
    axis.set_ylabel("Forecast power delta (W)", fontsize=13)  # LARGER
    axis.tick_params(axis='both', labelsize=11)  # LARGER
    axis.set_title("(b) Forecast Delta by Emitted Recommendation Rule", fontsize=13)  # LARGER
    axis.text(0.99, 0.97, f"DS-RULE-000: n={int(rule_counts.get('DS-RULE-000', 0)):,} (not shown)",
             transform=axis.transAxes, ha="right", va="top", fontsize=9,  # LARGER
             color=NAVY, bbox={"facecolor": "white", "edgecolor": GRID, "pad": 2})
    _clean_axis(axis)

    output_path_b = output_dir / "figure7b_decision_support_delta_larger_fonts.png"
    fig.savefig(output_path_b, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Wrote: {output_path_b}")

    return {
        "panel_a_distribution": {int(k): {"normal": int(v1), "active": int(v2)}
                                  for k, v1, v2 in zip(distribution.index, normal, active)},
        "panel_b_rule_counts": {rid: len(g) for rid, g in zip(displayed_rules, groups)},
    }


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    output_dir = root / "paper" / "figures_larger_fonts"
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("GENERATING FIGURES WITH LARGER FONTS")
    print("=" * 70)

    # ===== FIGURE 4 =====
    print("\n--- FIGURE 4 (Manuscript) = occupancy_ablation_comparison ---")
    fig4_data = figure4_larger(
        root / "results" / "metrics" / "occupancy_ablation_metrics.csv",
        root / "results" / "metrics" / "occupancy_ablation_bootstrap.csv",
        output_dir
    )
    print("\nData verification (compare with frozen artifact):")
    print(f"  Control MAE:       {fig4_data['control_mae']:.16f}")
    print(f"  Control RMSE:      {fig4_data['control_rmse']:.16f}")
    print(f"  Control R²:        {fig4_data['control_r2']:.16f}")
    print(f"  Treatment MAE:     {fig4_data['treatment_mae']:.16f}")
    print(f"  Treatment RMSE:    {fig4_data['treatment_rmse']:.16f}")
    print(f"  Treatment R²:      {fig4_data['treatment_r2']:.16f}")
    print(f"  Bootstrap estimate:{fig4_data['bootstrap_estimate']:.16f}")
    print(f"  Bootstrap CI:      [{fig4_data['bootstrap_ci_lower']:.16f}, {fig4_data['bootstrap_ci_upper']:.16f}]")
    print(f"  Confidence:        {fig4_data['confidence_level']}%")

    # ===== FIGURE 5 =====
    print("\n--- FIGURE 5 (Manuscript) = occupancy_level_error ---")
    fig5_data = figure5_larger(
        root / "results" / "tables" / "occupancy_level_error.csv",
        output_dir
    )
    print("\nData verification (compare with frozen artifact):")
    for lvl, cnt, ctrl, treat in zip(fig5_data["levels"], fig5_data["sample_counts"],
                                      fig5_data["control_mae"], fig5_data["treatment_mae"]):
        print(f"  Level {lvl}: n={cnt}, control_MAE={ctrl:.4f}, treatment_MAE={treat:.4f}")

    # ===== FIGURE 7 =====
    print("\n--- FIGURE 7 (Manuscript) = decision_support panels ---")
    fig7_data = figure7_larger(
        root / "results" / "tables" / "decision_support_scenarios.csv",
        root / "results" / "tables" / "decision_support_rule_summary.csv",
        output_dir
    )
    print("\nData verification Panel (a) - per occupancy:")
    for occ, counts in fig7_data["panel_a_distribution"].items():
        print(f"  Occupancy {occ}: normal={counts['normal']}, active={counts['active']}, total={counts['normal']+counts['active']}")
    print("\nData verification Panel (b) - per rule:")
    for rid, cnt in fig7_data["panel_b_rule_counts"].items():
        print(f"  {rid}: n={cnt}")

    print("\n" + "=" * 70)
    print("PEMETAAN NOMOR GAMBAR")
    print("=" * 70)
    print("Gambar Naskah | Fungsi di Skrip                    | File Keluaran")
    print("-" * 70)
    print("Figure 4      | _figure_3()                        | figure4_occupancy_ablation_comparison_larger_fonts.png")
    print("Figure 5      | _figure_4()                        | figure5_occupancy_level_error_larger_fonts.png")
    print("Figure 7(a)   | _decision_support_supplementary()  | figure7a_decision_support_occupancy_larger_fonts.png")
    print("Figure 7(b)   | _decision_support_supplementary()  | figure7b_decision_support_delta_larger_fonts.png")
    print("=" * 70)


if __name__ == "__main__":
    main()
