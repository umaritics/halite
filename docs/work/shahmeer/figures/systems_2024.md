# Systems compared, 2024

2024 · masking M2 · n = 1291 pairs (792 reports) · 95% bootstrap intervals clustered by new report

**Select year: not a test result**

Files: classify_2024_M2_phi4-mini_v1.json (deployed pipeline and old system), baselines_2024_M2.json (best rule, top candidate only). Old system as deployed (threshold 0.5): precision = 1 - wrong_among_auto_links, recall = positives_auto_linked, false-link rate as recorded. Each panel runs 0-100%; dots are point estimates, whiskers 95% intervals.

| panel | series | value | low | high | source |
| --- | --- | --- | --- | --- | --- |
| Precision | Deployed pipeline (model) | 0.6536 | 0.6096 | 0.6951 | classify_2024_M2_phi4-mini_v1.json:systems.deployed_end_to_end.precision |
| Recall | Deployed pipeline (model) | 0.7576 | 0.7164 | 0.8000 | classify_2024_M2_phi4-mini_v1.json:systems.deployed_end_to_end.recall |
| False-link rate | Deployed pipeline (model) | 0.1777 | 0.1511 | 0.2032 | classify_2024_M2_phi4-mini_v1.json:systems.deployed_end_to_end.false_link_rate |
| Precision | Best rule (top candidate) | 0.9617 | 0.9395 | 0.9794 | baselines_2024_M2.json:rules.same_date_containment_0.95_new_longer.top_candidate_only.precision |
| Recall | Best rule (top candidate) | 0.8889 | 0.8582 | 0.9205 | baselines_2024_M2.json:rules.same_date_containment_0.95_new_longer.top_candidate_only.recall |
| False-link rate | Best rule (top candidate) | 0.0156 | 0.0083 | 0.0247 | baselines_2024_M2.json:rules.same_date_containment_0.95_new_longer.top_candidate_only.false_link_rate |
| Precision | Old system as deployed | 0.7915 | 0.7444 | 0.8370 | 1 - classify_2024_M2_phi4-mini_v1.json:handweighted_v0.as_deployed.wrong_among_auto_links |
| Recall | Old system as deployed | 0.5657 | 0.5185 | 0.6117 | classify_2024_M2_phi4-mini_v1.json:handweighted_v0.as_deployed.positives_auto_linked |
| False-link rate | Old system as deployed | 0.0659 | 0.0501 | 0.0830 | classify_2024_M2_phi4-mini_v1.json:handweighted_v0.as_deployed.false_link_rate |
