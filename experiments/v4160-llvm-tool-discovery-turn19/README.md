# Historical LLVM discovery probe — disabled

The previously recorded probe is historical and unverified in this session. Its
LLVM path is not in the reverse tool-index; tool capability is not established.
The old code and pins remain solely as historical data. Regression pins are not
independent trust anchors. The CLI never executes tools, reports `probe_passed:
false` and `passed: false`, exits 1, and does not write `result.json`.

`readelf_parser.py` is a standalone pure parser for a bounded, symbol-bearing
RELA `-rW` stdout format. It checks section and record fields together and
rejects malformed input or incorrect section counts. `test_parser.py` uses a
fixed fixture reconstructed from the previously recorded fields, not an
independently preserved stdout capture; it is a regression test only.

Run from this directory with Python only:

```text
python -m unittest -v test_parser
python -O -m unittest -v test_parser
```
