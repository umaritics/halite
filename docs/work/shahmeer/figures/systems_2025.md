# Systems compared, 2025

2025 · masking M2 · n = 520 pairs (314 reports) · 95% bootstrap intervals clustered by new report

**Held-out test, pre-registered (protocol-2025-v1)**

Files: classify_2025_M2_phi4-mini_v1.json (deployed pipeline and old system), baselines_2025_M2.json (best rule, top candidate only). Old system as deployed (threshold 0.5): precision = 1 - wrong_among_auto_links, recall = positives_auto_linked, false-link rate as recorded. Each panel runs 0-100%; dots are point estimates, whiskers 95% intervals.

| panel | series | value | low | high | source |
| --- | --- | --- | --- | --- | --- |
| Precision | Deployed pipeline (model) | 0.6287 | 0.5602 | 0.7024 | classify_2025_M2_phi4-mini_v1.json:systems.deployed_end_to_end.precision |
| Recall | Deployed pipeline (model) | 0.8089 | 0.7466 | 0.8690 | classify_2025_M2_phi4-mini_v1.json:systems.deployed_end_to_end.recall |
| False-link rate | Deployed pipeline (model) | 0.2066 | 0.1628 | 0.2521 | classify_2025_M2_phi4-mini_v1.json:systems.deployed_end_to_end.false_link_rate |
| Precision | Best rule (top candidate) | 0.9664 | 0.9355 | 0.9932 | baselines_2025_M2.json:rules.same_date_containment_0.95_new_longer.top_candidate_only.precision |
| Recall | Best rule (top candidate) | 0.9172 | 0.8735 | 0.9568 | baselines_2025_M2.json:rules.same_date_containment_0.95_new_longer.top_candidate_only.recall |
| False-link rate | Best rule (top candidate) | 0.0138 | 0.0028 | 0.0263 | baselines_2025_M2.json:rules.same_date_containment_0.95_new_longer.top_candidate_only.false_link_rate |
| Precision | Old system as deployed | 0.7565 | 0.6789 | 0.8333 | 1 - classify_2025_M2_phi4-mini_v1.json:handweighted_v0.as_deployed.wrong_among_auto_links |
| Recall | Old system as deployed | 0.5541 | 0.4733 | 0.6276 | classify_2025_M2_phi4-mini_v1.json:handweighted_v0.as_deployed.positives_auto_linked |
| False-link rate | Old system as deployed | 0.0771 | 0.0507 | 0.1050 | classify_2025_M2_phi4-mini_v1.json:handweighted_v0.as_deployed.false_link_rate |
