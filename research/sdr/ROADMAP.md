# SDR — Schechter Decipherment Replication

Owner decision 2026-12-13. Version 0.1-plan; no experiment executed. Audit and independently test Scott Schechter's claimed Voynich decipherment, not presume either validity or falsity. Source intake: https://www.voynich-decoded.com/ and https://github.com/scott-schechter/voynich-decoded (pin the actual public version, commit, file hashes, licensing and claim text before treating any result as reference). Do not run unapproved third-party code; use inspected independently implemented procedures or obtain explicit authorization.

## Mandatory order and scope

Complete and individually adjudicate the original 152 VGM/YLR/HISP/GRP IDs first, then all SDR packages and their required preregistered subexperiments, then [VIG](../vig/ROADMAP.md). SDR is an independent ledger, no credit toward the 152. VMI follows VIG; all four scientific phases, ten VRI operational deliverables and integrated audit are required by the [Franke 1.0 release gate](../methodology/FRANKE_1_0_RELEASE_GATE.md). No RC2 changes, automation or dispatch. Audit author claims in their exact scope; separate glossary coverage, cryptographic accuracy, linguistic plausibility and independent semantic evidence. A reported numerical value is not a verified observation until reproduced or otherwise qualified.

## Twelve required work packages

| ID | Question and prospective discriminator |
| --- | --- |
| SDR-01 | Coverage replication: independently recompute author-reported token coverage, denominators, section totals, normalization, exact vs fallback hits and unknowns from pinned sources. |
| SDR-02 | Glossary audit: enumerate every mapping, provenance, polysemy, duplicates, fallback and collisions; distinguish author hypotheses from independently verified lexemes. |
| SDR-03 | Substitution and null-sign consistency: audit position-conditioned rules, gallows removal, ambiguity and counterexamples; compare alternative insertion models without assuming statistical dependence implies meaning. |
| SDR-04 | Rule-only decoding: evaluate an independently specified decoder without full-corpus lookup; measure novel-type accuracy only with independent reference truth, otherwise measure coverage/consistency and report semantic accuracy as unidentifiable. |
| SDR-05 | Leakage-safe holdout: physical-leaf groups and disjoint word-type cohorts, training-only lexicon and rule induction; audit previously exposed loci, avoid treating author-selected passages as blind. |
| SDR-06 | Semantic placebo: frequency/category/ambiguity-preserving gloss permutations plus unconstrained controls; compare author metrics and blinded semantic ratings; invariant coverage is a mathematical negative control, not a semantic measure. |
| SDR-07 | Structural nulls: reverse and random controls plus length/frequency/line/position-matched Markov, copy/edit and nonsemantic generators; compare on identical cohorts and include actual effect sizes. |
| SDR-08 | Syntax: compare original order with predeclared reorder rules and matched permutations; independent language-qualified blinded ratings and corpus metrics, accounting for multilingual alternatives. |
| SDR-09 | Historical comparators: acquire independently authenticated Latin, Occitan and Hebrew medical/pharmaceutical and genre-matched nonmedical texts; pin rights, editions, dates, support and grouped split; no author glosses as reference truth. |
| SDR-10 | Reverse encoding: independently test frozen forward/inverse rules, collisions, exact and ambiguous recovery on unseen historical words/passages; apply frozen VGM diagnostics to qualified synthetic outputs and matched controls. |
| SDR-11 | Botanical/semantic anchors: freeze specific predictions and competing referents before independent blind image and historical review; no circular use of illustration-derived training labels as truth; respect K-0001 deferral. |
| SDR-12 | Kabbalistic/numerical claims: audit exact claim and test family, reconstruct author calculations, use matched permutations and multiplicity correction; test independent predictions rather than flexible post-hoc correspondences. |

## Scientific controls and completion

Follow [research method](../../docs/RESEARCH_METHOD.md) and [scientific status policy](../../docs/EXPERIMENT_STATUS_POLICY.md). Before each empirical test pin protocol, data and hashes, eligible scope, split/group independence, controls, metrics, support minima, effect/equivalence margins, multiplicity and decision rules. Preserve all failed tests, negative results, ambiguities and exclusions; record provenance and known exposure. If a necessary independent reference, image assessment, language-qualified reviewer or source is unavailable, the prescribed experiment remains INCOMPLETE/NOT_RUN with blocker; do not manufacture semantic ground truth or reinterpret an incomplete analysis as INCONCLUSIVE. Where claim is mathematically non-identifiable from a statistic, document proof and scoped implications, not wholesale rejection of the decipherment. No thresholds selected after inspecting evaluation data.

Each package can contain prospectively registered required subexperiments. Complete all defined analyses, archive executable independent implementation/tests, numerical outputs, provenance manifests, preregistrations, uncertainty, limitations, and two-axis adjudicated records. Produce a standalone SDR replication report, critical review and VGM/VIG interface report; use Schechter results as competing-model evidence, not proof of Franke or VIG. Record whether the model can actually be instantiated as a generator; if blocked, document the prerequisite without replacing the required test or claiming completion. No prior informal source review counts as an executed SDR experiment. See [register](EXPERIMENT_REGISTER.csv).
