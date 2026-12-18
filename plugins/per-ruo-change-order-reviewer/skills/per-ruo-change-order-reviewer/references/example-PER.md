# Calibration example — a completed PER

**This example is fictional.** UM-9999 and the "Example RUO Panel" are not Pillar
documents or products; they are the documents `scripts/selftest.py --keep <dir>` builds,
so the example can be reproduced. It shows the depth and tone to aim for.

**Situation:** two files were uploaded, both named
`UM-9999 - EXAMPLE RUO PANEL USER MANUAL.docx`. One header shows Rev. 2, the other
Rev. 3. The owner said the document was checked out on 14 December 2026 and that
approval is expected on 8 January 2027.

---

## Part A — Completed PER form

### Title*
Revision of UM-9999: Increase DNA input to 20 ng and hybridization time to 45 minutes — Example RUO Panel

### Associations
| Field | Entry |
|---|---|
| Management System* | [TBD – CO owner to confirm the list value used for RUO products] |
| Location (Internal)* | 9 Strathmore Rd |
| Department / Process | R&D – Assay Development |
| Category | Product change (labeling) |
| Owner* | Pre-populated CO owner |
| Reviewers* | R&D Lead, QA/RA, Field Application Scientist lead |
| Responsible | B. Editor (author of the Rev 3 entry) |
| Restrict Access | Unchecked |

### General Information

**Description**

| File | Revision | CON | Note |
|---|---|---|---|
| UM-9999 - EXAMPLE RUO PANEL USER MANUAL | 2 → 3 | [TBD – CO owner to confirm] | Rev 3: DNA input 10 → 20 ng (§4.1); hybridization 30 → 45 minutes (§5.2); new §9.0 References |

This PER revises the user manual of the Example RUO Panel. The recommended DNA input is raised from 10 ng to 20 ng per reaction (§4.1) and the hybridization incubation at 65 °C is extended from 30 to 45 minutes (§5.2). A References section is added (§9.0). The driver of the change is not stated in the documents [TBD – CO owner to state the reason, e.g. the study or feedback behind the new input and time]. Verification data for the new input and time were not supplied [TBD – CO owner to cite the report].

**Effective From Date\***
2026-12-14 (14 Dec 2026) — the date the owner checked the document out. *Given by the owner.*

**Effective To Date\***
2027-01-08 (08 Jan 2027) — the date the owner expects this PER to be approved. *Given by the owner.*

### Design Control

**Q1. Does this CO affect device functions, performance, efficacy, usability, or safety?\***
Yes
UM-9999 changes two parameters of the assay procedure:
- **Performance:** §4.1 raises the recommended DNA input from 10 ng to 20 ng per reaction. Input amount affects library yield and sensitivity.
- **Performance and usability:** §5.2 extends the hybridization incubation at 65 °C from 30 to 45 minutes. The user's workflow is 15 minutes longer.

No reagent, component or software is changed. No warning or hazard information is changed.

**Q2. Does this CO affect the device targeted analytes?\***
No
N/A. No target, gene list, primer or probe content is changed. The research-use statement in §1.0 was shortened in Rev 3 ("Not for use in diagnostic procedures." removed); that is reported as an error in Part B and must be restored, so the intended use of the product does not change.

**Q3. Does this CO affect design outputs? (Design Outputs are: The Consist of the Device, Packaging, Labeling, and the Device Master Record (DMR))\***
Yes
**Labeling:** UM-9999 User Manual, Rev 2 → 3 (procedure parameters in §4.1 and §5.2, new §9.0). The device, its packaging and the manufacturing and QC documents are not changed by this PER.

**Q4. Does this CO affect risk management activities?\***
No
N/A. The change is to an input amount and an incubation time. No hazardous material, warning or QC control is added, removed or changed. [TBD – CO owner to confirm no risk document lists the 30-minute hybridization as a control.]

**Q5. Does this CO affect validated processes or verification and validation activities?\***
Yes
UM-9999 §4.1 and §5.2: 20 ng input and a 45-minute hybridization are new values. Verification is required to show the panel meets its performance specification at 20 ng and 45 minutes, unless existing data already cover them [TBD – CO owner to cite the report that tested 20 ng input and 45-minute hybridization, or to plan the study]. No manufacturing process or test method is changed.

**Q6. Does this change have an impact on the workflow, responsibilities or other requirements of the documents being changed?\***
No
N/A. The steps, their order and who performs them are unchanged; two parameter values inside existing steps change (see Q1).

**Q7. Does this CO require new training or quizzes? Please list all impacted roles along with which document(s) they will require training for.\***
Yes
- Field Application Scientists: UM-9999 Rev 3 — read-and-understand, before release (they instruct customers on input and incubation time).
- Technical / Customer Support: UM-9999 Rev 3 — read-and-understand.
- R&D Assay Development (internal users of the panel): UM-9999 Rev 3 — read-and-understand.

**Q8. Are there any physical copies (e.g. logs/pre-printed docs in the lab) that require to notify the end user?\***
Yes
[TBD – CO owner to confirm the notification: who was notified, how and when.] Printed copies of a user manual are commonly kept at the bench; a copy showing 10 ng and 30 minutes must be replaced. If no printed copy exists, change Q8 to No and this field to N/A.

---

## Part B — Document review

