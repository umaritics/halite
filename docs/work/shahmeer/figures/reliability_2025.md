# Reliability of the score, 2025

2025 · masking M2 · n = 306 pairs (306 reports) · 95% bootstrap intervals clustered by new report

**Held-out test, pre-registered (protocol-2025-v1)**

Fitted logistic (rank-1 pairs): ECE 0.046 (0.038-0.069), Brier 0.032 (0.019-0.048).
Hand-weighted (rank-1 pairs): ECE 0.335 (0.288-0.392), Brier 0.359 (0.333-0.385).
File: heldout_2025_M2.json, the rank-1 block as_staging_scores_them. ECE is expected calibration error. Bins with no pairs are skipped. Point size encodes nothing; per-bin n is in the table. The dashed line is perfect calibration.

| series | bin | n | mean_p | observed_rate | value | low | high | source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Fitted logistic | 0.0-0.1 | 148 | 0.0047 | 0.0000 | - | - | - | heldout_2025_M2.json:calibration.logistic.as_staging_scores_them.reliability[0] |
| Fitted logistic | 0.1-0.2 | 5 | 0.1712 | 0.2000 | - | - | - | heldout_2025_M2.json:calibration.logistic.as_staging_scores_them.reliability[1] |
| Fitted logistic | 0.2-0.3 | 1 | 0.2534 | 0.0000 | - | - | - | heldout_2025_M2.json:calibration.logistic.as_staging_scores_them.reliability[2] |
| Fitted logistic | 0.3-0.4 | 3 | 0.3698 | 1.0000 | - | - | - | heldout_2025_M2.json:calibration.logistic.as_staging_scores_them.reliability[3] |
| Fitted logistic | 0.4-0.5 | 3 | 0.4688 | 1.0000 | - | - | - | heldout_2025_M2.json:calibration.logistic.as_staging_scores_them.reliability[4] |
| Fitted logistic | 0.5-0.6 | 3 | 0.5284 | 0.6667 | - | - | - | heldout_2025_M2.json:calibration.logistic.as_staging_scores_them.reliability[5] |
| Fitted logistic | 0.6-0.7 | 7 | 0.6620 | 1.0000 | - | - | - | heldout_2025_M2.json:calibration.logistic.as_staging_scores_them.reliability[6] |
| Fitted logistic | 0.7-0.8 | 14 | 0.7362 | 1.0000 | - | - | - | heldout_2025_M2.json:calibration.logistic.as_staging_scores_them.reliability[7] |
| Fitted logistic | 0.8-0.9 | 18 | 0.8632 | 1.0000 | - | - | - | heldout_2025_M2.json:calibration.logistic.as_staging_scores_them.reliability[8] |
| Fitted logistic | 0.9-1.0 | 104 | 0.9677 | 0.9615 | - | - | - | heldout_2025_M2.json:calibration.logistic.as_staging_scores_them.reliability[9] |
| Hand-weighted | 0.1-0.2 | 21 | 0.1500 | 0.5238 | - | - | - | heldout_2025_M2.json:calibration.handweighted.as_staging_scores_them.reliability[1] |
| Hand-weighted | 0.2-0.3 | 1 | 0.2900 | 1.0000 | - | - | - | heldout_2025_M2.json:calibration.handweighted.as_staging_scores_them.reliability[2] |
| Hand-weighted | 0.3-0.4 | 35 | 0.3223 | 0.5143 | - | - | - | heldout_2025_M2.json:calibration.handweighted.as_staging_scores_them.reliability[3] |
| Hand-weighted | 0.4-0.5 | 28 | 0.4157 | 0.3571 | - | - | - | heldout_2025_M2.json:calibration.handweighted.as_staging_scores_them.reliability[4] |
| Hand-weighted | 0.5-0.6 | 107 | 0.5071 | 0.7570 | - | - | - | heldout_2025_M2.json:calibration.handweighted.as_staging_scores_them.reliability[5] |
| Hand-weighted | 0.6-0.7 | 52 | 0.6498 | 0.5192 | - | - | - | heldout_2025_M2.json:calibration.handweighted.as_staging_scores_them.reliability[6] |
| Hand-weighted | 0.7-0.8 | 24 | 0.7504 | 0.0000 | - | - | - | heldout_2025_M2.json:calibration.handweighted.as_staging_scores_them.reliability[7] |
| Hand-weighted | 0.8-0.9 | 11 | 0.8491 | 0.0000 | - | - | - | heldout_2025_M2.json:calibration.handweighted.as_staging_scores_them.reliability[8] |
| Hand-weighted | 0.9-1.0 | 27 | 0.9207 | 0.0000 | - | - | - | heldout_2025_M2.json:calibration.handweighted.as_staging_scores_them.reliability[9] |
| Fitted logistic | ECE | - | - | - | 0.0463 | 0.0382 | 0.0687 | heldout_2025_M2.json:calibration.logistic.as_staging_scores_them.ece |
| Fitted logistic | Brier | - | - | - | 0.0320 | 0.0190 | 0.0476 | heldout_2025_M2.json:calibration.logistic.as_staging_scores_them.brier |
| Hand-weighted | ECE | - | - | - | 0.3355 | 0.2877 | 0.3924 | heldout_2025_M2.json:calibration.handweighted.as_staging_scores_them.ece |
| Hand-weighted | Brier | - | - | - | 0.3593 | 0.3334 | 0.3851 | heldout_2025_M2.json:calibration.handweighted.as_staging_scores_them.brier |
