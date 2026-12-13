# Franke 1.0 — mandatory integrated research release gate

Binding owner decision 2026-12-13. This is the VGM-377/Franke research package release, NOT VRS 1.0 or RC2. Replaces the earlier final-release condition of only 152 completed experiments. Does not change frozen experiment definitions or historical archives.

## Ordered mandatory programme

| Phase | Required top-level IDs | Count |
| --- | --- | ---: |
| 1a | E001–E100 (VGM-377; outstanding E076–E100 first) | 100 |
| 1b | YLR-01–28 | 28 |
| 1c | HISP-01–08 | 8 |
| 1d | GRP-01–12 | 12 |
| 1e | HISP×GRP-01–04 | 4 |
| 2 | SDR-01–12 ([roadmap](../sdr/ROADMAP.md), [register](../sdr/EXPERIMENT_REGISTER.csv)) | 12 |
| 3 | VIG-01–10 ([roadmap](../vig/ROADMAP.md), [register](../vig/EXPERIMENT_REGISTER.csv)) | 10 |
| | Total top-level entries | 174 |

Phase 1 retains the original 152 IDs and frozen protocol. Complete and individually adjudicate Phase 1 before SDR empirical execution; complete and adjudicate SDR before VIG empirical execution; planning and source intake can be prepared without claiming progress or accessing sealed evaluation outcomes. Within Phase 1 preserve the existing priority on outstanding E076–E100, then remaining original programme work and dependencies. Phase 2 and 3 have 22 required work packages with prospectively specified subexperiments, so 174 is a top-level count, not a final atomic experiment denominator. Every required child must be fully executed and scientifically adjudicated for its parent to count. No duplicate credit, skipping, substitution, or removal to improve progress. Existing EXP-* and A/W research remains separate; reuse its evidence transparently, do not claim independent repetition. No automatic expansion to unrelated EXP or software tasks.

## Release acceptance — conjunction, not a score

1. Original programme 152/152 completed and individually adjudicated per [status policy](../../docs/EXPERIMENT_STATUS_POLICY.md) and frozen protocols.
2. SDR 12/12 packages complete; every required subexperiment and control complete and individually adjudicated, report and VGM interface delivered.
3. VIG 10/10 packages complete; every required subexperiment and control complete and individually adjudicated, report and VGM interface delivered.
4. Final integrated comparison of Franke, Yale-derived observations, historical corpora, Schechter and VIG: reproduce numerical claims from pinned outputs, distinguish evidence, alternatives, specificity, semantics and limitations. Reconcile contradictions, document all negative outcomes and all source/evaluation dependencies, no unsupported claim of decipherment.
5. Final package audit: synchronized registers, protocols, roadmap, REPLICATION_REPORT.pdf, CRITICAL_REVIEW.pdf, EXTENDED_EXPERIMENTS.pdf, SDR and VIG reports, argumentation/response draft, machine-readable results, executable code and regression tests, data/source hashes and provenance, README and SHA256SUMS.txt. Verify schemas, referential integrity, actual deterministic numerical replay where applicable, rights and archive hashes. Independently document any limits on reproducibility without silently bypassing a required analysis.

All eight outcomes in the scientific status policy count equally when the complete prespecified analysis is qualified and adjudicated. An empirically REFUTED or NOT SUPPORTED hypothesis can satisfy this gate. INCOMPLETE, NOT_RUN, classification_pending or unresolved required prerequisites cannot. No invented outcomes, after-the-fact thresholds, status inflation or unsupported global completion percentage. If a required analysis is blocked, the final release is blocked. No exception for the final 1.0 release or final dispatch under the current owner instruction.

## Working releases and delivery

Continue versioned interim VGM/YLR/SDR/VIG research archives manually, with actual evidence and individual classification; propagate this gate to their next working release documentation without altering historical bytes. The final package and dispatch readiness must not be declared until all five acceptance conditions hold. Sending email is a separate explicit owner action, not authorized by roadmap integration. No automation, no VRS RC2 feature changes, no deployment. Roadmap integration executes no experiments.
