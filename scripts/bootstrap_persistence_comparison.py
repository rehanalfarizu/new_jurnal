"""Paired moving-block bootstrap of each Ridge model against persistence.

Answers editor point 6: compare every model with persistence and report the
uncertainty with block lengths suited to the size of the test set. It reuses
the bootstrap of the occupancy ablation (src/forecasting/occupancy_ablation.py)
with Ridge as "control" and persistence as "treatment", so

    mae_difference_w = MAE(Ridge) - MAE(persistence)

is positive when persistence is more accurate. Inputs are the held-out
predictions already written by stages 3 and 4; no model is refitted.

Usage (from the repository root): python -m scripts.bootstrap_persistence_comparison <results_dir>
       (for example results/full_recording)
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from src.forecasting.occupancy_ablation import moving_block_bootstrap_paired_improvement

RIDGE_MODELS = {
    "historical_power_ridge": "historical_power_ridge_prediction_w",
    "non_occupancy_multivariate_ridge": "non_occupancy_multivariate_ridge_prediction_w",
    "occupancy_multivariate_ridge": "treatment_prediction_w",
}


def block_sizes_for(n_test: int) -> list[int]:
    """Block lengths (in one-minute samples) to report for a test set of n_test samples.

    30, 60 and 120 minutes are reported as a sensitivity analysis. Each is
    shorter than both test sets (779 and 136 samples); the block count is
    written next to each result so short test sets can be read with care.
    """
    blocks = [30, 60, 120]
    if max(blocks) >= n_test:
        raise ValueError(f"block length {max(blocks)} is not shorter than the test set ({n_test})")
    return blocks


def load_predictions(results_dir: Path) -> pd.DataFrame:
    base = pd.read_csv(results_dir / "metrics" / "test_predictions.csv")
    ablation = pd.read_csv(
        results_dir / "metrics" / "occupancy_ablation_test_predictions.csv",
        usecols=["timestamp_utc", "treatment_prediction_w"],
    )
    frame = base.merge(ablation, on="timestamp_utc", how="inner", validate="one_to_one")
    if len(frame) != len(base):
        raise ValueError("stage 3 and stage 4 test predictions do not cover the same samples")
    return frame.sort_values("timestamp_utc").reset_index(drop=True)


def main(results_dir: Path) -> None:
    settings = yaml.safe_load(Path("configs/experiment.yaml").read_text())
    uncertainty = settings["occupancy_ablation"]["uncertainty"]
    seed = int(settings["random_seed"])

    frame = load_predictions(results_dir)
    actual = frame["actual_power_w"].to_numpy(float)
    persistence_error = np.abs(frame["persistence_prediction_w"].to_numpy(float) - actual)
    blocks = block_sizes_for(len(frame))

    rows = []
    for model, column in RIDGE_MODELS.items():
        ridge_error = np.abs(frame[column].to_numpy(float) - actual)
        for block in blocks:
            result = moving_block_bootstrap_paired_improvement(
                ridge_error,
                persistence_error,
                block_size=block,
                iterations=int(uncertainty["iterations"]),
                confidence_level=float(uncertainty["confidence_level"]),
                random_seed=seed,
            )
            rows.append({
                "comparison": f"{model}_vs_persistence",
                "metric_definition": "mae_ridge_minus_mae_persistence",
                "test_samples": len(frame),
                "block_size_samples": result["block_size_samples"],
                "block_count": int(np.ceil(len(frame) / result["block_size_samples"])),
                "iterations": result["iterations"],
                "confidence_level": result["confidence_level"],
                "mae_ridge_w": float(ridge_error.mean()),
                "mae_persistence_w": float(persistence_error.mean()),
                "mae_difference_w": result["observed_mae_improvement_w"],
                "ci_lower_w": result["mae_improvement_ci_lower_w"],
                "ci_upper_w": result["mae_improvement_ci_upper_w"],
                "persistence_better_supported": result["supports_positive_improvement"],
            })

    table = pd.DataFrame(rows)
    output = results_dir / "metrics" / "bootstrap_persistence_comparison.csv"
    table.to_csv(output, index=False)
    print(table[["comparison", "block_size_samples", "block_count", "mae_difference_w",
                 "ci_lower_w", "ci_upper_w", "persistence_better_supported"]].to_string(index=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
