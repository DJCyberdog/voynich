# VIG — Voynich Invariant Grammar

Owner roadmap decision: 2026-12-13. Programme version: 0.1-plan. Status: planned, no VIG experiment executed. This is a separate scientific research line, not a software release or a claim of decipherment.

## Scope and priority

Test whether a compact productive generative architecture transfers between manuscript domains, with no assumed language, meaning, cipher or historical author. Distinguish shared structural rules (strong invariance: fixed rules and parameters), shared architecture with bounded domain parameters (weak invariance), and domain-specific rules. Neither predictive success nor compression identifies the historical mechanism.

Keep the mandatory 152 original IDs intact: E001–E100 (100), YLR-01–28 (28), HISP-01–08 (8), GRP-01–12 (12), HISP×GRP-01–04 (4). Prioritize their completion and individual adjudication per [status policy](../../docs/EXPERIMENT_STATUS_POLICY.md) and [checkpoint](../methodology/VGM_YLR_COMPLETION_CHECKPOINT.md). VIG is additional, with a separate ledger; no substitution, duplicate completion credit, or expansion of the 152 denominator. Start new empirical VIG work only after that gate and all mandatory [SDR work](../sdr/ROADMAP.md) are completed and individually adjudicated. VIG must be completed and adjudicated before [VMI](../vmi/ROADMAP.md); VIG is itself mandatory for [Franke 1.0](../methodology/FRANKE_1_0_RELEASE_GATE.md); every required prospectively registered subexperiment must be completed and adjudicated. No VRS RC2 changes, automation, email dispatch or historical status rewriting.

## Existing evidence — reuse, not re-count

The independent EXP programme already investigated parts of this question. Before fitting anything, reconcile data, code, scope, splits and negative results. In particular:

- [EXP-0025](../experiments/2026-11-13_EXP-0025_masked_eva_bridge_result.md): internal-EVA structure; independent physical-leaf validation remains important.
- [EXP-0028](../experiments/2026-11-22_EXP-0028_report.md): copy/edit comparator.
- [EXP-0032](../experiments/2026-11-24_EXP-0032_report.md): fixed whole-word templates failed the OOV gate; preserve sensitivity failures (0032b/c).
- [EXP-0033](../experiments/2026-11-24_EXP-0033_report.md): productive subword composition passed its scoped OOV criteria.
- [EXP-0034](../experiments/2026-11-24_EXP-0034_report.md): Currier A/B transfer NOT_MET; cross vs own penalties +1.582186 / +0.704198 nats/word exceeded the frozen .50 ceiling. This is evidence against that particular transfer model, not against all shared grammars.
- [EXP-0035](../experiments/2026-11-24_EXP-0035_report.md): stronger competing predictors; no unique origin inference.
- [EXP-0036](../experiments/2026-11-24_EXP-0036_report.md) and [native STA1](../experiments/2026-11-24_EXP-0036a_native_report.md): cross-witness results on exposed manuscript roots; not independent physical glyph evidence.
- [EXP-0037](../experiments/2026-11-24_EXP-0037_report.md), [a–f](../experiments/2026-11-24_EXP-0037_cluster_report.md), [g–j](../experiments/2026-11-24_EXP-0037_gj_report.md), [k](../experiments/2026-11-24_EXP-0037k_report.md), [l–t](../experiments/2026-11-24_EXP-0037_lt_report.md): mixed structural and contextual results, strong graphotactic alternatives, no semantic identity; preserve NOT_MET.
- Respect the existing K-0001 owner deferral: use version-pinned editorial units and existing segmentations, no routine exhaustive glyph inventory or new image adjudication without specific authorization/evidence. VIG-01 is initially a representation sensitivity audit, not a reopening of K-0001.

## Initial work packages

Ten planned packages, not ten completed experiments. Each may receive prospectively registered subexperiment IDs and scoped hypotheses before execution.

