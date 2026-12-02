# Exploratory inventory — INCOMPLETE, NOT APPROVED

This is **not** the requested bounded proof. It is a reproducible preliminary static inventory of the eight pinned ET_REL inputs. No inventory is an approved expectation. The SHA-256 values are copied from `v4160-eight-leaf-selected-link/probe.py`; they are identity pins, not source provenance. The inherited seven-leaf identity parser and its loader are themselves pinned. No firmware or hardware is executed.

For each same-language, same-variant pair, the inventory compares executable allocated section name/type/flags/alignment/size/raw bytes, and emits multiset differences for parsed symbol and RELA records. In all four measured cases the only executable section byte/metadata difference is `.text.tsl9_state_leaf_entry_10408`: seven is 6 bytes `03c521058280`, eight is 10 bytes `37050000034505008280` (type 1, flags 6, alignment 2). Thus it is **not** a new `.leaf_10408` section in these objects. Four added relocations in this section occur at offsets 0 and 4, types 26/51 and 27/51 respectively; types 26 and 27 target hidden undefined `tsl9_witness_10408`. See `inventory.json` for all four complete observed deltas, including symbols and caller records. `inventory-opt.json` is the optimized-interpreter run. Both runs exit 1 intentionally.

Critical omissions: this code reports rather than guards the expected delta; it does not independently establish caller referent/alias uniqueness, reject extra aliases/callers, compare all symbol identities with proper section-symbol/PC-relative pairing semantics, validate all relocation encodings, or test parser adversarial completeness. It does not prove non-executable sections, flags approval, source provenance, final placement or linked image. The symbol and relocation multiset formats omit some metadata (including symbol index/table identity and section header fields); they must not be mistaken for full identity comparisons. The section filter excludes non-allocated/non-executable function sections. The real-ELF mutation tests demonstrate only inventory visibility, **not** rejection guards: one input SHA guard is checked exactly; bytes/flags/symbol/relocation tests inspect the resulting inventory. Additional alias and caller mutations remain untested. In particular the requested precise guard reasons and full set of mutation tests are not implemented.

```
python -B experiments/v4160-eight-leaf-object-delta/diagnose.py
python -O -B experiments/v4160-eight-leaf-object-delta/diagnose.py
python -B experiments/v4160-eight-leaf-object-delta/test_inventory.py
python -O -B experiments/v4160-eight-leaf-object-delta/test_inventory.py
```

The inventory commands returned 1, while the three preliminary tests passed under each interpreter mode. Further work must specify independent allowable transformations before implementing proof guards; the observed output must not be silently promoted into an approved baseline.
