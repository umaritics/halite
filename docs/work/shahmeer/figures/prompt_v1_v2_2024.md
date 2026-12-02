# Prompt v1 against v2, 2024

2024 · masking M2 · n = 1291 pairs (792 reports) · 95% bootstrap intervals clustered by new report

**Select year: not a test result**

Files: classify_2024_M2_phi4-mini_v1.json (n = 1291 pairs) and classify_2024_M2_phi4-mini_v2-unannounced.json (n = 1291 pairs), deployed pipeline (systems.deployed_end_to_end). Each panel runs 0-100%; dots are point estimates, whiskers 95% intervals.

| panel | series | value | low | high | source |
| --- | --- | --- | --- | --- | --- |
| Precision | Prompt v1 | 0.6536 | 0.6096 | 0.6951 | classify_2024_M2_phi4-mini_v1.json:systems.deployed_end_to_end.precision |
| Recall | Prompt v1 | 0.7576 | 0.7164 | 0.8000 | classify_2024_M2_phi4-mini_v1.json:systems.deployed_end_to_end.recall |
| False-link rate | Prompt v1 | 0.1777 | 0.1511 | 0.2032 | classify_2024_M2_phi4-mini_v1.json:systems.deployed_end_to_end.false_link_rate |
| Precision | Prompt v2-unannounced | 0.6732 | 0.6296 | 0.7119 | classify_2024_M2_phi4-mini_v2-unannounced.json:systems.deployed_end_to_end.precision |
| Recall | Prompt v2-unannounced | 0.8636 | 0.8284 | 0.8975 | classify_2024_M2_phi4-mini_v2-unannounced.json:systems.deployed_end_to_end.recall |
| False-link rate | Prompt v2-unannounced | 0.1855 | 0.1614 | 0.2135 | classify_2024_M2_phi4-mini_v2-unannounced.json:systems.deployed_end_to_end.false_link_rate |
