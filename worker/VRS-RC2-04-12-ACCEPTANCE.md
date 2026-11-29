# RC2-04/12 — acceptance disposition, 2026-11-28

**Owner decision 2026-11-29 (current, supersedes 2026-11-28 scientific patch gate):** Independent scientific RC2-02h acceptance is DEFERRED_TO_1.0, not PASS; existing NOT_MET findings, evidence and scientific criteria remain unchanged. Private RC2 patch and technically qualified pre-releases require technical provenance, reproducibility, non-destructive processing, abstention and no unvalidated automatic acceptance/rejection, plus applicable security, integrity, regression and migration gates. External pre-releases additionally require separate privacy, rights and owner authorization. No stable 1.0 before independent scientific acceptance. No intermediate patch.

**Disposition: BLOCKED for unconditional technical acceptance on native owner hardware; licensing responsibility transferred to owner.**
No generic PARTIAL/IN_PROGRESS status for this work package. This is not a PASS claim.
Engineering scope frozen. The newly committed closure changes need exact CI; a regression is a bug, not an excuse to extend scope. Technical and scientific requirements remain binding; the owner has transferred license clearance outside the internal engineering workflow.

## Exact verified baseline
Commit ad9f05af9840debfbda52aaa0c32c9254a6336b0: six workflows SUCCESS:
- PR 46182351640; CPU 46182349039; Qt 46182349046; hybrid 46182349037; Windows portable 46182349051; security 46182349097.
- Qt layouts: 70 geometry records, primary controls contained at actual geometry; 64 requested sizes matched. Six requested Windows sizes differed from actual; simulated factors 1/1.25/1.5/2 do not prove native mixed-monitor DPI or physical screen fit.
- Windows hosted synthetic p95: theme repaint 43.05 ms; navigation pair 8.88 ms; zoom pair 0.94 ms; managed parked worker separately measured.
- Actual pinned manuscript: 19/19 tests; 60 vector layers and 4 page zone views; 17,516 abstentions, zero accepted. Concurrent actual CPU classification: 60 canvas zoom-pair samples, 0.81 ms p95, measured process CPU delta 0.64 s. Not owner CUDA or full workspace latency.
- Portable CPU/review locked Qt startup, offline repair, rollback/replay and root deletion verified in disposable hosted native candidates; candidate not approved for distribution.
- Qt/review/compute and installed CPU Python advisory scans reported no known vulnerabilities; native library audit is separate.

## Last engineering closure increment
Qt opt-in Windows tray: local VRS icon, open/review, start/stop/single eligible pause/resume, stale snapshot refusal, coalesced aggregate review notifications and session mute; same pure tray policy as Tk, no startup registration. Hidden desktop continues status polling. Existing fallback unchanged. Added residual locale corrections and persistent catalog-error display. Added bounded in-memory crop cache (8 entries/16 MiB, cleared per queue reload), exact actual source cached navigation measurement, actual theme/language/simple settings save timings and native API tray smoke when shell available. These changes are submitted for exact CI, not declared passed before evidence.

## Blocking acceptance items
| Gate | Disposition | Required evidence |
| --- | --- | --- |
| Hosted baseline UI, scene and portable | PASS | Exact evidence above; no native owner approval inferred |
| New closure increment | VERIFY_NEW_COMMIT | Exact hosted Qt/CPU/portable and real-source test reports; fix failures as defects |
| Native Qt Windows geometry, keyboard, mixed monitor | BLOCKED_OWNER_HARDWARE | On owner target at 100/125/150/200% OS scaling, capture effective work area, actual viewport, primary button bounds, keyboard-only identification, dialogs and mixed-monitor transition. Do not substitute Qt environment scaling for physical monitor evidence. |
| Performance full acceptance | BLOCKED_OWNER_HARDWARE | Run exact locked UI with representative active CPU/CUDA worker; record p50/p95/max and stalls, cache state, hardware and actual worker phase. Original 100/200/300/150/100/200 ms budgets remain unchanged. Include cold start/RSS and next cached glyph. |
| Native lifecycle/tray and dialog behavior | BLOCKED_OWNER_HARDWARE | RC2-06/07/08/09 retain native acceptance: no visible console, redirected dialogs, actual hide/show, notification display/no focus theft and quiet-hours behavior; start/stop/restart/recovery. |
| Qt licensing and redistribution clearance | OWNER_EXTERNAL | See exact wheel review below. License clearance is handled externally by the owner, not an internal engineering blocker. No binary redistribution approval inferred. |
| Standard Qt activation | TECHNICAL_GATE | Verify exact regression and technical parity, keep explicit Tk fallback; no longer blocked by internal license review. |

