# Reliability of the score, 2024

2024 · masking M2 · n = 761 pairs (761 reports) · 95% bootstrap intervals clustered by new report

**Select year: not a test result**

Fitted logistic (rank-1 pairs): ECE 0.047 (0.039-0.061), Brier 0.035 (0.026-0.044).
Hand-weighted (rank-1 pairs): ECE 0.308 (0.272-0.344), Brier 0.364 (0.348-0.381).
File: calibration_2024_M2.json, the rank-1 block as_staging_scores_them. ECE is expected calibration error. Bins with no pairs are skipped. Point size encodes nothing; per-bin n is in the table. The dashed line is perfect calibration.

| series | bin | n | mean_p | observed_rate | value | low | high | source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Fitted logistic | 0.0-0.1 | 368 | 0.0054 | 0.0027 | - | - | - | calibration_2024_M2.json:logistic.as_staging_scores_them.reliability[0] |
| Fitted logistic | 0.1-0.2 | 14 | 0.1423 | 0.0000 | - | - | - | calibration_2024_M2.json:logistic.as_staging_scores_them.reliability[1] |
| Fitted logistic | 0.2-0.3 | 5 | 0.2344 | 0.8000 | - | - | - | calibration_2024_M2.json:logistic.as_staging_scores_them.reliability[2] |
| Fitted logistic | 0.3-0.4 | 7 | 0.3567 | 0.7143 | - | - | - | calibration_2024_M2.json:logistic.as_staging_scores_them.reliability[3] |
| Fitted logistic | 0.4-0.5 | 9 | 0.4556 | 0.8889 | - | - | - | calibration_2024_M2.json:logistic.as_staging_scores_them.reliability[4] |
| Fitted logistic | 0.5-0.6 | 12 | 0.5557 | 1.0000 | - | - | - | calibration_2024_M2.json:logistic.as_staging_scores_them.reliability[5] |
| Fitted logistic | 0.6-0.7 | 20 | 0.6671 | 1.0000 | - | - | - | calibration_2024_M2.json:logistic.as_staging_scores_them.reliability[6] |
| Fitted logistic | 0.7-0.8 | 27 | 0.7458 | 0.9259 | - | - | - | calibration_2024_M2.json:logistic.as_staging_scores_them.reliability[7] |
| Fitted logistic | 0.8-0.9 | 46 | 0.8603 | 0.9783 | - | - | - | calibration_2024_M2.json:logistic.as_staging_scores_them.reliability[8] |
| Fitted logistic | 0.9-1.0 | 253 | 0.9699 | 0.9644 | - | - | - | calibration_2024_M2.json:logistic.as_staging_scores_them.reliability[9] |
| Hand-weighted | 0.1-0.2 | 46 | 0.1500 | 0.7609 | - | - | - | calibration_2024_M2.json:handweighted.as_staging_scores_them.reliability[1] |
| Hand-weighted | 0.2-0.3 | 1 | 0.2900 | 1.0000 | - | - | - | calibration_2024_M2.json:handweighted.as_staging_scores_them.reliability[2] |
| Hand-weighted | 0.3-0.4 | 86 | 0.3167 | 0.5581 | - | - | - | calibration_2024_M2.json:handweighted.as_staging_scores_them.reliability[3] |
| Hand-weighted | 0.4-0.5 | 37 | 0.4159 | 0.3514 | - | - | - | calibration_2024_M2.json:handweighted.as_staging_scores_them.reliability[4] |
| Hand-weighted | 0.5-0.6 | 279 | 0.5053 | 0.6452 | - | - | - | calibration_2024_M2.json:handweighted.as_staging_scores_them.reliability[5] |
| Hand-weighted | 0.6-0.7 | 159 | 0.6477 | 0.5472 | - | - | - | calibration_2024_M2.json:handweighted.as_staging_scores_them.reliability[6] |
| Hand-weighted | 0.7-0.8 | 58 | 0.7502 | 0.0000 | - | - | - | calibration_2024_M2.json:handweighted.as_staging_scores_them.reliability[7] |
| Hand-weighted | 0.8-0.9 | 57 | 0.8491 | 0.0000 | - | - | - | calibration_2024_M2.json:handweighted.as_staging_scores_them.reliability[8] |
| Hand-weighted | 0.9-1.0 | 38 | 0.9342 | 0.0000 | - | - | - | calibration_2024_M2.json:handweighted.as_staging_scores_them.reliability[9] |
| Fitted logistic | ECE | - | - | - | 0.0471 | 0.0390 | 0.0608 | calibration_2024_M2.json:logistic.as_staging_scores_them.ece |
| Fitted logistic | Brier | - | - | - | 0.0349 | 0.0260 | 0.0443 | calibration_2024_M2.json:logistic.as_staging_scores_them.brier |
| Hand-weighted | ECE | - | - | - | 0.3080 | 0.2725 | 0.3439 | calibration_2024_M2.json:handweighted.as_staging_scores_them.ece |
| Hand-weighted | Brier | - | - | - | 0.3643 | 0.3477 | 0.3805 | calibration_2024_M2.json:handweighted.as_staging_scores_them.brier |
