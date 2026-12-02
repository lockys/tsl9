# v4.1.60 selected owner inventory

Offline inventory of the existing **C-mode selected prelink attribution**, not the entire firmware. `inventory.json` sorts all owners by attributed section bytes, descending, with ties by owner name. The source-format field is a file extension, not a language or recovery classification. No firmware bytes, source excerpts, or literal values are emitted.

## Findings

73,672 bytes across 6,266 selected sections and 124 owner labels. The largest owners are:

| Owner | Selected bytes | Whole-file lexical hints |
|---|---:|---|
| `src/native/receive/remaining_record_dispatch.c` | 6,022 | asm keyword |
| `src/native/receive/action_dispatch.c` | 4,916 | asm keyword |
| `src/native/receive/record_field_transitions.c` | 3,733 | asm keyword, byte-array declaration |
| `src/native/receive/registered_callbacks.c` | 3,220 | asm keyword |
| `src/native/receive/selector_notifications.c` | 3,200 | asm keyword, byte-array declaration |
| `src/native/receive/secondary_message_dispatch.c` | 2,048 | asm keyword |
| `src/native/startup/peripheral_primitives.c` | 2,020 | asm keyword |
| `src/native/receive/central_event_callbacks.c` | 1,938 | asm keyword |
| `src/native/receive/input_state_decoders.c` | 1,822 | asm keyword |
| `src/native/receive/record_field_helpers.c` | 1,564 | asm keyword |

All 123 file owners have a `.c` extension. The remaining label, `TX composite (postpass)`, is synthetic (280 bytes, one section); it is not a source file and receives no source hints. Across the 123 files, the lexical scan finds asm keywords in 110, byte directives in 4, byte-array declarations in 19, and the word `naked` in 25; categories overlap. The upstream classification attributes 121 bytes to an explicit opaque-byte-carrier and 73,551 to unclassified source or composite. Neither those categories nor the lexical hints establish how many bytes are C, assembly, data, or semantically recovered.

## Reproduce and test

From repository root, Python 3.9+; standard library only. Output is JSON on stdout; redirect only to a new file within this experiment if a saved copy is wanted.

```sh
python -I -B experiments/v4160-owner-inventory-next/inventory.py
python -I -B experiments/v4160-owner-inventory-next/test_inventory.py -v
python -I -B -O experiments/v4160-owner-inventory-next/test_inventory.py -v
python -I -B -O experiments/v4160-owner-inventory-next/inventory.py
```

Both test modes: 7 tests passed. Normal and optimized output SHA-256: `fe929e4563dc9ec0551593a3b24c4cf87dd745b9693166e98bc9fdf01ebdd949` (the checked-in output uses this platform's stdout newline convention; compare parsed JSON if newline conventions differ).

## Verification and limitations

The script pins `experiments/v4160-current-coverage-fresh-next/coverage.json` to SHA-256 `2eb8ce2c464acfa1834bbfe1d63b1b00b4ecbdc3f493740656d1d17d017dc0f8`, and `src/source-build-manifest.json` to `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739`. It verifies the manifest hash of every file owner before scanning and fails for missing, changed, or unrecognized owners. The composite has no file snapshot. Hashes identify local inputs, not provenance or authenticity. This does not revalidate other build dependencies, rerun the build, or independently prove the upstream ownership join; see `experiments/v4160-current-coverage-fresh-next/README.md` for that observation and its limitations.

Hints are case-sensitive regex matches on **whole source text**, including comments, strings, inactive branches and unused code; they can have false positives and false negatives. `asm_keyword` matches asm spellings, `byte_directive` matches a small list of assembler data directives, `byte_array_declaration` matches a narrow textual array declaration pattern, and `naked_attribute` matches the word naked anywhere. They do not associate a hint with a particular section, estimate bytes, identify all carriers or verify executable semantics. No hint is proof of pure C, complete decompilation, or runtime behavior. The upstream selection excludes 3,128 positions and reports 93 linked/reference differences; a linked pin match is not reference equality. No device, BIN, source, or git/index was modified.
