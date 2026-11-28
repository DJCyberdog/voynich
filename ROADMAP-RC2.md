# Voynich Research Studio — RC2 Roadmap

Reconstructed 2026-11-28 from historical development records. Provisional baseline; no new technical or scientific acceptance is asserted. Reconcile all historical status claims against immutable commits and test reports.

| ID | Scope | Historical status | Exit gate |
|---|---|---|---|
| RC2-00 | Updater | TECH_PASS | Verify update integrity, rollback and failure handling |
| RC2-01 | Manuscript isolation | PARTIAL | Complete source coverage, unchanged retained pixels, independently qualified text/illustration separation |
| RC2-02 | Hybrid Research Engine | IN_PROGRESS | Complete a–h, qualify on authentic held-out material |
| RC2-03 | Manuscript context | IN_PROGRESS | Preserve folio, region, reading order and provenance identities |
| RC2-04 | Adaptive Research Desktop | IN_PROGRESS | Responsive review GUI, usable layout and state persistence |
| RC2-05 | CPU/CUDA optimization | IN_PROGRESS (unverified) | CPU/CUDA gates below |
| RC2-06 | Windows lifecycle I | HOSTED_PASS (historical) | Recover original scope and native evidence |
| RC2-07 | Windows lifecycle II | HOSTED_PASS (historical) | Recover original scope and native evidence |
| RC2-08 | Windows lifecycle III | HOSTED_PASS (historical) | Recover original scope and native evidence |
| RC2-09 | Windows lifecycle IV | IN_PROGRESS | Verify install/update/uninstall/recovery collectively with 06–08 |
| RC2-10 | Release qualification | PLANNED | Mandatory gates passed, immutable manifest, clean install and migration |
| RC2-11 | GitHub integration | PLANNED | Explicit authorization, least privilege, dry-run, recovery and privacy |
| RC2-12 | Desktop performance | IN_PROGRESS | Measure responsiveness and resource use under realistic workload |
| RC2-13 | Security and migration | IN_PROGRESS | Triage vulnerabilities, dependency integrity, migration/rollback and secrets |

RC2-06–09 titles are placeholders pending recovery of original definitions.

## RC2-02 — Hybrid Research Engine

- [ ] RC2-02a Native image extraction, channel/background qualification (PARTIAL).
- [ ] RC2-02b Production binarization qualification (PARTIAL).
- [ ] RC2-02c Uncertainty/agreement masks (PARTIAL).
- [ ] RC2-02d Material, artifact and writing-zone detection (PARTIAL).
- [ ] RC2-02e Full vector qualification (PARTIAL).
- [ ] RC2-02f Topology/skeletonization (PARTIAL).
- [ ] RC2-02g Hybrid engine integration and qualification (IN_PROGRESS; original title to recover).
- [ ] RC2-02h Final hybrid engine qualification (historically BLOCKED; original title and blocker to recover).

## RC2-05 — immediate next work package

Target: Intel Core i5-11400F, RTX 5060 Ti 16 GB, Windows portable runtime.

- [ ] Recover baseline/candidate commits and reproducible benchmark configuration.
- [ ] Reproduce CPU speedup and verify parity on five complete manuscript pages, including unknowns, ordering, confidence tolerances and provenance.
- [ ] Enable CPU optimization only after parity, with safe fallback.
- [ ] Validate CUDA availability, device selection, memory bounds, fallback and native result parity.
- [ ] Record timings, hardware/software versions, input/output identities, test evidence and rollback.
- [ ] Close only when mandatory gates pass; otherwise report PARTIAL or BLOCKED.

Earlier reports mention 4/4 CI runs, 1.47–1.57x CPU speedup and parity on 36 glyphs. These claims have not been independently verified here.

## Historical evidence to reconcile

RC2-01: reported 214/214 PDF pages, 213/213 image pages, 8/8 Windows/Linux checks, 10/10 region checks, 556,821,012 unchanged interior pixels, 185/185 source manifest entries. Text/illustration separation remained blocked. RC2-06–08: hosted process checks reported 5/5 and 229/229 source files; native acceptance remains open.

## Governance and execution

Continue RC2-05, reconcile RC2-02/03/04/12 where independent, complete Windows lifecycle and security/migration, then GitHub integration and final RC2-10 qualification. This ordering and exit gates are reconstructed engineering decisions, not recovered original definitions.

PASS requires scoped reproducible evidence; HOSTED_PASS is not native acceptance; PARTIAL means incomplete acceptance; BLOCKED requires a specific missing prerequisite. Technical tests do not establish scientific validity. Preserve source identities, contracts, logging and publication gates. EVA remains a working convention; EXP-0038 scope unchanged. Multispectral analysis, codicology and reconstruction extensions remain post-1.0. Keep portable runtime dependencies within installation folder. Never upload private research artifacts or credentials.

## Reconciliation

Accessible branch inventory did not expose an RC2 branch. This document is separate from existing roadmaps and does not introduce a parallel development architecture. Recover original roadmap, branch and evidence when available, reconcile discrepancies explicitly and preserve history.