## Exact Qt wheel license evidence
Source: GitHub Actions run 46182349051, CPU artifact 15278620955, report vrs-native-cpu.json, component_license_inventory, plan SHA256 6f5dd5a824d743bc784084f4487a49ada3ffec102c8d9bf00737cb07aef8881c. No raw research data in this evidence. The wheel hashes match the published PyPI Windows x64 release files.

| Wheel | SHA256 | Inventoried native components | Declared license files |
| --- | --- | --- | --- |
| pyside6_essentials-6.11.3-cp310-abi3-win_amd64.whl | ea61687d2c27f8cc7a851c259481be1001dbffa3bebacea4491d9905e7a5d0cf | 239 | LicenseRef-Qt-Commercial.txt |
| shiboken6-6.11.3-cp310-abi3-win_amd64.whl | 1d38919492d08417b7579ad077bc81110d05183d21eb21d66316bc556140a8a3 | 13 | LicenseRef-Qt-Commercial.txt |

Both reports show empty declared_license_expression and hashed legacy License metadata, one inventoried license file each. This does **not** establish that these public wheels are commercial-only; official package descriptions offer open-source alternatives. It does establish that this inventory is insufficient to approve redistribution. Exact corresponding source, applicable module/third-party notice texts, replacement/relinking rights and obligations are external owner matters. Native component security remains an internal technical gate. Similar notice questions have been raised upstream (PYSIDE-3485, different release); not an authoritative answer for these two hashes. Do not invent a commercial entitlement or change license by editing metadata.

Primary references (checked 2026-11-28):
- https://pypi.org/project/PySide6-Essentials/6.11.3/
- https://pypi.org/project/shiboken6/6.11.3/
- https://doc.qt.io/qtforpython-6/
- https://doc.qt.io/qtforpython-6/licenses.html
- https://www.qt.io/development/open-source-lgpl-obligations
- https://www.mail-archive.com/pyside%40qt-project.org/msg03212.html

Keep Qt dynamically imported, separate wheels, no Qt binaries embedded in source-only patch. No bundled binary redistribution approval. Existing explicit approved portable lock and rollback remain intact. Do not produce or distribute any RC2 patch before applicable technical pre-delivery gates pass; independent scientific acceptance is required for 1.0. The disposition records blockers, not a new architecture, scope change, waiver, legal opinion, or claim of complete RC2 acceptance.

## Binding owner decision

**Owner decision — 2026-11-28:** The repository owner explicitly assumes external handling of Qt/PySide6/Shiboken licensing. Remove license review as a prerequisite for internal engineering, technical qualification and selection of the Qt standard UI. This is a transfer of responsibility, not a finding of license compliance, a commercial entitlement, or permission to redistribute third-party binaries. Preserve the exact wheel hashes, notices, license inventory and SBOM; no deletion or alteration of license materials. Native component security, functional parity, regression and target-hardware acceptance remain unchanged. Any actual public binary redistribution remains subject to the owner's external resolution. The scientific patch prerequisite in the 2026-11-28 decision is superseded on 2026-11-29: technical RC2-02h gates remain mandatory for RC2-10; independent scientific PASS is required for 1.0.

## Technical closure checkpoint after owner decision

