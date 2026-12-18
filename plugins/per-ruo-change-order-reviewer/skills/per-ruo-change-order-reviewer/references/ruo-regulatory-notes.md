# RUO regulatory notes

What a QA/RA reviewer keeps in mind for a research-use-only product document, and
what tends to be out of date in one. Reviewed 2026-12-18 from the skill author's
knowledge. **This is not a controlled list.** Each row carries a confidence; anything
marked "confirm" is checked against Pillar's standards log (FM-4.2.4-02) or the
publisher before it is reported as a required update.

## 1. What makes a product RUO, and what its documents must say

| Point | Basis | Confidence |
|---|---|---|
| An RUO product is in the laboratory research phase of development and is not represented as an effective in vitro diagnostic product. Its labeling bears, prominently: **"For Research Use Only. Not for use in diagnostic procedures."** | US: 21 CFR 809.10(c)(2)(i) | high |
| "Research Use Only" alone, or "RUO" alone, is not the full statement. Report a labeling document (manual, insert, label, quick guide) that carries the short form only. | 21 CFR 809.10(c)(2)(i) | high |
| The statement for an investigational product is a different one: "For Investigational Use Only. The performance characteristics of this product have not been established." A document that mixes the RUO and IUO statements is in conflict with itself. | 21 CFR 809.10(c)(2)(ii) | high |
| FDA looks at how the product is labeled, promoted and supported, not only at the statement. Clinical performance claims, instructions for clinical interpretation, diagnostic reporting language or support for clinical validation are inconsistent with RUO status. | FDA guidance "Distribution of In Vitro Diagnostic Products Labeled for Research Use Only or Investigational Use Only" (November 2013) | high |
| In the EU, a research-use-only product is outside the IVDR unless its manufacturer intends it for in vitro diagnostic examination. It carries no CE mark as an IVD and no "IVD" symbol. | Regulation (EU) 2017/746, Article 1(3)(a) | high |
| EU qualification guidance for IVDs, including the RUO boundary. | MDCG 2024-11 | medium: confirm the number and title |
| A hazardous RUO reagent still needs hazard labeling and a safety data sheet. | US: 29 CFR 1910.1200 (revised May 2024). EU: Regulation (EC) No 1272/2008 (CLP) and Regulation (EC) No 1907/2006 (REACH) | medium |

### Claims language to look for

`scans.claims_language` lists the hits. Read each in context:

| Wording | Why it matters |
|---|---|
| diagnose, diagnosis, diagnostic (outside the RUO statement itself), prognosis | States a diagnostic purpose. |
| clinical sensitivity / specificity, clinical performance, clinical utility, clinical validity | Clinical performance claims. Analytical performance of a research product is acceptable when it is called analytical. |
| patient management, patient result, patient report, treatment decision, therapy selection, companion diagnostic, screening of patients | Clinical decision use. |
| "for in vitro diagnostic use", CE-IVD, the IVD symbol | Belongs to an IVD product. |
| "investigational use only" | Belongs to an IUO product. |

A hit is a finding when the document presents the RUO product as fit for that purpose.
It is not a finding when the sentence is the disclaimer itself, a literature citation, or
a description of the research field ("mutations associated with …"). When in doubt,
report it as an orange recommendation and say why, not as an error.

When the same document, component or procedure is shared with an IVD or IUO product,
say so in Part C: the change may also need the change order route used for that product.
Do not decide the route; Change Management does.

## 2. What is often out of date

`assets/regulatory-watchlist.json` holds these as patterns; `scans.regulatory_watchlist`
lists the hits.

| Found in the document | Current position | Confidence |
|---|---|---|
| 21 CFR 820.30, 820.40, 820.70, 820.75, 820.80, 820.180 and other former section numbers | The Quality Management System Regulation (QMSR) took effect on 2 February 2026. 21 CFR Part 820 incorporates ISO 13485:2016 by reference and keeps 820.1, 820.3, 820.7, 820.10, 820.15, 820.35 and 820.45. Cite 820.10 with the ISO 13485 clause. | high |
| "Quality System Regulation", "QSR", "QS regulation" | "Quality Management System Regulation (QMSR)", unless the sentence is historical. | high |
| DMR, DHF, DHR | Terms of the former regulation. ISO 13485:2016 clause 4.2.3 uses "medical device file". A company may keep the terms: confirm against Pillar's quality manual. The PER form itself says DMR in Q3, so this is a recommendation at most. | medium |
| Directive 98/79/EC, "IVDD" | Repealed by Regulation (EU) 2017/746 (IVDR), applicable since 26 May 2022; transition periods for legacy devices extended by Regulation (EU) 2024/1860. | high |
| Directive 93/42/EEC, "MDD" | Repealed by Regulation (EU) 2017/745 (MDR). | high |
| ISO 13485:2003 or :2012 | ISO 13485:2016 (EU: EN ISO 13485:2016+A11:2021). | high |
| ISO 14971:2007 or :2012 | ISO 14971:2019 (EU: EN ISO 14971:2019+A11:2021). | high |
| ISO 15223-1:2012 or :2016 | ISO 15223-1:2021; an Amendment 1 was issued in 2025: confirm. | medium |
| ISO 18113-1 to -5:2009 | The 2022 editions. | high |
| ISO 9001:2008 | ISO 9001:2015; a further revision was in preparation for 2026: confirm. | medium |
| ISO/IEC 17025:2005 | ISO/IEC 17025:2017. | high |
| ISO 15189:2012 | ISO 15189:2022. | high |
| ISO 17511:2003 | ISO 17511:2020. | high |
| IEC 62304:2006 with no amendment | IEC 62304:2006+AMD1:2015. | high |
| IEC 62366:2007, or IEC 62366-1:2015 with no amendment | IEC 62366-1:2015+AMD1:2020. | high |
| CLSI EP05-A2, EP17-A, EP07-A2, EP06-A, EP09-A2/A3, EP12-A2, EP25-A | EP05-A3 (2014), EP17-A2 (2012), EP07 3rd ed. (2018), EP06 2nd ed. (2020), EP09c 3rd ed. (2018), EP12 3rd ed. (2023), EP25 2nd ed. (2023): confirm each. | medium |
| "HazCom 2012", GHS Revision 3 | OSHA revised 29 CFR 1910.1200 in May 2024 (aligned with GHS Revision 7), with phased compliance dates. | medium |

Not on the list does not mean current. Check every citation in `scans.citations`.

## 3. How to report

- A superseded edition or retired regulation cited as a **current requirement** is a required update: orange, type `regulation`, with the current edition and its basis.
- The same citation in a **record of past work** stays as it is.
- When you could not confirm the current edition, write "confirm against the standards log (FM-4.2.4-02)" in the Required update, and list the citation under "Not checked" in Part C.
- A missing or short RUO statement in a labeling document, or a diagnostic claim, is a required update of type `regulation`, with 21 CFR 809.10(c)(2)(i) as the basis.
- Markets: the United States and the European Union for every document. Check another region only when the document names it.
- For a full check of every citation against Pillar's standards log, the `sop-qa-review` skill carries the log reader; use it when the document is an SOP or work instruction.
