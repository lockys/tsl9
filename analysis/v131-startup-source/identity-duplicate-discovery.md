# Offline BIN identity duplicate discovery

`python scripts/search_v131_gap.py` inspects Git-listed, non-ignored local files read-only; no device is accessed. BIN coordinate inheritance requires both complete SHA-256 and length to match a fixed, sealed mapping identity. Existing fixed paths still fail closed on identity mismatch. Identities with conflicting mapped bases are not inherited. Inheritance supplies only the existing coordinate and comparison scope; it does not establish provenance, installation, pairing, or new byte coverage.

A local discovery run found 107 HEX/BIN entries: 43 unmapped BINs, 22 matching overlap with incomplete gap, 2 conflicting overlap, 18 with no overlap, and 22 noncanonical/non-Intel HEX entries. Four previously unmapped BINs inherited a fixed identity: three had matching overlap with an incomplete gap and one had no overlap. None was a full-gap matching candidate. Counts describe this local inventory and may vary with non-ignored files; no paths, hashes, or payload bytes are recorded here.

Synthetic tests cover exact identity, length and hash failures, fixed-path mutation, and conflicting coordinate mappings. A SHA-256 match is treated as identity evidence, not a mathematical proof that different inputs cannot collide.
