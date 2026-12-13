# Scientific experiment status policy

Effective 2026-12-13 (owner terminology decision). Applies to future research reports, machine-readable registers and the mandatory VGM-377 / YLR / HISP / GRP programme and subsequent SDR / VIG / VMI programmes; VRI infrastructure acceptance is separate from scientific outcomes. Historical records and frozen experimental protocols remain immutable; status migration must be evidence-based, not a bulk label substitution.

## Two independent axes

`execution_status`: COMPLETED, INCOMPLETE, NOT_RUN.
`scientific_outcome`: one of the eight outcomes below, or null until the prescribed experiment is fully executed and scientifically evaluated. An unresolved legacy outcome is not INCONCLUSIVE. Use `classification_pending` for a previously reported completion whose evidence has not yet been individually adjudicated. Do not silently downgrade or promote historical records. Record blockers separately, with evidence, missing prerequisite and next action.

| Display status | Required scientific interpretation |
|---|---|
| REPRODUCED | A specified reference result agrees within the frozen tolerance and required controls pass. |
| NOT REPRODUCED | A qualified replication does not meet the frozen agreement criterion. |
| SUPPORTED | The preregistered support criteria for the specified hypothesis are satisfied. |
| PARTIALLY SUPPORTED | A completed test of a composite hypothesis satisfies some, but not all, predefined components; not a synonym for partial execution. |
| NOT SUPPORTED | A qualified test does not meet the predefined support criteria; this alone does not refute the hypothesis. |
| REFUTED | Evidence meets a predefined falsification criterion in the stated scope; failure to reject a null hypothesis is insufficient. |
| INCONCLUSIVE | All required analyses are complete, but the result is scientifically indeterminate under the prescribed decision rules. |
| CHARACTERIZED | A completed descriptive or measurement experiment with no binary hypothesis/reference decision; report the actual measured result. |
| INCOMPLETE | Some required computations or qualifications remain outstanding; report actual partial evidence and missing work. |
| NOT RUN | The specified computation has not been performed. |

All eight scientific outcomes are equally valid completions, regardless of direction. Do not use ANALYZED, EXECUTED, PASS, NOT_MET or BLOCKED alone as the final scientific outcome in newly migrated reports. Preserve original gate outcomes and numerical values as separate evidence fields. A gate failure is not automatically REFUTED, and a significant p-value is not automatically SUPPORTED. If a protocol has no decision threshold, do not invent one after inspecting results: retain the original descriptive interpretation or document an explicit scoped adjudication without retroactive threshold tuning.

## Evidence and completion gate

Every classified experiment must identify its original ID, hypothesis or descriptive question, frozen protocol, data sources and versions/hashes, actual executable analysis and result artifacts, acceptance/falsification criteria (or explicit descriptive scope), controls, coverage, exclusions, uncertainty, limitations, and decision rationale. Retain negative results and failed controls. Independent numerical replay is distinct from external scientific replication. Report effect size, units and direction in a separate result summary; the label is not a substitute for numbers.

Before counting completion, verify all requirements of that particular experiment and its evidence. Missing data, failed prerequisites and unresolved methodological qualifications remain INCOMPLETE or NOT RUN, not INCONCLUSIVE. Supplementary work cannot replace a mandatory experiment without explicit owner approval of a documented protocol extension. Preserve all 152 original IDs: E001–E100, YLR-01–28, HISP-01–08, GRP-01–12, HISP×GRP-01–04. Prioritize outstanding E076–E100, then remaining programme items. Goal: 152/152 completed and individually adjudicated. The 152-ID gate is necessary but no longer sufficient for Franke 1.0 or final dispatch: complete SDR-01–12 next, then VIG-01–10, then VMI-01–08, including all required prospectively registered subexperiments and individual adjudication. Roadmap 2.0 requires 182 scientific top-level entries, all 10 VRI operational deliverables, prospective final validation and integrated audit. Apply the [shared execution contract](../research/methodology/ROADMAP_2_EXECUTION.md) and Research Scope Freeze; no retroactive protocol changes or optional-scope expansion. See [Franke 1.0 release gate](../research/methodology/FRANKE_1_0_RELEASE_GATE.md). The owner decision of 2026-12-13 supersedes the earlier final-dispatch exception for this release. No final release or dispatch before the expanded gate; interim research archives may still be produced and no email is authorized.

For migration, keep legacy status and evidence intact; review each ID independently and record its rationale. The new schema is for adjudicated records, not an instruction to manufacture missing outcomes. Count legacy completed records separately until adjudication is verified. Reports, current register and roadmap must agree at each release. Do not change experiment definitions or thresholds to increase progress. No automation, email dispatch or RC2 changes as part of this research programme.

Machine-readable contract: [experiment-status.schema.json](experiment-status.schema.json). Programme baseline: [VGM/YLR checkpoint](../research/methodology/VGM_YLR_COMPLETION_CHECKPOINT.md).
