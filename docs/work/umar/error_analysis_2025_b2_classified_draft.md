# Retrieval Error Analysis — 30 Held-Out 2025 Failures

**Owner:** Muhammad Umar (V1 — Retrieval & Ranking)  
**Method under review:** B2 (BM25 lexical) on the 2025 held-out correction pairs  
**Export:** `python -m evaluation.error_analysis_export --pairs data/evaluation/correction_pairs.csv --split test --ranker b2 --limit 30`  
**Source texts:** `backend/data/raw/SDR-2025.csv`  
**Working sheet:** [`error_analysis_2025_b2_sheet.csv`](error_analysis_2025_b2_sheet.csv)

Each case is a superseded original report paired with its correcting report. A failure means the true repaired part was not ranked Top-1. Categories below are assigned from the original narrative, the correcting narrative, the stored part labels, and the predicted Top-5.

---

## 1. Summary by Failure Cause (30 Cases)

| Cause category | Count | Share | What goes wrong |
| --- | ---: | ---: | --- |
| `symptom_root_cause_shift` | 17 | 56.7% | Original narrative describes a cockpit symptom, alert, or indicating subsystem, while the correcting report repairs a distinct upstream/downstream component with weak lexical overlap. |
| `part_taxonomy_synonymy` | 6 | 20.0% | Coarse or sibling part nouns in the original label/narrative do not match the exact repaired taxonomy string (`SIGN`/`LIGHT`, `DOOR`/`THRESHOLD`, `TUBING`/`TUBE`). |
| `blank_original_part_multi_cause` | 3 | 10.0% | Original `PartName` is blank and the symptom (odor, vibration) can map to several ATA families. |
| `near_miss_top5_aggregation` | 3 | 10.0% | True target appears in the Top-5 (`APU` #3, `OVEN` #2, `RIB` #3) but loses Top-1 to higher-frequency generic parts. |
| `early_year_sparse_history` | 1 | 3.3% | Very early January 2025 query on a 2025-only local slice has almost no prior history, so background noise dominates. |

---

## 2. Case-by-Case Classification

| # | Superseded ID | Superseding ID | Tail | Orig Part → Target Part | Rank | Predicted Top-5 | Category | Notes |
| ---: | --- | --- | --- | --- | :---: | --- | --- | --- |
| 1 | `AALA202501025620` | `AALA202501035620` | `811NN` | `SIGN` → `SIGN` | MISS | `BOTTLE, BATTERY, LAMP, DAMPER, DIAPHRAGM` | `part_taxonomy_synonymy` | Missing exit SIGN write-up; shop replaced emergency aisle light assembly. Ranker chased lighting siblings (`LAMP`/`BATTERY`) instead of `SIGN`. |
| 2 | `AALA202501034549` | `AALA202501074549` | `991AN` | `PUMP` → `PUMP` | MISS | `BOTTLE, SIGN, DOOR, LANDING GEAR, LEVER` | `early_year_sparse_history` | 3 Jan 2025 fuel boost-pump pressure light. Target is `PUMP`, but sparse early-year history filled Top-5 with unrelated generics. |
| 3 | `AALA202501095866` | `AALA202501135866` | `962AN` | `INDICATOR` → `COMPENSATOR` | MISS | `PUMP, FUEL CAP, FITTING, FUEL SYS, WARNING MESSAGE` | `symptom_root_cause_shift` | Fuel imbalance / inoperative quantity indicator; tank #1 compensator replaced (AMM 28-41-21). |
| 4 | `AALA202501088435` | `AALA202501138435` | `924AN` | `WARNING MESSAGE` → `INTERRUPTER` | MISS | `PUMP, DOOR, SIGN, LANDING GEAR, LEVER` | `symptom_root_cause_shift` | Repeat center-tank boost-pump light; pump plus Universal Fault Interrupter replaced. |
| 5 | `AALA202501130507` | `AALA202501246707` | `338RS` | `HYDRAULIC SYSTEM` → `OIL FILTER` | MISS | `PUMP, LANDING GEAR, WARNING MESSAGE, ANTI-ICE SYSTEM, GENERATOR` | `symptom_root_cause_shift` | HYD SYS-B loss plus Engine #2 oil-filter bypass; oil cartridge filter and EDP changed. |
| 6 | `AALA202501160287` | `AALA202501240287` | `815NN` | `INDICATOR` → `TRANSMITTER` | MISS | `PUMP, COMPENSATOR, HYDRAULIC SYSTEM, DOOR, SIGN` | `symptom_root_cause_shift` | Fuel-flow indicator inop; fuel transmitter cannon plug cleaned and secured. |
| 7 | `AALA202501136333` | `AALA202501186333` | `132AN` | *(blank)* → `CONTROL SERVO` | MISS | `DOOR LATCH, SLIDE, STRAP, SENSOR, SAFETY VALVE` | `blank_original_part_multi_cause` | Blank part + severe tail vibration; elevator control servo (and hinge fittings) replaced. |
| 8 | `AALA202501151933` | `AALA202501181933` | `832AW` | `LIGHT` → `CIDS` | MISS | `LIGHT, BATTERY, FLASHLIGHT, HYDRAULIC SYSTEM, BATTERY PACK` | `symptom_root_cause_shift` | Intercom / emergency-light stuck-on symptoms; `#1 CIDS` director replaced. |
| 9 | `AALA202501299860` | `AALA202501304517` | `960AN` | `FUEL SYS` → `CHECK VALVE` | MISS | `FUEL TANK, COMPENSATOR, PUMP, CANISTER, FITTING` | `symptom_root_cause_shift` | Suspected quantity indication problem; boost-pump check valves and bypass valve replaced. |
| 10 | `AALA202501105255` | `AALA202501155255` | `908NN` | `INDICATION SYS` → `COMPENSATOR` | MISS | `PUMP, WARNING MESSAGE, LANDING GEAR, INDICATOR, FITTING` | `symptom_root_cause_shift` | Gate fuel imbalance / left quantity indication inop; tank 5/6 compensators replaced. |
| 11 | `AALA202501137877` | `AALA202501159236` | `816NN` | `TRANSFER SYS` → `COMPENSATOR` | MISS | `PUMP, INDICATION SYS, INDICATOR, FUEL CAP, FUEL SYS` | `symptom_root_cause_shift` | Center-tank transfer and EICAS quantity faults; tank 4/5 compensators replaced. |
| 12 | `AALA202502044551` | `AALA202502074551` | `893NN` | `LANDING GEAR` → `BYPASS VALVE` | MISS | `OIL SYSTEM, DOOR, GEAR, DRIVE ASSY, HEAT EXCHANGER` | `symptom_root_cause_shift` | Gear would not retract; landing-gear selector valve replaced (logged as bypass valve). |
| 13 | `AALA202502049343` | `AALA202502079343` | `890NN` | `BUTTON` → `FLASHLIGHT ASSY` | MISS | `BATTERY, FLASHLIGHT, DOOR, BATTERY PACK, COTTER PIN` | `part_taxonomy_synonymy` | Flashlight test button inop; retrieved flashlight/battery family but missed exact `FLASHLIGHT ASSY` label. |
| 14 | `AALA202502049012` | `AALA202502079012` | `819AN` | `DRIVE ASSY` → `WIRE` | MISS | `DOOR, WARNING MESSAGE, OIL SYSTEM, HEAT EXCHANGER, ACTUATOR` | `symptom_root_cause_shift` | Repeated slat-drive message; chafed wire at slat skew sensor 8. |
| 15 | `AALA202501312619` | `AALA202502042619` | `953NN` | `STRUCTURE` → `HINGE` | 15 | `DOOR, LOCK, DOOR LATCH, COTTER PIN, TRIM PANEL` | `part_taxonomy_synonymy` | Sticky lavatory-D door; hinge adjusted at rank 15 behind door/latch vocabulary. |
| 16 | `AALA202502031958` | `AALA202502111958` | `943AN` | *(blank)* → `APU` | 3 | `A/C PACK, ENGINE, APU, FILTER, POWER UNIT` | `near_miss_top5_aggregation` | Dirty-sock / burning-oil odor; `APU` at #3 behind pack and engine. |
| 17 | `AALA202502034535` | `AALA202502114535` | `960AN` | `INDICATION SYS` → `CONNECTOR` | MISS | `CANISTER, PUMP, FUEL CELL, FUEL CAP, TRANSMITTER` | `symptom_root_cause_shift` | Fuel quantity indication discrepancy; loose harness connector on fuel probe. |
| 18 | `AALA202502104415` | `AALA202502114415` | `980NN` | `LIGHT` → `CONNECTOR` | 7 | `LIGHT, FLASHLIGHT, DOOR, SIGN, WIRE` | `symptom_root_cause_shift` | Ceiling emergency light dark at row 32; connector was unplugged (rank 7). |
| 19 | `AALA202502106308` | `AALA202502116308` | `980NN` | `LIGHT` → `CONNECTOR` | 8 | `LIGHT, FLASHLIGHT, DOOR, SIGN, WIRE` | `symptom_root_cause_shift` | Same pattern on tail `980NN` row 23; connector re-seated (rank 8). |
| 20 | `AALA202502033159` | `AALA202502133159` | `996NN` | `PUMP` → `CONNECTOR` | MISS | `BOTTLE, PUMP, PRESSURE SWITCH, CHECK VALVE, INDICATION SYS` | `symptom_root_cause_shift` | Left aft fuel-pump low-pressure light; damaged pin on connector `D05342J`. |
| 21 | `AALA202502126446` | `AALA202502136446` | `336RU` | `OVEN` → `OVEN` | 2 | `DOOR, OVEN, LIGHT, FLASHLIGHT, BUTTON` | `near_miss_top5_aggregation` | Burnt-smell galley oven; `OVEN` #2 behind high-document-count `DOOR`. |
| 22 | `AALA202502073801` | `AALA202502223801` | `775XF` | *(blank)* → `TRANSFER TUBE` | MISS | `DOOR, A/C PACK, FILTER, COTTER PIN, FLASHLIGHT` | `blank_original_part_multi_cause` | Cabin/cockpit odor with blank part; APU oil-cooling transfer tube leak. |
| 23 | `AALA202502143981` | `AALA202502243981` | `941AN` | `PUMP` → `INTERRUPTER` | MISS | `BOTTLE, PUMP, PRESSURE SWITCH, CONNECTOR, ELEC CONNECTOR` | `symptom_root_cause_shift` | Center fuel-pump low-pressure light; corroded GFI interrupter replaced. |
| 24 | `AALA202502213381` | `AALA202502243381` | `315SD` | `TUBE` → `TUBE` | MISS | `GIRT BAR, LIGHT, DOOR, WIRE, CONNECTOR` | `part_taxonomy_synonymy` | Heatshrink tubing / girt-bar clip wording; taxonomy stores `TUBE`, so `GIRT BAR` ranked #1. |
| 25 | `AALA202502128795` | `AALA202502258795` | `905AU` | *(blank)* → `TRANSFER TUBE` | MISS | `DOOR, LIGHT, BUTTON, FLASHLIGHT, A/C PACK` | `blank_original_part_multi_cause` | Dirty-sock odor on descent; APU cooling-fan transfer-tube seal leak. |
| 26 | `AALA202502246076` | `AALA202502266076` | `919AN` | `DOOR` → `THRESHOLD` | MISS | `DOOR, DOOR LATCH, TRIM PANEL, POST, ROLLER` | `part_taxonomy_synonymy` | Sticky aft lavatory door; replaced door threshold (subcomponent). |
| 27 | `AALA202502272383` | `AALA202502282383` | `912UY` | `HYDRAULIC LINE` → `HYDRAULIC LINE` | MISS | `A/C PACK, PUMP, CONNECTOR, OIL SYSTEM, PROXIMITY SENSOR` | `part_taxonomy_synonymy` | Green hydraulic reservoir ECAM + chafed pylon pressure line; stored `HYDRAULIC LINE` lost to broader fluid tokens. |
| 28 | `AALA202502275537` | `AALA202502285537` | `187US` | `SMOKE WARNING` → `EXTINGUISHER` | MISS | `DOOR, A/C PACK, ENGINE, OVEN, PUMP` | `symptom_root_cause_shift` | Cargo smoke discharge lights without ECAM; cargo fire extinguisher bottle replaced. |
| 29 | `AALA202502261840` | `AALA202503101840` | `558UW` | `ENGINE` → `BLEED VALVE` | MISS | `A/C PACK, OIL SYSTEM, DOOR, PUMP, STOP FITTING` | `symptom_root_cause_shift` | Engine #2 stall at FL350; 7th/10th-stage bleed valves and solenoids replaced. |
| 30 | `AALA202502050046` | `AALA202503110046` | `981AN` | `RIB` → `RIB` | 3 | `HINGE FITTING, DOOR, RIB, FLASHLIGHT, BUTTON` | `near_miss_top5_aggregation` | Horizontal-stabilizer rib crack named in text; `RIB` #3 behind hinge fitting and door. |

---

## 3. Implications for FYP-II

1. **Symptom-to-root-cause gaps dominate (~57%).** Initial SDRs often name the alert or indicating part (`INDICATOR`, `PUMP`, `LIGHT`, `ENGINE`), while resolution lives one hop away (`COMPENSATOR`, `TRANSMITTER`, `CONNECTOR`, `WIRE`, `BLEED VALVE`). Mined `(SymptomPattern)-[:RESOLVED_BY]->(Part)` edges from `named_to_named` correction pairs are the highest-leverage FYP-II graph addition.
2. **Taxonomy normalization (~20%).** Aligning near-synonyms (`SIGN`/`LIGHT`, `FLASHLIGHT`/`FLASHLIGHT ASSY`, `HEATSHRINK TUBING`/`TUBE`, `DOOR`/`THRESHOLD`, `PRESSURE LINE`/`HYDRAULIC LINE`) should reduce sibling-assembly misses.
3. **Near-miss aggregation (~10%).** Exact named parts (`OVEN`, `RIB`, `APU`) already appear in Top-5 but lose to high-frequency generics (`DOOR`). Score normalization or a light reranker is warranted before claiming further Top-1 gains.
4. **Protocol note.** This worksheet used B2 on the local 2025 slice. Production best method is B5 (BM25+dense RRF). Re-running the exporter with `--ranker b5` on the staging VM (full 2023–2025 corpus + FastEmbed) is optional follow-up, not required to interpret these failure modes.

---
