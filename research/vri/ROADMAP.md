# VRI — Voynich Research Infrastructure

Roadmap 2.0, owner decision 2026-12-13. Ten mandatory operational deliverables, separate from scientific outcome counts and from VRS RC2. All initially NOT_RUN: these documentation/catalog/validator foundations are not evidence of full acceptance. Implement incrementally alongside the research where prerequisites permit. No scheduled tasks or workflows.

| ID | Work package | Acceptance / question | Package dependencies |
| --- | --- | --- | --- |
| VRI-01 | Source and provenance registry | Versioned source identifiers; exact bytes and SHA-256; origin/edition/date; rights and access; immutable claim and lineage records; source audit and a reproducible manifest. | None within programme |
| VRI-02 | Corpus management | Qualified corpus manifests and reusable read-only loaders; preserve source-specific boundaries and metadata; independent parity check against original sources. | VRI-01 |
| VRI-03 | Transcription normalization | Versioned loss-aware parsing and normalization adapters; uncertain boundaries, labels and glyph units retained; golden fixtures and round-trip or explicit loss accounting. | VRI-01, VRI-02 |
| VRI-04 | Statistical library | Common tested implementations and units for entropy, MI, prediction loss, effect sizes, uncertainty and multiplicity; verify exact parity for frozen protocol adapters before reuse. | VRI-01 |
| VRI-05 | Generative model library | Versioned model interfaces and independently reviewed implementations with deterministic seeds, positive recovery, matched controls and complexity accounting; qualify each required comparator or record blocker. | VRI-01, VRI-04 |
| VRI-06 | Cross-validation | Group-aware nested CV and comparable cohorts; train-only transforms, no leakage, reproducible folds; test group disjointness and reference parity. | VRI-02, VRI-03, VRI-04 |
| VRI-07 | Exposure and holdout management | Audit all known data exposures; freeze group assignments and hashes, custody and access logs; seal prospective final evaluation; demonstrate isolation and document unavailable independent evidence. | VRI-01, VRI-02, VRI-03 |
| VRI-08 | Research integrity checks | Manually invoked schema, dependency, leakage, evidence, reproducibility and report checks; positive and deliberately invalid fixtures; no scheduled automation or RC2 change. | VRI-01, VRI-04, VRI-06, VRI-07 |
| VRI-09 | Dependencies and content-addressed cache | Explicit dependency map and protocol-specific child dependencies; immutable content-addressed artifacts keyed by source/protocol/code/env/split/seed/config; stale-key and cross-split rejection tests. | VRI-01, VRI-07 |
| VRI-10 | Report and archive assembly | Versioned reproducible report/registry assembly, cross-check numerical claims and hashes; test archive verification and regeneration on actual evidence before final release. | VRI-08, VRI-09 |

Each deliverable requires versioned implementation, actual input/output evidence, acceptance tests and documented limitations; mark COMPLETED only after all prescribed acceptance requirements pass. Blocked/incomplete work remains open; no scientific_outcome column for infrastructure. [Register](INFRASTRUCTURE_REGISTER.csv) · [Shared contract](../methodology/ROADMAP_2_EXECUTION.md) · [Dependencies](../methodology/DEPENDENCIES.json) · [Corpus catalog](CORPUS_CATALOG.json) · [Model catalog](MODEL_CATALOG.json). Existing scripts are candidates for reuse, not verified interchangeable libraries. Preserve original protocol-specific paths and no duplicate completion credit.

## Implemented foundations (not VRI acceptance)

[shared_contract.mjs](shared_contract.mjs) exports deterministic manifest serialization, corpus/model metadata checks, group/exposure split validation, SHA-256 cache key construction and artifact hash verification. [Synthetic fixture tests](test_shared_contract.mjs) are manually runnable with `node research/vri/test_shared_contract.mjs`. These helpers reject missing metadata and known split conflicts; they cannot establish actual rights, independent custody, complete exposure histories or source truth. Supply verified inputs and actual protocol-specific acceptance evidence. The catalogs are seeded locators, not completed corpus loaders or model implementations.
