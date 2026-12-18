# Document-type checklists (per-file assessment for Q1–Q8)

Identify the type from the document id prefix, the title and the content (prefixes seen
at Pillar: DES = specification, UM = user manual, LB = label specification, RSK = risk,
TRC = traceability, RVW = review record, FORM / Form = form, TP = test protocol,
SRS / URD / PRD = requirements, WI / QM / FM = quality-system documents). When the type
is unclear, use **Generic** and the closest type.

For each type: **Drives** = the PER questions the file usually turns to Yes when it
changes. **Look at** = what to read in the comparison. **Ripple** = documents that
usually change with it; name any that are not in the PER in Part C.

Every file also gets the document review in `document-review.md`.

## 1. User manual / instructions / quick guide / package insert (UM)
- **Drives:** Q3 (labeling), Q1 (usability; performance when a parameter or claim changes), Q2 (target list), Q5, Q7, Q8 (printed bench copies).
- **Look at:** input amount and type, volumes, times, temperatures, cycling programs, sequencing or instrument settings, QC checkpoints and their limits, kit contents and storage, warnings, the target or gene list, performance statements, software versions named, the RUO statement on the cover and in the intended-use paragraph.
- **Ripple:** label specifications, quick guide, BoM, SDS, product specification, website and marketing content, the manufacturing or QC documents that hold the same parameter.

## 2. Label specification / label artwork (LB)
- **Drives:** Q3 (labeling), Q1 (safety when hazard or storage information changes), Q7, Q8 (printed label stock).
- **Look at:** product name and catalogue number, contents and quantity, storage, lot and expiry format, symbols (ISO 15223-1), hazard pictograms, the full RUO statement, the manufacturer's name and address, the LB number and revision printed on the artwork.
- **Ripple:** BoM, user manual, SDS, packaging. The `label-spec-review` skill checks the artwork against Section 2 in detail.

## 3. Product / assay / panel specification (DES, SPEC)
- **Drives:** Q1, Q2 (targets), Q3 (device), Q5, Q4.
- **Look at:** every numeric specification and acceptance criterion, target regions and counts, primer or probe content, reagents and concentrations, specimen types, software or pipeline version, the research-use statement.
- **Ripple:** user manual, QC forms and release criteria, BoM, risk file, verification reports, traceability.

## 4. Manufacturing / QC procedure, batch record, form (FORM, MP, QC)
- **Drives:** Q3 (DMR), Q5 (validated process, test method), Q6, Q7 (usually before release), Q8 (pre-printed forms and batch records), Q1 when an acceptance criterion changes.
- **Look at:** process parameters, materials and part numbers, equipment, in-process and release acceptance criteria, sampling, the fields and signatures the record collects, who does what.
- **Ripple:** product specification, BoM, process or test-method validation, training records, the paired form or procedure.

## 5. BoM / component / formulation / supplier specification
- **Drives:** Q3 (device, DMR), Q1, Q5 (equivalency), Q4.
- **Look at:** part numbers and revisions, quantities, formulation, supplier, whether the replacement is equivalent in form, fit and function, hazardous components.
- **Ripple:** labels (contents), SDS, manufacturing documents, incoming inspection, approved supplier list.

## 6. Verification / validation protocol or report, stability, test method validation (TP)
- **Drives:** Q5 (always), Q1 when it establishes or changes a performance figure.
- **Look at:** the configuration tested against the released one, acceptance criteria changed after the data, deviations, whether the conclusion is supported, whether the labeling states the same figures.
- **Ripple:** user manual performance section, product specification, traceability.

## 7. Risk document (RSK)
- **Drives:** Q4 (always when new, revised or retired), Q1 (safety).
- **Look at:** new or changed hazards and controls, where each control is implemented (a manual warning, a QC check), whether the estimates use the scales of the plan.
- **Ripple:** the documents that implement the controls, traceability.

## 8. Software / bioinformatics documentation (SRS, release notes, pipeline specification)
- **Drives:** Q1, Q2 (when the calling scope changes), Q3 (device), Q5 (regression testing).
- **Look at:** version numbers, changed modules, thresholds and filters, input and output formats, the anomaly list, the version named in the user manual.
- **Ripple:** user manual, product specification, verification report.

## 9. Packaging / shipping / storage
- **Drives:** Q3 (packaging), Q5 (stability, transport), Q1 when storage or shelf life changes.
- **Look at:** configuration, quantity per pack, materials, shipping and storage conditions, shelf life.
- **Ripple:** labels, BoM, user manual storage section, stability report.

## 10. Quality-system SOP / WI / template used for RUO products
- **Drives:** Q6, Q7, Q8.
- **Look at:** roles and responsibilities, forms and records referenced and their revisions, whether the step order changed, the standards and regulations cited.
- **Ripple:** linked SOPs, WIs and forms, the training matrix. The `sop-qa-review` skill runs the full pre-publication review of an SOP, including the standards log.

## 11. Generic / unknown
- Decide what the document is: a design output, a record, or a quality-system document. Answer Q1–Q8 from its content, and say in Part C that the type was not recognised.
