# Job-fair kit

| Version | Date | Author | Status |
| --- | --- | --- | --- |
| 1.0 | 14 Dec 2026 | Team Halite (drafted with agent assistance) | Proposed. Numbers are refreshed from the frozen results files in Week 11 |

The job fair (Weeks 12 to 14) is where industry meets Halite: airline and maintenance engineers, software companies
and recruiters. Missing it costs up to 30% of FYP-II marks. This kit makes sure every visitor, in two minutes or in
twenty, leaves understanding the problem, having seen the product work, and knowing what each of us built.

## 1. The booth

| Item | Plan |
| --- | --- |
| Primary laptop | The M4 running the **sovereign profile** offline: no venue Wi-Fi needed, and "pull the cable" works live |
| Second laptop | Staging in a browser, the Evaluation Lab and the status page; the backup recording ready to play |
| Tablet | Hangar mode on the investigation and Academy pages |
| Booth screen | The silent screen loop (`SH-F3`) when nobody is presenting |
| Phones | Two, to test the guest QR code each morning |
| Print | Poster, 50 handouts, a sign-up sheet for the 20-minute expert walkthrough |
| Power and cables | Two extension boards, HDMI and USB-C adapters, chargers for every device |
| Morning check (15 min) | Reset the demo workspaces; run demo steps 1, 6 and 8 once; check the QR on both phones; check staging health |

**Staffing:** at least two of us at the booth at all times: one presents, one looks after walkthrough sign-ups and
feedback. Interviews are scheduled around a rota written the day before.

## 2. The story at four lengths

**10 seconds (the hook).** "Halite remembers which past aircraft repairs were later proven wrong, so a technician
does not repeat them."

**30 seconds.** "In almost a third of FAA correction reports, the part first blamed was not the part finally found.
Search tools and chatbots serve that first report as if it were the answer. Halite links every correction to the
report it replaces, ranks causes only from evidence that still stands, shows the record behind every sentence, and
says 'not enough evidence' when it does not know. It runs on the airline's own server, so no data leaves the
building."

**2 minutes (a walk-up demo).** Pick the path that fits the visitor:

| Visitor | Show, in order |
| --- | --- |
| Airline or maintenance engineer | A new report rewrites history; the time machine; an investigation with a question and grounded sentences; the reliability radar; pull the cable |
| Software company or recruiter | The time machine; the Evaluation Lab (numbers with intervals); the status page (load, isolation, CI); one owner's code on request |
| Non-specialist | The 30-second story; the time machine; belief bars moving after one answer; the guest QR |

**5 minutes (the technical version).** The thesis; the four characteristics with one example each; the three
sub-problems and who owns each; one number per owner with its interval; the Academy and RQ5; what Halite is not.

### 2.1 Each owner's 30 seconds

Refresh the numbers from the frozen files in Week 11. Each sentence below names its source.

- **Umar.** "I built how Halite finds past cases and ranks parts. The hard part is that the first report often does
  not name the real cause, and a correction repeats its original, so a naive search leaks the answer. On held-out 2025
  FAA cases, my ranker puts the correct part first in one case in three, up from about one in seven for the system we
  started with, and the time machine shows exactly how one correction changes the answer."
  (`backend/evaluation/artifacts/b7_test_2025.json`: 33.3% top-1, n = 141; B0 14.9% in `docs/final1/umar_fyp1_final_status.md`.)
- **Shahmeer.** "I built how Halite decides which records can still be trusted. Announced corrections link by a rule
  with 96.6% precision; for the rest, a calibrated confidence decides what is safe to link automatically and what a
  supervisor must review, which cut the review queue from 446 to 84 in a staging dry run. I also made sure each
  operator's data stays its own." (`docs/work/shahmeer/RECORD_INTEGRITY_EVIDENCE.md`;
  `docs/work/umar/retriage_staging_20261206.txt`.)
- **Usman.** "I built how Halite decides what to say. It answers only when the evidence supports it, otherwise asks
  the single most informative question or says it does not know, and marks every sentence the evidence does not
  support. When Halite answers on held-out cases it is right 71% of the time, against 20% if it had to answer every
  time. The Academy then turns solved cases into training." (`docs/fyp1-final/DECISION_LAYER_DESIGN.md`.)

### 2.2 What Halite is not, said the same way every time

"Halite is decision support. It never approves a repair or certifies an aircraft; approved maintenance data and a
licensed engineer decide."

## 3. Question bank

### 3.1 From airline and maintenance visitors