| ID | Question and prospective discriminator |
| --- | --- |
| VIG-01 | Representation: do shared rules survive EVA segmentation alternatives and rights-cleared alternate witness mappings? Compare fixed atomic/compound unit variants; distinguish transcription from physical glyphs. |
| VIG-02 | Productive morphology: can train-only prefix/infix/suffix or subword patterns predict genuinely unseen word types beyond matched graphotactic baselines? |
| VIG-03 | Grammar induction: compare shared, bounded domain-adaptive and separate grammars using nested group validation, complexity and predictive loss; no post-hoc grammar selection on outer data. |
| VIG-04 | Finite-state generation: compare probabilistic automata and variable-order character models, with positive synthetic recovery and matched complexity; no claim that an accepted model is historical. |
| VIG-05 | Word transformations: distinguish productive edits from frequency, length, local copying and adjacency; test novel pairs and prespecified edit rules. |
| VIG-06 | Hand invariance: transfer to unseen hand/leaf groups with overlap/support and section controls; report non-identifiable strata. |
| VIG-07 | Currier A/B: new discriminating design beyond EXP-0034; compare strict transfer, bounded adaptation and separate models, retain original failure. |
| VIG-08 | Section invariance: leave-section-out transfer, group support and hand/Currier confounding; do not infer content from section labels. |
| VIG-09 | Line structure: compare word-internal models with line-level generation and jointly position/length/composition-preserving nulls. |
| VIG-10 | Confirmatory integrated model: seal physical-leaf and OOV cohorts; evaluate joint prediction, complexity, distributional diagnostics and transfer versus strongest alternatives; test Franke-specific incremental predictive value. |

## Design and falsification rules

Follow [falsification protocol](../../docs/RESEARCH_METHOD.md) and scientific status policy. Before each test freeze corpus hashes, rights, transcription mapping, group IDs, data exclusions, random seeds, model families, complexity budgets, nested splits, metrics, sample/support minima, practical effect/equivalence margins and rejection criteria. Do not invent numerical thresholds in this planning document; set them in a versioned preregistration before accessing new evaluation outcomes. Record all prior exposed roots; alternate transcriptions of the same leaves are not independent manuscript holdouts. If no genuinely unused groups or defensible independent evidence exist, label the test exploratory or incomplete and state the blocker.

Use physical-leaf/folio-root grouping (both sides together where appropriate), train-only vocabularies, segmentation and hyperparameter selection, OOV-only and all-token results, matched training budgets and group-aware uncertainty. Use strong positional character/variable-order models, copy/edit and nonsemantic generators, historical natural-language comparators, reversible cipher and hybrid controls where rights and source qualification permit. Match length, frequency, line and group structure where appropriate; avoid weak random-only controls. Compare common-unit predictive loss (e.g. bits per glyph or nats per word on identical cohorts), MDL/complexity, calibration, transfer penalties, and held-out joint diagnostics. Report multiplicity, effect sizes, uncertainty and failed gates.

Strict invariance is not established by a nonsignificant difference: require preregistered equivalence/noninferiority margins, predictive advantage against strong baselines, and supported transfer in all designated domains. If a qualified frozen model fails a predefined rejection gate, reject that model/scope, not every possible invariant grammar. Bounded adaptation is a different hypothesis, not a rescue of strict invariance. Insufficient support is not evidence of equivalence or refutation.

## Connection to Franke

Compare the four EDY/OL/ORY/OTHER classes against grammar-induced features on the same held-out groups: base grammar, grammar plus Franke classes, class-only model and appropriate matched nulls. Estimate incremental out-of-sample predictive gain and conditional dependence controlling word/line position, section, hand and Currier. Simulate from fitted VIG candidates and apply the frozen VGM diagnostics without altering them. If a shared grammar explains the statistics without medical labels, this limits their specificity; if Franke classes add reliable information, that supports structural utility, not necessarily medical semantics. Keep all semantic and provenance claims subject to independent evidence.

## Deliverables and gate

Versioned preregistrations, executable code and tests, immutable data/provenance manifests, experiment-level results and failure logs, model complexity accounting, scientific status register, reproducible report and VGM interface report. Preserve historical EXP evidence, distinct IDs and two-axis execution/outcome records. No completion or decipherment progress claimed by adding this roadmap. See [initial register](EXPERIMENT_REGISTER.csv).
