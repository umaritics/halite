# FAA Maintenance Abbreviations Audit — 100 Sampled 2025 Narratives (Draft for Umar)

> **Source:** Verbatim inspection of all 100 rows exported to [`docs/work/umar/narrative_sample_100.csv`](narrative_sample_100.csv) (`seed=42`, sampled from `backend/data/raw/SDR-2025.csv`).
> **Policy note (`AGENT_GUIDE_UMAR.md §4.2 & §7`):** Per vertical rules, `backend/retrieval/text.py::ABBREVIATIONS` is intentionally left for Umar to decide. Only abbreviations **directly observed in these 100 narratives** are listed below; adding any of them to BM25 tokenization requires re-evaluating on the **2024 tune split** before touching 2025.

---

## 1. Documentation & Authority References

| Token(s) seen | Expansion (aviation domain) | Example `record_id` in `narrative_sample_100.csv` |
| --- | --- | --- |
| `AMM` | Aircraft Maintenance Manual | `SWAA2025033103168`, `DALA2025061604547`, `AALA202506202086` |
| `SRM` | Structural Repair Manual | `REXA2025012100064`, `DALA2025072205505`, `SWAA2025041403932` |
| `FIM`, `F.I.M.` | Fault Isolation Manual | `CALA2025031902946`, `FDEA202506241036`, `QXEA2025031700061` |
| `WDM` | Wiring Diagram Manual | `AALA202503103539`, `SWAA2025021294094` |
| `CMM` | Component Maintenance Manual | `AALA202507153968`, `AALA202506133104` |
| `MM`, `M/M` | Maintenance Manual | `DALA2025020500902`, `FDEA202501280146`, `QXEA2025031700061` |
| `SWPM`, `SOPM` | Standard Wiring / Overhaul Practices Manual | `AALA202503103539`, `SWAA2025072486799` |
| `MPM`, `NDT`, `NDTM` | Maintenance Procedures Manual / Non-Destructive Testing (Manual) | `SWAA2025041403932`, `SWIA2026022575330` |
| `EA`, `ERA`, `REO`, `DWG` | Engineering Authorization / Repair Authorization / Repair Engineering Order / Drawing | `SWAA2025063082311`, `DALA2025012300561`, `SWIA202512010013`, `SWAA2025061276874` |
| `T/C`, `NR`, `N/R`, `RII`, `DMI`, `MEL` | Task Card / Non-Routine / Required Inspection Item / Deferred Maintenance Item / Minimum Equipment List | `ASAA2025032356742`, `YENA2025032000294`, `SWAA2025041403932`, `R61A2025100100428` |

---

## 2. Maintenance Actions, Inspections & Operational Dispositions

| Token(s) seen | Expansion (aviation domain) | Example `record_id` in `narrative_sample_100.csv` |
| --- | --- | --- |
| `IAW`, `I.A.W` | In Accordance With | `REXA2025012100064`, `SWAA2025072486799` |
| `C/W` | Complied With | `SWAA2025041403932`, `DALA2025061304493`, `QXEA2025031700061` |
| `R/R`, `R&R`, `R+R` | Removed and Replaced | `DALA2025020500902`, `CALA2025031902946`, `DALA2025051203648` |
| `OPS`, `CK`, `CHK`, `CHKS`, `CKD`, `NML` | Operational / Check / Checks / Checked / Normal | `DALA2025110308020`, `DALA2025090906658`, `DALA2025051203648` |
| `INOP` | Inoperative | `DALA2025020500902`, `DALA2025090906658`, `SWAA2025021294094` |
| `RTS` | Return to Service | `QXEA2025031700061` |
| `GVI`, `HFEC`, `BITE` | General Visual Inspection / High-Frequency Eddy Current / Built-In Test Equipment | `QXEA2025031700061`, `CALA2025101710218`, `CALA2025031902946` |
| `NDN`, `NFDN` | No Defects Noted / No Further Defects Noted | `QXEA2025031700061` |
| `DISC`, `C/A` | Discrepancy / Corrective Action | `DALA2025062404728`, `DALA2025051203648` |
| `REQ`, `SVC`, `ADJ`, `RPLCD` | Required / Service / Adjust / Replaced | `SWAA2025072493866`, `DALA2025062404728`, `DALA2025030401696`, `CALA2025032503186` |

---

## 3. Aircraft Geometry, Positions & Systems

| Token(s) seen | Expansion (aviation domain) | Example `record_id` in `narrative_sample_100.csv` |
| --- | --- | --- |
| `FWD`, `AFT`, `LH`, `L/H`, `LT`, `RH`, `R/H`, `RT` | Forward / Aft / Left Hand / Right Hand | `REXA2025012100064`, `SWAA2025041403932`, `CALA2025032603217`, `9WGA2025092554675` |
| `I/B`, `INBD`, `O/B`, `OTBD`, `L/E`, `T/E` | Inboard / Outboard / Leading Edge / Trailing Edge | `SWAA2025033103168`, `CALA2025021800376`, `R61A202509050038`, `DALA2025030401696` |
| `STA`, `FS`, `BS`, `WSTA`, `LBL`, `RBL`, `WL`, `STR`, `STGR`, `FR` | Station / Fuselage Station / Body Station / Wing Station / Left & Right Buttock Line / Water Line / Stringer / Frame | `CALA2025032603217`, `SWAA2025063082311`, `IXXA20250911001`, `SWIA2026022575330` |
| `ACFT`, `A/C`, `PAX`, `LAV`, `LAVS`, `CAPT` | Aircraft / Passenger / Lavatory / Captain | `DALA2025061604547`, `HNAA2025100300657`, `REXA2025012100064`, `SWAA2025081403172` |
| `PN`, `P/N`, `SN`, `S/N` | Part Number / Serial Number | `REXA2025012100064`, `SWAA2025040704432`, `GTIA2025072439010` |
| `HYD`, `SYS`, `PWR`, `EMER`, `XMTR`, `POS`, `ACT` | Hydraulic / System / Power / Emergency / Transmitter / Position / Actuator | `R61A202509050038`, `FDEA202501280146`, `DALA2025030401696` |
| `EICAS`, `CMC`, `PFD`, `EPSU`, `CIDS`, `PTU`, `FSEU`, `CB` | Crew Alerting / Central Maintenance Computer / Primary Flight Display / Emergency Power Supply Unit / Cabin Intercomm Data System / Power Transfer Unit / Flap Slat Electronics Unit / Circuit Breaker | `HNAA2025100300657`, `QXEA2025031700061`, `ENHA20251103001`, `CALA2025032503186`, `DALA2025051203648`, `CALA2025031902946`, `AALA202504178560` |

---

## 4. Recommended Curated Subset for Production Tokenizer (Optional Umar Approval)

Because expanding noisy structural coordinate abbreviations (`STA`, `BS`, `STR`) does not help identify failed components, the highest-leverage subset for retrieval tokenization (if tested on 2024 tune first) is **component & action abbreviations**:
- `{"XMTR": "TRANSMITTER", "INOP": "INOPERATIVE", "HYD": "HYDRAULIC", "PWR": "POWER", "EMER": "EMERGENCY", "POS": "POSITION", "ACT": "ACTUATOR", "SYS": "SYSTEM", "APU": "AUXILIARY POWER UNIT", "EPSU": "EMERGENCY POWER SUPPLY UNIT", "PTU": "POWER TRANSFER UNIT", "CB": "CIRCUIT BREAKER"}`
