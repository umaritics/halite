# Fixed-prompt interactive model comparison

Measurement role: `m4_comparison`. No model has been selected.
Runner hardware: `{"chip": "Apple M4", "machine": "arm64", "memory_bytes": 17179869184, "release": "27.0.0", "system": "Darwin"}`. Hardware describes the runner; even loopback can be a tunnel. Verify server placement before model selection.
Data year: 2024; twenty primary prompts (ten fact extraction, ten prose) plus ten paired no-evidence prose calls per model.
One warmup per active model/invocation excluded. Serial requests; latency includes provider load and network time.
Raw responses and exact prompts are retained in the response journal and packet. Provider failures count against valid-output share.
Checker status: experimental.

| Model | Arm | Task | Attempts | Responses | Valid output share | In-evidence citation share | Unsupported + uncited | Unsupported + uncited rate | Mean seconds / attempt | Median seconds / response |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| mistral:7b-instruct | evidence | facts | 10 | 10 | 1.0000 | unavailable | not applicable | unavailable | 5.7899 | 5.0568 |
| mistral:7b-instruct | evidence | prose | 10 | 10 | 1.0000 | 0.9423 | 64 | 0.7711 | 24.9189 | 25.0892 |
| mistral:7b-instruct | no_evidence | prose | 10 | 10 | 1.0000 | unavailable | 52 | 1.0000 | 8.8035 | 9.3571 |
| qwen2.5:7b-instruct | evidence | facts | 10 | 10 | 1.0000 | unavailable | not applicable | unavailable | 4.7478 | 4.9741 |
| qwen2.5:7b-instruct | evidence | prose | 10 | 10 | 1.0000 | 0.9630 | 81 | 0.9205 | 16.3033 | 15.4950 |
| qwen2.5:7b-instruct | no_evidence | prose | 10 | 10 | 1.0000 | unavailable | 51 | 1.0000 | 6.6538 | 5.9015 |

Unsupported rate includes uncited non-whitelisted sentences; null if any cited sentence is unrated or a provider attempt failed. This is checker output, not human ground truth.

The no-evidence arm has an empty evidence list at generation and L2 assessment. Missing citations are observable citation failures; they are not proof of false aircraft facts. No human-ground-truth accuracy is claimed.
Exact output-schema validity is not extraction accuracy. Report task-specific denominators and raw outputs when choosing the interactive model.
No held-out 2025 data was used. No model winner or probability wording is inferred.
