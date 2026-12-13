# Franke 1.0 — mandatory integrated research release gate (Roadmap 2.0)

Binding owner decision 2026-12-13, superseding the 174-entry final-release gate from PR #119. This is the VGM-377/Franke research package release, NOT VRS 1.0 or RC2. Original 174 IDs, frozen protocols and historical archives remain unchanged.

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
| 4 | VMI-01–08 ([roadmap](../vmi/ROADMAP.md), [register](../vmi/EXPERIMENT_REGISTER.csv)) | 8 |
| | Total scientific top-level entries | 182 |
| Shared infrastructure | VRI-01–10 ([roadmap](../vri/ROADMAP.md), [register](../vri/INFRASTRUCTURE_REGISTER.csv)) | 10 |

Follow [execution contract](ROADMAP_2_EXECUTION.md) and [dependency graph](DEPENDENCIES.json). Complete and individually adjudicate Phase 1 before SDR empirical execution; complete SDR before VIG; complete VIG before VMI. Within phases use ready dependencies, preserve priority on outstanding E076–E100 and original frozen protocols. Planning/source intake/infrastructure may run ahead without accessing sealed outcomes. Shared VRI capabilities must be qualified before applicable use, all ten accepted before release. 182 is top-level count, not atomic experiment denominator: every required prospectively registered child and control must complete and be adjudicated. No duplicate credit, skipping, substitution or removal. Existing EXP-* and A/W research remains separate. Scope frozen for 1.0; new hypotheses go to 1.1 unless explicitly owner-authorized and documented prospectively.

## Release acceptance — conjunction, not a score

1. Original programme 152/152 completed and individually adjudicated per [status policy](../../docs/EXPERIMENT_STATUS_POLICY.md) and frozen protocols.
2. SDR 12/12 packages and all required children and controls complete and adjudicated; standalone report and VGM interface delivered.
3. VIG 10/10 packages and all required children and controls complete and adjudicated; report and VGM interface delivered.
4. VMI 8/8 packages and all required children and controls complete and adjudicated; blind benchmark and integrated interface report delivered.
5. VRI 10/10 infrastructure deliverables operational and accepted with actual evidence and tests (not scientific outcomes).
6. Prospective final validation: frozen cohorts/model set/metrics, exposure audit, independent custody and actual sealed evaluation, or explicitly authorized alternative with limitations; no retrospective claim of independence. All required validation completed and scientifically adjudicated, not necessarily positive.
7. Integrated model comparison and final audit: common-cohort multidimensional comparison of Franke, Yale-derived observations, historical corpora, Schechter, VIG and VMI; actual numerical replay, specificity, semantics and limitations. Reconcile contradictions, document negative outcomes and dependencies, qualify all sources, verify schemas, hashes, rights, tests and report/register consistency. No unsupported decipherment claim.
8. Final package: synchronized registers, protocols, roadmap, REPLICATION_REPORT.pdf, CRITICAL_REVIEW.pdf, EXTENDED_EXPERIMENTS.pdf, SDR/VIG/VMI reports, VRI acceptance evidence, argumentation/response draft, machine-readable results, executable code and regression tests, data/source hashes and provenance, README and SHA256SUMS.txt. Verify archive integrity and reproducibility, document limits without bypassing required analysis.

All eight scientific outcomes count equally when the complete prespecified analysis is qualified and adjudicated. INCOMPLETE, NOT_RUN, classification_pending or unresolved required prerequisites cannot count. Failed VRI acceptance or incomplete required final validation blocks release. Negative scientific outcomes do not block release merely for being negative. No invented results, after-the-fact thresholds, status inflation or unsupported global completion percentage. No exception for final release or dispatch under current owner instruction.

## Working releases and delivery

Continue versioned interim VGM/YLR/SDR/VIG/VMI research archives manually, with actual evidence and individual classification; propagate this gate to their next working release documentation without altering historical bytes. Final package and dispatch readiness only after all eight acceptance conditions hold. Sending email is a separate explicit owner action, not authorized by roadmap integration. No automation, no VRS RC2 feature changes, no deployment. Roadmap integration executes no scientific experiments.
