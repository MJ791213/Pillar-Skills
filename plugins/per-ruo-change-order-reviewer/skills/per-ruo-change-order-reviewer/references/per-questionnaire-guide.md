# PER Questionnaire Guide

The PER is Pillar's **RUO Change Order** record in the eQMS (Record Type: RUO Change
Order). It is the change-control record for documents of research-use-only products.
It is shorter than the DCR: eight questions, no Impact / Priority fields and no
regulatory-submission section. Keep the exact question wording in the output so each
answer can be pasted into its field.

In the form, "device" means the RUO product the documents belong to: the kit or panel,
its reagents, its software and its labeling.

## Answering rules

1. Every required field (*) is filled. No blank, no "Please select". Selections are **Yes** or **No**.
2. **Answer from what actually changed, not from what the revision history says changed.** When the older revision was supplied, the comparison is the evidence. A change that is in the document but not in its revision history still drives the answers, and is an error in Part B.
3. **Yes if any impacted document causes it.** The narrative names every contributing document: `<DOC-ID> §<section>: <what changed, old → new> — <consequence>`.
4. **No** → the narrative is `N/A`. Add one short reason after "N/A." only where a reviewer could challenge the No (typically Q1, Q4, Q5).
5. Never invent a document number, CON number, name, lot, study or report. Write `[TBD – CO owner to confirm]`.
6. The sections after Q8 (QA Review, Publication Rules, Actions, Risk and Processes, References, Revision History) are completed in the eQMS after the record is saved. Do not fill them. Report what QA will need in Part C.

## Title and Associations

| Field | How to fill |
|---|---|
| **Title*** | `<Action> of <DOC-IDs>: <what and why, short> — <Product>`. Actions: Initial Release, Revision, Obsolescence. More than about four documents: name the package ("Revision of the Example RUO Panel labeling package (UM-0200, LB-0711, LB-0712)"). |
| **Management System*** | The list value that covers RUO products. Use the value the owner's earlier PERs use if one was uploaded; otherwise name the closest value and mark it to confirm. |
| **Location (Internal)*** | Pre-populated (e.g., 9 Strathmore Rd). Keep. |
| **Department / Process** | The function that owns the documents: R&D – Assay Development, Software / Bioinformatics, Manufacturing, QC, Product Management, QA. |
| **Category** | The nature of the change, closest list value: new product release, product change, labeling change, process change, document change (editorial). |
| **Owner*** | Pre-populated CO owner. Keep. Do not copy a name from the blank template. |
| **Reviewers*** | Roles the change needs: product or performance change → R&D lead and QA; labeling or claims → QA/RA; manufacturing or QC documents → Manufacturing / QC; software → Software / Bioinformatics lead. Give roles unless names appear in the documents. |
| **Responsible** | The person or role implementing the change, often the document author named in the latest revision history entry. |
| **Restrict Access** | Unchecked unless the owner asks. |

## General Information

### Description
- Table: File | Revision | CON | Note ("Initial release", "Rev 3: DNA input 10 → 20 ng (§4.1), incubation 30 → 45 min (§5.2)").
- Narrative: the purpose of the change and its driver, the change in each document, and one sentence on whether existing verification data cover it.
- List every file that will be attached. A draft or redline that was uploaded for review but will not be attached is not listed: say which files you took as the ones to be released.

### Effective From Date* and Effective To Date*

| Field | Rule |
|---|---|
| **Effective From Date*** | The date the owner **checked out** the document(s) for this change. |
| **Effective To Date*** | The date the owner **expects the PER to be approved**. |

Neither date is in the documents. They come from the owner:

- If the owner gave them, use them and say "given by the owner".
- If not, ask once for both in a single question, and do not wait for the answer to do the rest. With no answer: Effective From = today's date, marked `assumed: confirm` (the usual case is that the owner checks the document out and prepares the PER on the same day); Effective To = `[TBD – CO owner to enter the expected approval date]`. Never guess an approval date.
- Write each date as `YYYY-MM-DD (DD Mon YYYY)` so day and month cannot be swapped in the date picker.

Check them, and report a failure in Part C:

1. Effective To is not before Effective From.
2. Effective To is today or later: an approval date in the past is a typing error.
3. The latest revision history entry of each document is not dated **after** Effective To: a document cannot be dated later than the PER that releases it. If the entry is dated before Effective From, that is fine only when the draft was prepared before check-out: ask.
4. When Q7 requires training before release, the time between the two dates has to allow for it. Say so; do not move the date.

## Design Control

**Q1. Does this CO affect device functions, performance, efficacy, usability, or safety?**
Yes if any of these changes or is established: a specification or performance characteristic (input amount, sensitivity, limit of detection, coverage, uniformity, on-target rate, call accuracy), a reagent, component or formulation, a concentration or volume, an incubation time or temperature, cycling conditions, a QC acceptance criterion, a cutoff or calling logic, software or pipeline behaviour, a workflow step the user performs, a storage or stability condition, a warning or precaution, hazard information. Name which of the five dimensions is affected and where. For an RUO product "efficacy" reads as fitness for the stated research purpose.
No for a change with no technical meaning: spelling, layout, a clarified sentence that tells the user to do the same thing, a corrected cross-reference, a template update.

**Q2. Does this CO affect the device targeted analytes?**
*(The narrative label under this question says "describe the affection on device intended use". Answer the question about targeted analytes in that field, and add one sentence on the intended-use statement.)*
Yes if the content the product targets is created or changed: genes, exons, hotspots, variants or variant classes, pathogens, markers, target regions or the BED file, primers or probes added or removed, the panel content list, the specimen or nucleic-acid type the analytes are measured in. Say what was added, removed or changed, with counts where the document gives them.
Then state whether the intended-use / research-use statement changed. If the change gives the product a diagnostic, prognostic, screening or patient-management purpose, the answer is Yes and it is an error for an RUO document: see `ruo-regulatory-notes.md`.

