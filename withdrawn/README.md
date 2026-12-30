# Withdrawn results

**Nothing in this folder supports any result of the current manuscript.** The analyses here were reported in earlier versions and are withdrawn because their input was not the unmodified field recording. They are kept unchanged so that readers and the editor can see what was reported before and why it was withdrawn. The current results are in [results/](../results/README.md).

## What was wrong

Both withdrawn analyses descend from one CSV that a collaborator prepared from the source workbook. The tool and rules used to prepare it are not available. A row-by-row comparison with the workbook ([`compare_with_workbook.py`](modified_block0/scripts/compare_with_workbook.py), output [`workbook_comparison.csv`](modified_block0/workbook_comparison.csv)) shows:

| Column | Rows differing (of 92,160) | Workbook value in those rows |
| --- | ---: | --- |
| Timestamp | 92,160 | every timestamp shifted back by a constant 84 days 17:56:12 |
| Jumlah Orang (occupancy) | 79,280 | 0 in 62,698; empty in 2; another non-zero value in 16,580 |
| Tegangan (V) | 2,811 | 0 in all |
| Arus (A) | 1,178 | 0 in all |
| Daya (W) | 2,812 | 0 in all |
| Suhu (C) | 2 | 0 in 1; another value in 1 |
| Kelembaban (%) | 2 | 0 in all |

In the workbook the camera was not running for the first ~3 days and occupancy is 0 there; in the prepared CSV those rows carry occupancy values between 0 and 5. The occupancy variation that the withdrawn ablation relied on therefore does not come from the camera.

## Contents

### [replay_v1/](replay_v1/) — 22-fold replay (manuscript versions 1 and 2)

The prepared CSV repeated 22 times with shifted timestamps: 2,027,520 rows over 89.09 days (SHA-256 `ca7831a1…02a0e`). Because each block repeats the same measurements, the chronological training and test periods contain the same values. Its MAE, R², bootstrap interval and recommendation counts do not measure performance on unseen data, and the leakage-control claim did not hold for it.

| Path | Contents |
| --- | --- |
| `results/` | Frozen replay tables, metrics, predictions and figures (formerly `results/` at the repository root) |
| `notebooks/` | Reviewer walkthroughs of the replay; archived, not maintained, will not run from this location |
| `paper/` | Replay figures used in the manuscript |
| `scripts/` | Replay verification and figure scripts |
| `configs/` | Configuration as used for the replay |
| `evidence/` | Eight-row excerpt of the prepared CSV and its manifest |
| `audit_round2/` | Audit of 30 November 2026 that documented the 22-fold repetition |
| `EXPERIMENT_SUMMARY.md`, `evidence_fixes_report.md` | Summaries written for the replay |

The tags [`experiment-v1.0`](https://github.com/rehanalfarizu/new_jurnal/tree/experiment-v1.0) (commit `83433e4`) and [`experiment-v1.0-evidence`](https://github.com/rehanalfarizu/new_jurnal/tree/experiment-v1.0-evidence) (commit `ca1c8b4`) freeze this replay and are withdrawn with it. `tests/test_reproduction.py` still checks that the archived metrics match the archived predictions; that is an integrity check of the archive, not evidence for any claim.

### [modified_block0/](modified_block0/) — one block of the prepared CSV (manuscript version 3)

The first 92,160 rows of the replay (block 0), analyzed as the "primary four-day recording" in round 2. It is the modified copy described above. Its reports (`LAPORAN.md`, `PERBANDINGAN.md`, `verifikasi_replay.md`) and results are kept as they were; scripts refer to the folder's former name `eksperimen_4hari/`. The data files are private and not published.

## Timeline

| Date | Event |
| --- | --- |
| 28 Jul 2026 | A project note records that the 2,027,520 rows are 22 repetitions of one block, with changed zero electrical values and occupancy counts |
| Sep 2026 | Replay analysis frozen as `experiment-v1.0`; described as 2,027,520 records over 89.09 days |
| 11 Nov 2026 | Verification evidence added as `experiment-v1.0-evidence` |
| 30 Nov 2026 | Repository audit documents the 22-fold repetition again; block 0 analyzed as the four-day recording |
| 29 Dec 2026 | Editor asks for the analysis to be repeated on the workbook, because 79,280 occupancy values in the prepared CSV differ from it; all results above withdrawn and the analysis repeated on the workbook |