| Question | Honest answer |
| --- | --- |
| Where does our data go? | Nowhere in the sovereign profile: local model, local databases, no outbound calls. The status page shows it |
| Can another airline see our records? | No. Every record belongs to an operator workspace; a security suite checks every route for cross-operator reads |
| How does it get our data? | CSV import, typed reports, PDF and DOCX with per-field checks. A direct connection to a maintenance system would be a pilot project |
| Does it replace AMOS, TRAX or our records system? | No. It reads records and adds diagnostic memory: which history still stands and what it suggests |
| What if it is wrong? | It shows evidence, not orders; it abstains when evidence is thin; a licensed engineer decides |
| Why is top-1 only about one in three? | Many first reports never name the real cause; the text alone cannot always close that gap. Top-5 is about one in two, and Halite asks questions and abstains rather than guess |
| Has an airline used it? | Say exactly what the outreach log shows, no more. If nobody has, say we tested with declared participants and would welcome a pilot |
| What does it cost to run? | It runs on one modest server (the measured requirement from the install trial) |
| Does it work for our fleet type? | It was evaluated on FAA reports across many types; your own history would need its own evaluation before any claim |

### 3.2 From software companies and recruiters

| Question | Prepare |
| --- | --- |
| What exactly did you build? | Your owned packages and pages, with one design decision and its rejected alternative |
| What was the hardest bug? | One real defect from the system test report, how you found it and the test that now guards it |
| How did you use AI tools? | What the agents produced, what you checked, changed or rejected (from your decision diary and Form 13) |
| How do you know it works? | Held-out year, baselines, intervals, human studies; one number and its limit |
| Why not just use ChatGPT? | A chatbot does not know which records were corrected, cannot prove its sentences, and does not abstain; and an airline will not send its records to a public model |
| What would you do differently? | One honest point from your reflective account |

### 3.3 From our FYP-I Final panel (and anyone who asks the same)

Refresh answers from the decision records of `UM-E9`, `SH-E7` and `UM-E10` once those packages close.

| Question | Who answers | Honest answer (outline until the packages close) |
| --- | --- | --- |
| Why a graph database instead of another NoSQL store? | Umar | Neo4j is itself NoSQL (the graph family). Our defining work is relationship queries whose links change after write (supersession with provenance, evidence paths, same-part across aircraft). We measured those queries against a document model; search itself runs in-process (BM25, dense, reranker), so the graph is the system of record, not the search engine |
| Why RBAC instead of ABAC? | Shahmeer | Roles decide capabilities (diagnose, accept a link, invite, instruct). Attributes decide organisation, ownership and record state. That hybrid is written as one policy module. Full ABAC needs a large, changing attribute set and a policy engine we do not have; if an airline later needs station-based rules, they plug into the same module |
| Why train on earlier years and test on a later year instead of merging? | Umar, then each owner | We already merge the past for every query. What we refuse is letting a test query see its own future. Corrections repeat their originals, so a random split over pooled years leaks near-copies into training; we measured that inflation on 2023 to 2024 without touching 2025 |

### 3.4 From the panel's question bank (handbook Appendix B)

Which part is technically hard, and why is it not a course project? What breaks if this component fails? Show the
file that implements this feature. What exactly did the tool do, and what did you add? Show one failed test or edge
case. What metric proves usefulness, and what limitation remains? Each member answers for their own work first.

## 4. Feedback and contacts

- **Expert walkthrough:** a visitor with maintenance experience who agrees gives 20 minutes for the short walkthrough
  and the SUS (`HUMAN_STUDIES.md` section 3.3), with consent. Report it separately from full UAT sessions.
- **Feedback form:** three questions (what would stop you using this, what would make you use it, what is missing),
  anonymous unless they leave contact details.
- **Organisations** that show interest go into the outreach log the same day, with what was said, in their words.
- **Follow-ups** within a week: a thank-you, the handout, and what we changed because of their feedback.

## 5. Rules at the booth

- Never imply a partnership, endorsement or deployment that does not exist in writing.
- Never quote an industry cost or statistic we cannot cite.
- Say "score", "support" and "descriptive" exactly as the product does.
- Admit limits before being asked. It reads as confidence, and it is the truth.
- Use the visitor's words, not ours: "repeat defect", "unjustified removal", "the part that was actually found".
- Keep personal data of visitors private; nothing goes into git.

## 6. Graduate directory and CVs

Each member submits a CV, the project description and photos on time. On the CV, describe ownership precisely with
the numbers and their sources, for example "Designed and built the record-integrity layer: rule-based correction
linking at 96.6% precision on held-out FAA data; calibrated routing that cut a review queue from 446 to 84 in a
staging dry run; multi-tenant isolation verified across every API route". Link the repository and a short demo video.

## 7. After the fair

Within a week: record what visitors said in Form 10 as input for final touches (`TM-F1`), act on what can be done
without new scope, and move the rest to future work in the report.
