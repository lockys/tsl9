# v4.1.60 historical readiness manifest drift

The historical event-word readiness check stopped at the pinned `src/source-manifest.json` input when run against the current working tree. The tree was not changed to bypass that guard. The historical pin is `da0977f19350460ff632278ec6791211a10f3acb630f6c0be0658e3d579e1017`; the observed current file hash is `30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479`.

Using the historical `parent-manifest-v1.py` reconstruction and the exact insertion algorithm from that helper, then applying `source-extension-v1.json`, reconstructed historical bytes hash to the historical pin. Comparing parsed manifests gives the following snapshot:

| Group | Historical entries | Current entries | Added | Removed | Changed |
|---|---:|---:|---:|---:|---:|
| files | 164 | 173 | 9 | 0 | 0 |
| native_units | 125 | 125 | 0 | 0 | 0 |
| native_data_units | 13 | 13 | 0 | 0 | 0 |

The nine added destinations are `src/native/tx_candidate/entry.c`, `host_io.h`, `return_leaf.c`, `tx_io.h`, `tx_native.h`, `valid_body.c`, `conditional_storage.c` (all under `src/native/tx_candidate/`), plus `src/native/receive/conditional_window_1ab37.c` and `src/native/receive/opaque_allowed_gaps.c`. Their listed origin and destination files each matched their respective recorded SHA-256 at inspection. Other top-level JSON values compared equal. This is a metadata and file-hash observation, not a fresh source compilation, original-coordinate link, proof of added files' semantics, or proof that they contribute to the historical 73,538-byte coverage.

Read-only examination of their documented scopes groups the additions into seven TX/conditional RAM files, one 13-byte conditional data window, and one opaque-gap data source. They are provenance `files` entries; no new `native_units` or `native_data_units` entries were added to the historical lists. Existing local experiments describe separate bounded checks, but those were not rerun in this inspection and do not establish a complete firmware provider.

The historical readiness checker reported `evidence_verified=false`, exit 1, at its manifest pin; this is distinct from its documented exit 2 for successfully revalidated but incomplete firmware. Subsequent checks were not reached, so other inputs may also have drifted. Preserve the current manifest and all uncommitted files. A current-state audit requires an explicitly constructed new evidence chain for the added entries, or a separate isolated historical snapshot with all dependencies verified. Neither operation is performed here.

## Parent inventory preflight

On a later read-only pass, the historical `parent-proof-v1.json` inventory contained 2,240 pinned files: 2,238 matched both size and SHA-256, and two differed. Besides the expected parent-manifest difference (the historical parent is earlier than the 164-file extension), `experiments/tsl9-original-RF-tx-path/audit-v1.py` was recorded as 18,012 bytes with SHA-256 `df07a894e789570133bd509105c78c917ae7171aa5543061615b2711883ebb9a`; the current untracked file hashes to `8be3618a7eb97aaa26dd31dcc82cd714fa82d52ca4ff2ba6abbb3090d0ad7677`. A scan of `experiments/**/*.py` found no file of the historical 18,012-byte size, so it found no matching copy in that search scope. This does not exclude Git objects or other locations. This preflight covers the parent inventory only, not every dependency read by the complete readiness audit; its results are sequential observations, not an atomic snapshot. The differing files were left untouched.

The historical script was subsequently found in Git commit `9f299533`: reading its blob returned 18,012 bytes and SHA-256 `df07a894e789570133bd509105c78c917ae7171aa5543061615b2711883ebb9a`.

## Isolated replay attempt

A detached `9f29953358795da33cca4106eac070daf66aaf23` worktree was created outside the working tree at `C:\Users\locky\AppData\Local\Temp\tsl9-historical-639e1100217f4152b878d7ab7fd13734`. Missing historical build artifacts and receipts were copied from the existing workspace into the isolated worktree; copied files are not new compilation evidence. The historical readiness checker was invoked without `--write-receipt`. After missing receipt trees were supplied, it returned exit 1 with `evidence_verified=false` and `Active include closure stays in selected source tree and compiler resources`. No readiness conclusion was obtained.

Tracing the checker identified the first failure in `experiments/tsl9-event-word-table-integration/build/data-v1/c/origin/unit.d`: its source path is the original workspace's `experiments/tsl9-event-word-table-data/event_words.v1.c`, outside the isolated worktree. A separate read-only inspection of all four data-v1 C/C++ origin/curated depfiles found one original-workspace source and one compiler-resource dependency each; each source file's bytes match its same-relative-path isolated counterpart by SHA-256. The failing depfile itself hashes to `623eb56bf1bb27d0b0881ecf7f9da5bcbc187a9f80eaa4bbf45c24bfe33a853f`. This limited mapping observation is not an audit pass: later dependencies and checks were not reached. Do not rewrite historical depfiles or receipts and claim an unchanged replay; fresh compilation or an independently audited path mapping would require a separate evidence chain. The isolated worktree remains available; the original working tree was not reset or cleaned.
