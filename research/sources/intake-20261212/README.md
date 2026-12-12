# BFM2022 / NAKALA grabber

Python 3.9+ (standard library only). On Windows, extract this package and run:

```powershell
py -3 nakala_grabber.py --out BFM2022 --zip
```

The default collection is https://nakala.fr/collection/10.34847/nkl.93ee3ts1.
The script enumerates public collection records, downloads XML/TEI files,
keeps dataset metadata, checks NAKALA SHA-1 and byte lengths, and records
SHA-256 in `manifest.json`. `--all-files` also fetches non-XML attachments.
`--list-only` inventories records without downloading the file contents.
Rerun the same command after an interruption: validated complete files are
reused, incomplete downloads are restarted. It does not resume within a file.
A ZIP is created only on a complete selected-file run. A repeated pagination
page, unrecognized API response or failed download is reported as an error.
Do not treat the number of records as the number of independent medieval texts.

The API endpoints are `/collections/{identifier}/datas`, `/datas/{identifier}`
and `/data/{identifier}/{sha1}`. API reference: https://api.nakala.fr/doc.
BFM2022 TEI sources are published under the open Etalab license; retain the
original metadata and citation (https://www.ens-lyon.fr/actualite/recherche/publication-du-corpus-bfm2022-de-la-base-de-francais-medieval).

Tests: `py -3 -m unittest -v` (9 offline unit tests passed on 2026-12-12).
Live NAKALA access was NOT RUN successfully: DNS resolution failed in the
execution environment. Actual API pagination/metadata shape must be validated
by a live run; an error is preferable to a silently incomplete corpus.

# Source intake, 2026-12-12

`SOURCE_MANIFEST.tsv` pins all 14 uploaded original files (281,553,077 bytes).
All ZIP CRC checks and gzip integrity checks passed; this does not establish
philological qualification or upstream authenticity. The raw archives are
NOT uploaded to GitHub. DJCyberdog/voynich is public, some redistribution
licenses remain to be checked, direct git transport failed DNS resolution,
and ReM-v2.1_coraxml.zip exceeds GitHub's 100 MiB normal Git file limit.
No paid storage or LFS upload has been authorized. No RC2 files are modified.

ReM TEI/CoraXML: CC BY-SA 4.0 (same corpus in two encodings, not independent).
DIAKORP: CC BY-NC-SA 4.0 per included HistCorp README.
The charter collection's README identifies 57 Latin charters with Czech
abstracts; it must not be used as continuous Old Czech text for E082.
Remaining sources require individual license/provenance checks before public
redistribution. Retain the original bytes and original names for reproducibility.
