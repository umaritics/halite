# Actual phi4-mini reference at a 180-second deadline

Source/deployed revision `326cd885bb21e53019f25a6cfae82164bfba0a6a`.
Real hosted run [44984568357](https://github.com/umaritics/halite/actions/runs/44984568357)
finished with failure on 2026-11-22 at 05:03 UTC after all 30 attempts. One excluded
warmup is retained. These are staging CPU results, not M4 measurements.

| Task and arm | Attempts | Responses | Valid output share | Mean seconds per attempt | Median seconds per response |
| --- | --- | --- | --- | --- | --- |
| Facts with evidence | 10 | 10 | 100% | 40.28 | 36.43 |
| Prose with evidence | 10 | 4 | 40% | 164.56 | 148.24 |
| Prose without evidence | 10 | 10 | 100% | 52.99 | 46.29 |

Six evidence-prose requests recorded `TimeoutError` at approximately 180 seconds.
Their times remain in the attempt mean and their failures count against output
validity; they are not dropped or replaced. A complete journal is not an accepted
error-free measurement: the outer operation correctly failed. Its original
postflight was skipped because the quality gate raised before that step.

Facts validity means schema correctness, not extraction accuracy. Four returned
evidence-prose responses contained 25 citation occurrences, of which 24 were in
the supplied evidence. This selected subset cannot establish the full arm's
support accuracy. The baseline contained 47 unapproved uncited sentences; that
is not proof of 47 false statements. No accepted checker thresholds or human
ground truth were used, so semantic unsupported rates remain unavailable.

Independent scalar arithmetic, prompt hashes, exact frozen packet, method hashes,
raw assessments, task/arm coverage, warmup and journal checksum were replayed by:

```sh
python3 -S docs/work/usman/verify_reference_measurement.py --failed-attempt \
  docs/work/usman/evidence/phase25-reference-deadline/attempt-180s
```

This mode verifies failure evidence and explicitly returns
`measurement_accepted: false`; normal verifier mode still requires full success.
Raw artifacts and verification are retained in the phase25 evidence directory.

## State and remedy

The read-only observer run
[44987794344](https://github.com/umaritics/halite/actions/runs/44987794344)
found the same model container, running with zero restarts and no OOM event,
under the existing 4 GiB and two-CPU limits. Its after-job snapshot showed idle
CPU and 3.279 GiB memory use. Bounded server logs included six roughly-three-minute
HTTP 500 completions; journal errors are the authoritative client observations.
A separate public-health check confirmed unchanged revision and 2,079 records.
These are explicitly independent after-job checks, not retroactively inserted
original postflight output. The laptop ran no inference.

Prepare a separately labelled 600-second-deadline run using the same prompts,
order, model digest, context, prediction cap and seed. The workflow bound becomes
330 minutes to accommodate all 31 serial requests at that ceiling. Only the
client deadline changes; retain this original 180-second result. Longer completion
does not establish acceptable interactive latency or improve this deadline result.
Move the postflight ahead of the provider-error rejection so failed collected
attempts also retain after-health and safe model-state evidence.

Merge/release the verified instrumentation and run the public website check
before starting the next source-pinned measurement. Do not silently retry only
the six failed cases or pool the two deadlines into a single comparison.

---

# Completed phi4-mini staging reference at a 600-second deadline (2026-12-05)

Source/deployed revision `7c212659068f1a454ebe5aebe3e1bb196c453406` (`phi4-mini:latest`, digest `78fad5d182a7c330...`, 3.8B Q4_K_M on 2 CPU / 4 GiB staging VM).
Real hosted run [47524371435](https://github.com/umaritics/halite/actions/runs/47524371435) completed with **status `success` (`30/30` responses, `0` errors)** on 2026-12-05 at 14:11 UTC (`52m 19s`, plus 1 excluded warmup). Replayed and verified (`measurement_accepted: true`, `postflight_in_original_run: true`, unchanged `2,079` records) via `verify_reference_measurement.py` and retained in `backend/investigation/experiments/results/staging_reference_600s_v1/`.

| Task and arm | Attempts / Responses | Valid output share | Mean seconds / attempt | Median seconds / response | Max seconds |
| --- | --- | ---: | ---: | ---: | ---: |
| Facts with evidence | 10 / 10 | 100% | 45.24 s | 41.41 s | — |
| Prose with evidence | 10 / 10 | 100% | 206.16 s | 216.15 s | 265.37 s |
| Prose without evidence | 10 / 10 | 100% | 59.92 s | 51.11 s | 121.19 s |

## Grounded-vs-No-Evidence Prose Comparison (`score_reference_grounding.py`)

Applying the experimental calibrated lexical thresholds from `grounding_calibration_v1` (`theta_lo = 0.4`, `theta_hi = 1.0`, `lexical_weight = 1`, `whitelist = []`) across all `30` completed `phi4-mini` calls:

| Arm (10 cases each) | Citations (`valid / total`) | In-evidence share | Sentences (`weak / unsupported / uncited`) | Unsupported + uncited rate |
| --- | ---: | ---: | ---: | ---: |
| **Halite evidence prose** | `64 / 66` | **96.97%** | `143` (`20` weak, `26` unsupported, `97` uncited; `0` supported) | `123 / 143` (**86.01%**) |
| **No-evidence baseline prose** | `0 / 0` | `n/a` (`0%`) | `47` (`0` weak, `0` unsupported, `47` uncited) | `47 / 47` (**100.0%**) |

**Interpretation & honesty bounds:**
1. **Latency confirms hardware separation:** Raising the deadline to 600s eliminated all 180s timeouts (`10/10` evidence-prose replies succeeded between `109.6 s` and `265.4 s`, median `216.15 s`). Because ~3.5 minutes per reply is unsuitable for live panel interaction, staging safely keeps deterministic degraded mode as contingency while interactive 7B–8B models belong on M4-class hardware (`AGENT_GUIDE_USMAN.md` §4.13).
2. **Evidence anchoring vs strict lexical matching:** Halite's evidence-supplied prompt produces **`96.97%` (`64/66`) valid in-evidence citations** compared to **`0` (`0/47` sentences)** under no-evidence prompting. However, `phi4-mini` paraphrases narratives (scoring `20` cited sentences as `weak` rather than `theta_hi=1.0` `supported`) and omits inline `[ID]` tags on `97` transition/advisory sentences, yielding `86.01%` strict `unsupported + uncited` vs `100.0%` baseline. These grounding scores come from the blinded dual-AI-rater lexical calibration (`kappa = 0.861`), not human reviewers.
