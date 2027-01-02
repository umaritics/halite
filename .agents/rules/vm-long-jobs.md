---
description: Enforce nohup / detached execution and session-close checkback reporting for VM computations > 30 minutes
---

# VM Long Computations (> 30 Minutes)

Whenever a computation on the staging VM (`umar@dev1.corp.curatech.pk`) is expected to take **more than ~30 minutes** (based on `docs/fyp2/COMPUTE_RUNBOOK.md` calibrated rates or `docs/compute/QUEUE.md` `Expected runtime`), or is an unmeasured heavy benchmark/embedding/LLM job:

1. **Always run detached with `nohup` (or `scripts/vm/run_job.py --detach`)** so the job is not tied to the active SSH session.
2. Verify in the first few seconds that the process/container started cleanly (`pid` alive and initial log lines clean, no immediate error).
3. **Immediately inform the user** in your reply:
   - The job is running detached on the VM with `nohup` (include `job_id`, `pid`, and log/receipt paths).
   - They can **safely close this session**.
   - The **exact PKT (`+05:00`) checkback time** (current time + calibrated runtime estimate).