Exact bfda289 code passed all five runs: PR 46186087204, CPU 46186086422, Qt 46186086424, real-source 46186086451, portable Windows 46186086499. Windows Qt tray API smoke observed HOSTED_NATIVE_API; visual desktop/no focus theft and quiet hours remain native owner tests. Real-source 19/19, 60 vector layers and 4 page zone views, 60 active-classification zoom pairs p95 0.803 ms, 20 cached actual glyph previous+next pairs p95 2.522 ms. No scientific acceptance inferred. Windows actual settings save p95 (10 each) theme 52.52 ms, language 47.88 ms, simple unchanged save 284.35 ms (NOT_MET against 100 ms, one observed high latency); Linux 24.56/26.47/24.33 ms. Preserve failure, do not count earlier repaint-only tests as setting-save evidence.

Final closure changes: avoid I/O for unchanged GUI preferences and avoid theme/style and language work on unrelated edits; measure changed reviewer identity separately from unchanged save. Qt selected by default iff exact pair is in the hash-approved install plan. Legacy plans still select Tk; explicit --ui tk always available. Requested Qt absent from plan is rejected. Existing installs are not silently mutated or downloaded on Start. New standalone Setup-Auto resolves the exact Qt pair with existing consent/lock mechanism; actual native candidate default Qt launch and relocated/repaired default Qt launch are tested, explicit Tk path preserved. Root-local provenance and plugin checks remain enforced; corrupt Qt fails closed rather than silently falling back. No redistribution approval or owner hardware PASS inferred.

**Current disposition:** BLOCKED_OWNER_HARDWARE for unconditional RC2-04/12 acceptance, with exact new regression required for the activation/performance fix. License OWNER_EXTERNAL, not an engineering blocker. If a hosted regression or original performance budget fails, fix the specific defect; no feature expansion. Native owner mixed-monitor DPI, actual target CUDA full workspace timing, dialog/tray/console and lifecycle verification remain required before final acceptance. Technical RC2-02h prerequisites for RC2-10 and no intermediate patch remain; independent scientific acceptance is deferred to 1.0.

## Regression defect correction — default UI activation

Exact ee64a6a: Qt matrix and Python dependency audit SUCCESS, PR SUCCESS. CPU workflow 46187006311: 61 tests OK (3 skipped), 418 tests OK (11 skipped), then failed in the separate actual synthetic Tk screenshot gallery with KeyError `plan` because its Linux fake installed-profile receipt contained only `profile`. The gallery is intentionally Tk-only; select `--ui tk` explicitly in this fixture rather than weakening the real auto/Qt approved-lock guard. Missing plan metadata now produces a precise fail-closed ValueError for auto or Qt; added negative and explicit-fallback controls. Existing gallery captures and assertions remain intact, no retry or error suppression. The native actual default Qt and repaired-relocated Qt checks still exercise approved real plans. Exact fix regression required. Windows p95 actual settings saves (ee64a6a, n=10 each): theme 47.96 ms, language 84.08 ms, changed identity 29.82 ms, unchanged 3.52 ms; all measured budgets met, previous 284.35 ms counterevidence retained. Native owner hardware qualification and RC2-02h/10 gate unchanged; license OWNER_EXTERNAL.

## Verified CPU correction and engineering disposition

Exact 0e450a0: PR 46187673526 SUCCESS, CPU 46187672688 SUCCESS (61 tests including 3 skips, 418 including 11 skips, SYNTHETIC_GUI_GALLERY_PASS), advisory audit 46187672671 SUCCESS. Its portable run 46187672610 was still executing at checkpoint. Previous ee64a6a portable 46187006240 SUCCESS: review and CPU both verified locked default Qt and relocated default Qt after repair; auto-first-run confirmed exact pinned Qt pair and explicit Tk fallback. ee64a6a Qt matrix and advisory audit passed; CPU defect fixed by 0e450a0. No remaining planned UI implementation; fix specific bugs if exact qualification fails. Preserve BLOCKED_OWNER_HARDWARE until native target evidence; do not issue unconditional PASS or owner patch. License OWNER_EXTERNAL. Independent RC2-05 real-source profiling may proceed. No owner action now; use one consolidated native acceptance session, not repeated intermediate packages.
