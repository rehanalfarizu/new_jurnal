#!/usr/bin/env python3
"""Build hourly profile and figures for 4-day experiment."""
import os
os.environ['MPLCONFIGDIR'] = os.environ.get('TMPDIR', '/tmp') + '/mpl'

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Load data
df = pd.read_csv('eksperimen_4hari/data/sensor_data_block0.csv')
df['Timestamp'] = pd.to_datetime(df['Timestamp'], utc=True)
df['hour_utc'] = df['Timestamp'].dt.hour

# Hourly profile
hourly = df.groupby('hour_utc').agg({
    'Daya (W)': ['mean', 'std', lambda x: x.quantile(0.25), lambda x: x.quantile(0.75)],
    'Jumlah Orang': ['mean', 'std', lambda x: x.quantile(0.25), lambda x: x.quantile(0.75)]
}).round(4)
hourly.columns = ['power_mean', 'power_std', 'power_p25', 'power_p75',
                  'occupancy_mean', 'occupancy_std', 'occupancy_p25', 'occupancy_p75']
hourly.to_csv('eksperimen_4hari/results/tables/hourly_profile_utc.csv')

# Power percentiles
percentiles = [1, 5, 25, 50, 75, 95, 99]
power_pct = {f'P{p}': df['Daya (W)'].quantile(p/100) for p in percentiles}
power_pct['min'] = df['Daya (W)'].min()
power_pct['max'] = df['Daya (W)'].max()
power_pct['count_gt_100W'] = int((df['Daya (W)'] > 100).sum())
pd.DataFrame([power_pct]).to_csv('eksperimen_4hari/results/tables/power_percentiles.csv', index=False)

# Occupancy summary
occ = df['Jumlah Orang']
occ_summary = {
    'mean': occ.mean(),
    'std': occ.std(),
    'min': occ.min(),
    'max': occ.max(),
    'zeros': int((occ == 0).sum()),
    'zero_pct': (occ == 0).sum() / len(occ) * 100
}
pd.DataFrame([occ_summary]).to_csv('eksperimen_4hari/results/tables/occupancy_summary.csv', index=False)

# Figure 1: Hourly profile
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8))

hours = hourly.index
ax1.fill_between(hours, hourly['power_p25'], hourly['power_p75'], alpha=0.3, color='#2a6fb0')
ax1.plot(hours, hourly['power_mean'], color='#2a6fb0', linewidth=2, marker='o', markersize=4)
ax1.set_xlabel('Hour (UTC)', fontsize=11)
ax1.set_ylabel('Power (W)', fontsize=11)
ax1.set_title('Power Profile (4-Day Block 0)', fontsize=12)
ax1.set_xticks(range(0, 24))
ax1.grid(True, alpha=0.3)
ax1.tick_params(labelsize=10)

ax2.fill_between(hours, hourly['occupancy_p25'], hourly['occupancy_p75'], alpha=0.3, color='#d35400')
ax2.plot(hours, hourly['occupancy_mean'], color='#d35400', linewidth=2, marker='o', markersize=4)
ax2.set_xlabel('Hour (UTC)', fontsize=11)
ax2.set_ylabel('Occupancy Count', fontsize=11)
ax2.set_title('Occupancy Profile (4-Day Block 0)', fontsize=12)
ax2.set_xticks(range(0, 24))
ax2.grid(True, alpha=0.3)
ax2.tick_params(labelsize=10)

plt.tight_layout()
fig.savefig('eksperimen_4hari/figures/hourly_profile.png', dpi=300)
plt.close()

# Figure 2: Actual vs Predicted on test
preds = pd.read_csv('eksperimen_4hari/results/metrics/occupancy_ablation_test_predictions.csv')
preds['timestamp_utc'] = pd.to_datetime(preds['timestamp_utc'])

fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(preds['timestamp_utc'], preds['actual_power_w'], label='Actual', color='#2a6fb0', linewidth=0.8)
ax.plot(preds['timestamp_utc'], preds['treatment_prediction_w'], label='Predicted (Treatment)', color='#d35400', linewidth=0.8, alpha=0.8)
ax.set_xlabel('Time (UTC)', fontsize=11)
ax.set_ylabel('Power (W)', fontsize=11)
ax.set_title('Actual vs Predicted Power on Test Set (4-Day)', fontsize=12)
ax.legend(fontsize=10)
ax.tick_params(labelsize=10)
ax.grid(True, alpha=0.3)
plt.tight_layout()
fig.savefig('eksperimen_4hari/figures/actual_vs_predicted.png', dpi=300)
plt.close()

print("Figures saved to eksperimen_4hari/figures/")
print(f"Hourly profile: eksperimen_4hari/results/tables/hourly_profile_utc.csv")
print(f"Power percentiles: P50={power_pct['P50']:.2f} W, max={power_pct['max']:.2f} W, >100W count={power_pct['count_gt_100W']}")
print(f"Occupancy: mean={occ_summary['mean']:.2f}, zeros={occ_summary['zeros']} ({occ_summary['zero_pct']:.1f}%)")
