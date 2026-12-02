# Register ABI review: historical public seal

`python -B scripts/verify-register-historical-seal.py` reads Git blobs directly from commit `f23f6bd2b943da416e3e595cefe407fe52554505`, without checkout or writes. It pins the public derived `analysis/v4160-register-contract-2026-10-22/abi-review/seal.json` to SHA-256 `c234e40107ae5358b0ce4bb7d85f5b486b3efda5480b8e57718d75f768db9ec4`, then hashes all 25 named members from that same commit. A missing commit/blob, changed seal, malformed inventory, or mismatched member fails closed. Git replacement objects are disabled.

At this commit the seal's 25 member digests are reproducible from the public historical bytes. This is digest consistency, not a recreation of the private pre-anonymization seal, independent proof of the original producer, or a rerun of the review. It does not verify today's tree, a complete publication, hardware, ABI on a device, or flashing safety.

Optionally run `python -B scripts/verify-register-historical-seal.py --require-working-tree-match` to additionally require the current bytes of the seal and its 25 members to match the historical blobs. This is only a comparison of these named files; it is not verification of the rest of the working tree. Differences or missing files fail, rather than falling back to the snapshot. No hardware, network, build, or flashing operation is performed.

Tests: `python -B -m unittest discover -s tests -p test_register_historical_seal.py -v`. They exercise missing commits, polluted seal/member bytes and a differing working tree, plus positive snapshot cases. They do not mutate the repository or its seal.