**Q3. Does this CO affect design outputs? (Device, Packaging, Labeling, DMR)**
Yes for a product specification, a formulation or BoM, a drawing, a manufacturing or QC procedure or form, a batch record, labeling (user manual, quick guide, box / tube / kit labels, package insert, SDS, website content controlled as labeling), packaging, a software release, the DMR index. List each design output and which of the four groups it belongs to. A quality-system SOP that is not product-specific is not a design output: No, unless it is listed in a product's DMR.

## Risk Management

**Q4. Does this CO affect risk management activities?**
Yes if a risk document is new, revised or retired, or if the change adds or changes a hazard, a hazardous situation, a risk control or a risk estimate: a new warning, a changed hazardous reagent or concentration, a changed QC check that controls a failure mode, a storage change that affects stability, a change in what the user is told to do with a failed run. Also Yes when the change was assessed against the existing risk file: cite the file and the conclusion.
No only when nothing in the change touches a hazard or a control; for a product change say why in one line ("N/A. The change is to the input amount; no hazardous material, warning or QC control is changed.").

## V & V

**Q5. Does this CO affect validated processes or verification and validation activities?**
For every product-affecting change, answer: *do the existing verification and validation data still show the changed product meets its specification, and if not, what work is needed?*

| Change | Consequence for Q5 |
|---|---|
| Editorial, formatting, clarification with no technical meaning | No: "N/A. No change to specifications, procedure parameters or acceptance criteria; existing verification remains valid." |
| A parameter tightened within the range already tested | Yes: verified by analysis of existing data. Cite the report. |
| A parameter relaxed, or a value outside the tested range (input, time, temperature, volume, cycles) | Yes: new or repeat verification is needed. Name the characteristic. |
| Targets added or removed (Q2 = Yes) | Yes: analytical verification of the changed content. |
| Reagent, component, formulation or supplier | Yes: equivalency or bridging data. |
| Software or pipeline | Yes: regression testing scaled to the change. |
| Manufacturing process parameter, equipment, or QC test method | Yes: process validation or test-method validation impact; state whether the new value is inside the validated range. |
| Storage, shelf life, shipping | Yes: stability or transport data. |
| Performance statement in the labeling | Yes: it must be supported by a report. Cite it. |
| Release of a verification protocol or report itself | Yes: describe the activity and its conclusion. |

Never write "V&V will be performed as needed". Either cite the data or say what is required. If the uploaded documents do not show the data, write what is needed and `[TBD – CO owner to cite the report]`.

## Process

**Q6. Does this change have an impact on the workflow, responsibilities or other requirements of the documents being changed?**
Yes if roles, hand-offs, forms, approvals, records or the sequence of work change or are created: a new QC step, a new form to fill in, a changed approver, a changed release criterion, a new record. Name the departments affected. A changed number inside an unchanged step is not a workflow change: that is Q1.

## Training

**Q7. Does this CO require new training or quizzes? Please list all impacted roles along with which document(s) they will require training for.**
The question itself asks for the list: give it even though the sub-field repeats the request.
- One line per role: `<role>: <DOC-ID(s)> — read-and-understand / hands-on / quiz — before release or not`.
- Cover every role that performs or depends on each document: R&D, Manufacturing, QC, Lab Operations, Field Application Scientists, Customer / Technical Support, Product Management, QA. Use the document's own Responsibilities or "Authority and Responsibility" section to find them.
- Training is before release when people must work to the new revision from the day it is effective (manufacturing and QC procedures, forms).
- No only for a change that alters nothing anyone does: "N/A. Editorial correction; no change to any instruction or responsibility."

## Pre-Printed Document Check

**Q8. Are there any physical copies (e.g. logs/pre-printed docs in the lab) that require to notify the end user?**
Yes if the document, or a form or log made from it, is used on paper at the point of use: a bench protocol, a batch record, a QC form, a posted instruction, a logbook, printed labels in stock. The clue is in the document: blank fields to fill in by hand, signature lines, "record on this form". When it cannot be told, answer Yes and mark it to confirm: a missed paper copy is the worse error.
**Second field:** Yes with how, to whom and when the notification was delivered; or No with how and when it will be; or `N/A` when Q8 is No. This field describes something that happened outside the documents: when Q8 is Yes and the owner has not said, write `[TBD – CO owner to confirm the notification: who was notified, how and when]`.

## Mandatory cross-checks (flag every failure in Part C)

1. A change found in the comparison but missing from the revision history still drives Q1–Q8.
2. Q2 = Yes → Q1 and Q5 address the changed targets; Q3 lists the labeling that carries the target list.
3. Q1 = Yes → Q5 states the verification status; Q4 is answered with a reason either way.
4. A risk document in the Description table → Q4 = Yes.
5. A labeling document in the Description table → Q3 = Yes, and the RUO statement was checked (Part B4).
6. A manufacturing or QC form or procedure in the Description table → Q3 (DMR), Q6, Q7 before release and Q8 are each answered deliberately.
7. Q7 covers every role named in the Responsibilities section of every document.
8. Q8 = Yes ↔ its second field is not N/A.
9. Every file in the Description table has a revision that matches its page header; drafts and redlines are not listed.
10. Ripple: documents the change should also reach but that are not in the PER (label artwork, BoM, SDS, quick guide, website, a linked SOP or form, a document shared with an IVD or IUO product). List them in Part C.
11. The dates pass the four date checks above.
12. No document in Part B has an open error: a PER is not submitted with a document whose header, revision history or content is wrong.
