# Prompt v1 against v2, 2025

2025 · masking M2 · n = 520 pairs (314 reports) · 95% bootstrap intervals clustered by new report

**Held-out test, pre-registered (protocol-2025-v1)**

Files: classify_2025_M2_phi4-mini_v1.json (n = 520 pairs) and classify_2025_M2_phi4-mini_v2-unannounced.json (n = 520 pairs), deployed pipeline (systems.deployed_end_to_end). Each panel runs 0-100%; dots are point estimates, whiskers 95% intervals.

| panel | series | value | low | high | source |
| --- | --- | --- | --- | --- | --- |
| Precision | Prompt v1 | 0.6287 | 0.5602 | 0.7024 | classify_2025_M2_phi4-mini_v1.json:systems.deployed_end_to_end.precision |
| Recall | Prompt v1 | 0.8089 | 0.7466 | 0.8690 | classify_2025_M2_phi4-mini_v1.json:systems.deployed_end_to_end.recall |
| False-link rate | Prompt v1 | 0.2066 | 0.1628 | 0.2521 | classify_2025_M2_phi4-mini_v1.json:systems.deployed_end_to_end.false_link_rate |
| Precision | Prompt v2-unannounced | 0.6372 | 0.5701 | 0.7031 | classify_2025_M2_phi4-mini_v2-unannounced.json:systems.deployed_end_to_end.precision |
| Recall | Prompt v2-unannounced | 0.9172 | 0.8696 | 0.9565 | classify_2025_M2_phi4-mini_v2-unannounced.json:systems.deployed_end_to_end.recall |
| False-link rate | Prompt v2-unannounced | 0.2259 | 0.1808 | 0.2725 | classify_2025_M2_phi4-mini_v2-unannounced.json:systems.deployed_end_to_end.false_link_rate |
