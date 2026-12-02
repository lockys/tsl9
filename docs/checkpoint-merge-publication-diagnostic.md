# Checkpoint merge gate: bounded offline diagnosis

No merge or reseal is authorized by this assessment. All SHAs are snapshots; recheck remote refs and CI before any future integration. No target hardware was used.

## Ancestry and CI

`git ls-remote origin` reported main `b68672237cd1fd58ff6509b3b0f34506a55ce38d`, matching the local remote-tracking ref. The five checkpoint heads all descend from this main:

| Branch | Head | Commits after main | Relationship |
| --- | --- | ---: | --- |
| cindy/carrier-1abe0-index-checkpoint | c8144cc | 1 | base of mode checkpoint |
| cindy/mode-writer-caller-scan-checkpoint | fe3eec9 | 2 | base of reply checkpoint |
| cindy/boot2580-w-reply-checkpoint | e17f5f8 | 4 | base of event checkpoint |
| cindy/boot2580-w-event-downstream | 1ee1a4a | 6 | contains the preceding three |
| cindy/disassembly-checkpoint-20261103 | 4523317 | 12 | separate line from main |

These are not five independent changes to merge sequentially. Review the four stacked increments and the independent disassembly line separately; test their actual integration with a fresh main in an isolated tree. The local main `0dcc698` is divergent from remote (2 ahead, 497 behind) and its large set of pre-existing untracked files makes it unsuitable as a clean integration base.

`gh run list` returned no runs for any of the five branch names. The recent main workflow run 41206154086 at `6dada472` failed publication identity on Windows, macOS and Ubuntu, before the subsequent host proof steps; it is not a run for current main. The workflow has path filters, so absence of a run is not a pass. Independently running `python scripts/verify-publication.py` in the isolated main checkout and each checkpoint checkout fails on `.gitignore`. Carrier unit tests passed (3) and mode alias scan unit tests passed (4), but neither establishes the complete proof or CI of any branch. A first carrier test invocation used the wrong unittest import context and failed; discovery in the experiment directory passed. The mode direct-caller discovery pattern matched zero tests and is not proof.

## Publication identity

On the isolated `b686722` checkout, a read-only full manifest scan found 3,080 entries: 2,630 exact matches, 354 with matching SHA-256 but mismatched byte count, and 96 with both count and hash mismatched; none missing. The normal verifier stops at the first mismatch. `.gitignore` is a demonstrably stale identity: the manifest's 125-byte hash matches the file before `b686722`, whereas current main has 317 bytes.

A distinct, demonstrated metadata inconsistency predates that change: at `f23f6bd` ("Anonymize public evidence and preserve private originals"), `analysis/v4160-adc-caller-2026-10-22/abi-review/actual-c.json` changed to 29,967 bytes, and the manifest SHA-256 was updated to match those exact bytes, but its byte count remained the previous 30,389. This example proves the hash and length metadata were not updated consistently in that change; it does not establish the mechanism or provenance of all 354 entries. The 96 hash mismatches require separate identity/provenance review; they must not be silently accepted, normalized or resealed. Earlier CI run 41206154086 stopped at `FEATURE-COVERAGE.md`, so its first failure differs from current main and is not evidence of a passing later gate.

## Policy

Hold all merges until the responsible owners establish the intended publication snapshot and provenance of changes, repair the underlying metadata/update process with appropriate regression tests without weakening byte/hash validation, and independently verify all entries. Then obtain passing CI and relevant offline proof for the exact proposed integration SHA, review the disassembly line and stacked increments, and recheck the remote main/ref ancestry. This diagnosis does not approve firmware behavior, target readiness, or flashability.
