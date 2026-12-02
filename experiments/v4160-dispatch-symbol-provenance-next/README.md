# Dispatcher symbol provenance: offline diagnostic

The observer records the positive link seam for C and C++ baseline and candidate diagnostic graphs. It records the dispatcher input relocation, TX input symbols, and final symbols, and checks observed file hashes before and after reading. `result.json` and `result-opt.json` contain compact metadata from normal and optimized Python runs, respectively. The observer requires local build inputs and tools; it is not a self-contained firmware build.

For the observed links the dispatcher relocation names `tsl9_dispatch23_filter_8a56`, while the `.text.tx` input defines `tsl9_filter_external_8a56`. The script-generated alias assignment is inferred from the observed bridge state, not independently captured from the generated linker script. Sharing an address or output section does not prove direct binding, ABI compatibility, runtime reachability, or hardware behavior.

The parent assessment remains `INFORMATIONAL_FAIL_CLOSED`, with six comparison failures and `passed` and `flashable` false. The diagnostic graph includes BIN-derived material and numerical witnesses; this is not an independently reconstructed or flashable image. Temporary build outputs are not an OS sandbox.

Run the small synthetic validation tests from the repository root with `python -B -m unittest discover -s experiments/v4160-dispatch-symbol-provenance-next` and repeat with `python -B -O`. Real observation requires the existing local baseline and configured tools.
