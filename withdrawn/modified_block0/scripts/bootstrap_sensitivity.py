#!/usr/bin/env python3
"""Bootstrap sensitivity analysis for 4-day experiment.

The original block size (1440 samples) exceeds the test partition (783 samples).
This script runs the bootstrap with block sizes 30, 60, 120, 240 as substitute settings.
"""
import sys
sys.path.insert(0, '~/Documents/new_jurnal')

import pandas as pd
import numpy as np
from src.forecasting.occupancy_ablation import moving_block_bootstrap_paired_improvement

# Load test predictions
preds = pd.read_csv('eksperimen_4hari/results/metrics/occupancy_ablation_test_predictions.csv')
control_ae = preds['control_absolute_error_w']
treatment_ae = preds['treatment_absolute_error_w']

test_samples = len(preds)
print(f"Test samples: {test_samples}")
print(f"Original block size: 1440 (> test samples, cannot be used)")
print()

results = []
for block_size in [30, 60, 120, 240]:
    res = moving_block_bootstrap_paired_improvement(
        control_ae.values,
        treatment_ae.values,
        block_size=block_size,
        iterations=1000,
        confidence_level=0.95,
        random_seed=42
    )
    observed = res['observed_mae_improvement_w']
    ci_lower = res['mae_improvement_ci_lower_w']
    ci_upper = res['mae_improvement_ci_upper_w']
    covers_zero = ci_lower <= 0 <= ci_upper
    results.append({
        'block_size': block_size,
        'observed_improvement_w': round(observed, 6),
        'ci_lower_w': round(ci_lower, 6),
        'ci_upper_w': round(ci_upper, 6),
        'ci_width_w': round(ci_upper - ci_lower, 6),
        'covers_zero': covers_zero,
        'significant': not covers_zero
    })
    print(f"Block {block_size:3d}: improvement = {observed:.4f} W, 95% CI = [{ci_lower:.4f}, {ci_upper:.4f}], covers_zero = {covers_zero}")

df = pd.DataFrame(results)
df.to_csv('eksperimen_4hari/results/metrics/bootstrap_sensitivity.csv', index=False)
print(f"\nSaved to eksperimen_4hari/results/metrics/bootstrap_sensitivity.csv")