**Verdict:** Correct before submitting: 2 errors in the revision history and 4 required updates in UM-9999 Rev 3.

### B1. Documents in this PER
| Document | Title | Revision (header) | Compared with | Action | File type |
|---|---|---|---|---|---|
| UM-9999 | EXAMPLE RUO PANEL USER MANUAL | 3 | Rev 2 supplied (the newer file was identified by the page header: Rev. 3 against Rev. 2) | Revision | .docx |

### B2. UM-9999 Rev 3 — file title, header and revision number
| Check | Result | Evidence |
|---|---|---|
| File title = header title | PASS | file name: "UM-9999 - EXAMPLE RUO PANEL USER MANUAL"; header: "UM-9999 - EXAMPLE RUO PANEL USER MANUAL" |
| File name document id = header document id | PASS | UM-9999 in both |
| Header revision = latest revision history entry | PASS | header: Rev. 3; revision history latest: Rev 3 |
| Revision history in sequence, complete, dated in order | PASS | 1, 2, 3; 2024-01-10, 2025-02-11, 2026-11-30 |
| Footer statement and template | PASS | "Distributed Electronically / Hardcopy is Uncontrolled"; Form-0001 Rev. 10 |

### B3. UM-9999 Rev 3 — revision history against the content
| Revision history says | In the content | Result |
|---|---|---|
| "Section 5.2: Changed incubation time from 30 minutes to 45 minutes" | §5.2: "Incubate the plate at 65 °C for 45 minutes." (Rev 2: "30 minutes") | Present and correct |
| "Section 6.1: Updated storage temperature to -20 °C" | §6.1: "Store all kit components at 2-8 °C upon receipt." Identical in Rev 2. | **Not found** |
| "Added Section 9.0 References" | §9.0 REFERENCES is new in Rev 3 | Present and correct |
| — | §4.1: "The recommended DNA input is 20 ng per reaction." (Rev 2: "10 ng") | **Changed, not listed** |
| — | §1.0: "Not for use in diagnostic procedures." removed after "For Research Use Only." | **Changed, not listed** |
| — | §7.0: "The panel can be used to diagnose patients." added | **Changed, not listed** |

**Written in red in the revision history table of the annotated copy:**
- Missing from this entry: Section 4.1: recommended DNA input changed from 10 ng to 20 ng per reaction.
- Missing from this entry: Section 1.0: "Not for use in diagnostic procedures." removed from the research-use statement.
- Missing from this entry: Section 7.0: sentence added, "The panel can be used to diagnose patients."
- Incorrect in this entry: the entry says Section 6.1 storage temperature was updated to -20 °C; Section 6.1 still reads "2-8 °C", unchanged from Rev 2.

### B4. UM-9999 Rev 3 — content review
| # | Type | Where | Finding | Required update |
|---|---|---|---|---|
| 1 | Conflict between sections | §2.0 and §7.0 | §2.0: "reagents sufficient for 24 reactions"; §7.0: "sufficient for 96 reactions". | State one kit size in both sections; the owner confirms which is correct. |
| 2 | Regulatory requirement | §1.0 | The research-use statement reads "For Research Use Only." without "Not for use in diagnostic procedures." (21 CFR 809.10(c)(2)(i)). | Restore the full statement. |
| 3 | Regulatory requirement | §7.0 | "The panel can be used to diagnose patients." is a diagnostic claim in an RUO document. | Remove the sentence. |
| 4 | Regulatory requirement | §9.0 | "21 CFR 820.30": the section no longer exists under the QMSR (effective 2 February 2026). "ISO 13485:2003": superseded by ISO 13485:2016. | Cite 21 CFR 820.10 with ISO 13485:2016 clause 7.3; confirm against the standards log (FM-4.2.4-02). |
| 5 | Other | §7.0 | "See Section 8.4 for details": Rev 3 has no Section 8. | Correct the cross-reference. |

### B5. Annotated copies
| Document | File | Red (revision history) | Red (document control) | Orange (recommendations) |
|---|---|---|---|---|
| UM-9999 Rev 3 | UM-9999 - EXAMPLE RUO PANEL USER MANUAL - Claude review.docx | 4 | 0 | 5 |

---

## Part C — QA/RA notes
- **Basis for the key answers:** Q1 and Q5 are Yes because two procedure parameters change (input, hybridization time), one of which the revision history does not list. Q2 is No: no target content changes.
- **RUO status:** not acceptable as drafted. The full RUO statement was cut short in §1.0 and a diagnostic claim was added in §7.0. Both must be corrected before the PER is submitted.
- **Dates:** both given by the owner. The Rev 3 entry is dated 2026-11-30, two weeks before the check-out date: confirm the draft was prepared before check-out, or correct the entry date.
- **Not in this PER but probably affected:** the quick guide and any QC or manufacturing document that states the 10 ng input or the 30-minute hybridization; the label or BoM if the kit size in §2.0 or §7.0 is corrected.
- **For QA Review / Change Management:** training of the Field Application Scientists before release; printed bench copies to be replaced.
- **Not checked:** Pillar's standards log was not supplied, so the editions in B4 row 4 are from the skill's own list. No verification report was supplied.
- **Assumptions to confirm:** Management System list value; CON number; the driver of the change; whether printed copies exist.
