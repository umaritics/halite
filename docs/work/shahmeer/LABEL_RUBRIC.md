# Label rubric (blind check of presumed negatives)

You see pairs of FAA Service Difficulty Reports from one airline. Each pair is a NEW report and an earlier PRIOR
report on the same aircraft. For each pair, answer one question:

**Is the NEW report a supplemental / follow-up report about the SAME difficulty event as the PRIOR report**, i.e. one the
operator could have headed "SUPPLEMENTAL REPORT FOR <prior report id>" (it updates, completes or corrects the prior
report: e.g. the investigation result, the part finally replaced, the corrected details of that same event)?

- `yes`: same event, the new report adds to or corrects the prior one.
- `no`: a different event (another defect, another location or part, or the same kind of defect found again later as a
  new occurrence), even if it is on the same aircraft or the same system.
- `unsure`: the texts do not let you decide.

Rules:
- Judge only from the two texts, the part names and the dates given. Do not guess what any system predicted.
- Note: a citation such as "SUPPLEMENTAL REPORT FOR ..." will not appear here; decide from content.
- A recurring fault (the same part failing again on a later flight) is `no` unless the text says it continues the
  same event.
- Write one short reason (under 20 words) per pair. No report text in the reason beyond a few words.

Output: a CSV with header `item,label,reason`, one row per item, labels exactly `yes`, `no` or `unsure`.
