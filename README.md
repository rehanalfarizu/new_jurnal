# A Canonical-State Digital Twin Framework for Occupancy-Aware Smart-Room Power Forecasting and Decision Support

This study evaluates an offline digital twin for a residential living room. It checks whether a canonical state preserves historical telemetry, whether recorded occupancy improves forecasts of a power proxy from one monitored outlet, and which rules use those forecasts to produce recommendations for human review.

## Primary evaluation and replay

| Evaluation | Data | Results and access |
| --- | --- | --- |
| **Primary four-day recording** | 92,160 original records and 783 held-out samples | Adding occupancy reduced Ridge MAE by 4.09% relative to the matched Ridge control. Persistence had the lowest MAE. Of the 783 test samples, 305 produced active recommendations, all from the current-state environmental rule. The round 2 manuscript reports the aggregate results. Supporting files and scripts can be requested from the corresponding author. Access to the private recording is subject to privacy restrictions. |
| **Replay comparison** | 22 copies of the recording with shifted timestamps, yielding 2,027,520 rows and 18,126 held-out samples | The replay checks canonical transformation at higher volume and provides descriptive forecasting and rule comparisons. Its 89.09-day timeline contains repeated observations across partitions. The frozen files in [results/](results/) and both public experiment tags are replay artifacts. |

The outlet power proxy retains the numerical scale of the source column labeled `Daya (W)`. The target is the mean in the bin labeled `t + 30 min`, about 29 minutes after the origin bin closes.

## Analysis workflow

```text
Validated historical CSV
├── Per-row transformation → Canonical Twin State → schema and preservation checks
└── One-minute aggregation → features and t+30 target → chronological evaluation
        ├── Baselines and paired occupancy ablation → held-out predictions
        └── Current one-minute state ──────────────────────┐
            Held-out occupancy-aware predictions ─────────┤
                                              UTC timestamp join
                                                         ↓
                                         Rule traces for human review
```

The forecasting branch reads the CSV directly and builds its own minute grid. Serialized canonical state is absent from the model inputs. Decision support joins the held-out occupancy-aware forecast with the current power proxy, occupancy, temperature, and humidity from the minute grid. The workflow runs offline on historical data and ends at a recommendation trace. See the [architecture and manuscript-to-code map](docs/architecture.md).

## Repository map

| Path | Contents |
| --- | --- |
| [src/](src/) | Preprocessing, canonical-state checks, features, forecasting, temporal evaluation, and decision rules |
| [configs/](configs/) | Experiment, feature, and rule settings |
| [scripts/](scripts/) and [tests/](tests/) | Artifact checks, figure utilities, and unit tests |
| [notebooks/](notebooks/) | Reviewer walkthroughs of the methods and stored replay evidence |
| [docs/](docs/) and [data/](data/) | Architecture, reproducibility, provenance, and data dictionary |
| [results/](results/) and [paper/figures/](paper/figures/) | Frozen replay tables, metrics, predictions, and figures |

## Verify the public replay

[experiment-v1.0](https://github.com/rehanalfarizu/new_jurnal/tree/experiment-v1.0) freezes the replay experiment. [experiment-v1.0-evidence](https://github.com/rehanalfarizu/new_jurnal/tree/experiment-v1.0-evidence) contains the same frozen replay results and adds verification evidence.

The [reviewer notebook](notebooks/00_complete_research_workflow.ipynb) walks through the methods and stored replay outputs. Its default reviewer mode works without the full CSV. To run the walkthrough in Colab, open the [notebook on the main branch](https://colab.research.google.com/github/rehanalfarizu/new_jurnal/blob/main/notebooks/00_complete_research_workflow.ipynb) and select **Runtime → Run all**.

To recompute metrics independently from the frozen held-out predictions, use `scripts/verify_reproduction.py` in a disposable checkout of the evidence tag. The [historical experiment summary](EXPERIMENT_SUMMARY.md) describes the replay. For setup, verification coverage, and the separate requirements for rerunning the primary evaluation, see [reproducibility](docs/reproducibility.md).
