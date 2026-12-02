# Fresh v4.1.60 selected ownership assessment

Offline observation of the current working-tree source and mapping, not the stale A968 snapshot. No device or network was used. This is **not** a complete image, a flashable artifact, a pure-C recovery percentage, or proof of runtime behavior.

## Actual run (Windows, Git Bash)

Python 3.11.15; Android NDK 27.1.12297006 clang 18.0.2 and LLD 18.0.2. The external directory was created uniquely by the first command; the `--out` path itself did not exist. Output remains there at the time of this report. No worktree was created.

```sh
python -I -B -c "import tempfile; print(tempfile.mkdtemp(prefix='tsl9-fresh-'))"
# C:\Users\locky\AppData\Local\Temp\tsl9-fresh-hie4v40y
python -I -B scripts/build-source-spans.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin' --out 'C:/Users/locky/AppData/Local/Temp/tsl9-fresh-hie4v40y/selected'
# passed=true, bytes_per_mode=73672, spans=3, excluded_bytes=3128,
# candidate_bytes_read=0, excluded_read=false, complete_firmware=false, flashable=false
export TSL9_FRESH_BUILD='C:/Users/locky/AppData/Local/Temp/tsl9-fresh-hie4v40y/selected/build/source'
python -I -B experiments/v4160-current-coverage-fresh-next/map.py --build "$TSL9_FRESH_BUILD" > 'C:/Users/locky/AppData/Local/Temp/tsl9-fresh-hie4v40y/coverage.json'
python -I -B -O experiments/v4160-current-coverage-fresh-next/map.py --build "$TSL9_FRESH_BUILD" > 'C:/Users/locky/AppData/Local/Temp/tsl9-fresh-hie4v40y/coverage-O.json'
cmp 'C:/Users/locky/AppData/Local/Temp/tsl9-fresh-hie4v40y/coverage.json' 'C:/Users/locky/AppData/Local/Temp/tsl9-fresh-hie4v40y/coverage-O.json'
# identical
python -I -B experiments/v4160-current-coverage-fresh-next/test_map.py -v
python -I -B -O experiments/v4160-current-coverage-fresh-next/test_map.py -v
# each: Ran 8 tests, OK
cp 'C:/Users/locky/AppData/Local/Temp/tsl9-fresh-hie4v40y/coverage.json' experiments/v4160-current-coverage-fresh-next/coverage.json
```

For reproduction use a **new** external temporary directory and replace both paths; never redirect over an existing file. The build itself ran normally, not under Python `-O`; both assessment modes and their tests ran separately. Tests include deliberately wrong section count, reference, prelink and linked pins, duplicate owner, mutated aggregate bytes and excluded section. These negative controls test guard behavior, not an independent linker or parser.

## Findings

The C-mode assessment joins each selected prelink aggregate section to a unique freshly built input section by name and identical bytes; TX composite is a separate postpass owner. It checks counts, placement, overlaps, pins and linked section bytes at original coordinates. `coverage.json` contains every section, owner, per-section prelink digest and all difference addresses.

- Selected 6,266 sections, 73,672 of 76,800 positions (95.927083%); gaps `[0x14056,0x14c8a)` = 3,124 and `[0x1a69c,0x1a6a0)` = 4. These are selection exclusions, not evidence of absent source or code.
- 121 bytes / 31 sections are attributed to the explicit opaque byte carrier; 73,551 bytes are conservatively **unclassified source or composite**, not proven pure C. A `.c` filename can contain assembly, data, byte carriers, generated code or mixed mechanisms. This does not count semantic reconstruction.
- Linked selected bytes differ from the pinned decoded reference at 93 positions, all in `[0x8a7f,0x8b6c)`; exact coordinates are in `coverage.json`. The 3,128 excluded bytes were not compared. The linked pin matching is not original-byte equality.
- Official `build-source-spans.py` builds both C and C++ modes and verifies equal selected linked digests. The detailed ownership join here is C mode only.

## Integrity and limitations

SHA-256 values from this run:

| Item | SHA-256 |
|---|---|
| `src/compact-layout.json` | `af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b` |
| `src/source-build-manifest.json` | `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739` |
| decoded original reference | `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` |
| fresh aggregate C object | `71afed0ea744a7f5c778382874390d69a89060b360d118d27f57ec104ebfe3a0` |
| selected prelink bytes, matching mapping pin | `dcd95ced1b18f7621ef0024aa83ba5b04074fc6056e7ae32b679143e33b88cba` |
| selected linked bytes, matching mapping pin | `ef9d3be753f02d5802a2c2feda99aa94b9b3c3acc2b55d32f8f480719d658a54` |
| fresh C linked ELF | `07419a21f72760d60a4df48f3e5a0ac9b555dad874c1ae76dd0590ba8a9ece21` |
| `coverage.json` | `2eb8ce2c464acfa1834bbfe1d63b1b00b4ecbdc3f493740656d1d17d017dc0f8` |
| `scripts/build-source-spans.py` | `8336eabca9a3c157930b83a6ae387f7d9c3c0618a7ccf398c845e39681592e83` |
| `scripts/build-compact-source-layout.py` | `1714c0e4f5f62095591f2c58bf5eba6aed994f4c6747995e07de14f263300151` |
| `scripts/source-build-support.py` | `50d8e229a2f95128197a9dccd1a04c187ac98a192d911c74e20305d6e1d5fadd` |
| `src/native/tx_candidate/postpass/elf32.py` | `00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141` |
| clang.exe | `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6` |
| ld.lld.exe | `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f` |

Reference: `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`. Source inputs and builder dependencies are those checked by `scripts/source-build-support.py` and the invoked official builder chain; the local working tree contains staged and untracked files, so the Git HEAD alone does not identify the build. Hashes identify local bytes, not vendor authenticity or independent provenance.

The official compact builder checks a strict link fails with exactly seven undefined symbols, then uses seven numeric `--defsym` witnesses to make a diagnostic link with no PT_LOAD. Those witnesses are assumptions, not evidence of actual provider ownership, ROM/RAM contents, or flashability. The same build invocation produced the aggregate and ELF and checked linked placement and pin; this assessment does not independently replay every relocation or prove the linker binary/toolchain trustworthy. The selected hash and placement do not prove full-image equivalence, execution, hardware compatibility, or correctness of excluded content. The old snapshot remains untouched.
