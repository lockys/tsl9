# Offline argv flags investigation — INCOMPLETE

This is not argv authorization. The program always reports `passed: false` and exits 1. It never executes the support script or historical commands. The CLI independently pin-checks both traces; `report` accepts in-memory records for mutation tests.

The pinned eight-tree support script is parsed, not executed. Its `command` return AST is checked for the compiler and profile expressions, leaf conditional and the complete ordered tail `-c -MD -MF folder/unit.d -MT unit.o source -o folder/unit.o`. The source assignment and pinned aggregate `compile_one` folder expression (`out / mode / unit['name']`) are checked separately; the pinned probe specifies `temp / 'build'`. Thus dependency and object expectations are independently constructed as `<run-root>\build\<mode>\<unit>\unit.d` and `unit.o`; source is from the pinned manifest mapping. Profile flags are expanded from the pinned manifest. The compiler token is copied from the row and is not verified.

Each run's root is a receipt-derived lexical anchor, not an identity pin: it must be absolute, normalized, use backslashes and have the expected run-name form. Paths in the compared argv must match the constructed paths exactly, including root spelling and case. No filesystem containment or provenance is established. Keys come only from the immediate operand of a unique `-o`, with exact `unit.o` suffix and the selected lexical root. The first valid `-o` path selects that untrusted root; this is not authentication. Rows with invalid output identity or other than one positional source are skipped before key coverage. Positional counting recognizes operands of `-o`, `-MF`, `-MT`, `-x`, and `-mllvm`; it does not validate nonordinary flags or interpret arbitrary option arity. Skipped, unexpected, duplicate and missing keys remain separately reported. Indexed guard differences include exact expected and actual tokens and the reason (`extra argv`, `argv missing`, or `argv replaced`).

Both pinned traces have 246 ordinary comparisons matching the complete shape and 52 unresolved nonordinary records each. The report also compares the two traces by key with only their run roots replaced; differences, if any, are reported without adjusting expectations. The baseline does not resolve data, leaf and other nonordinary argv, link/objcopy records, scheduling, binary identity, historical file contents or provenance. The seven support digest comes from the pinned inventory; the eight support digest is a local observation. Selecting ordinary units through the conditional and unit names, and treating them as unchanged by the nine-leaf patch, remain local-source assumptions. Never use this report to authorize a build.

```
python -B experiments/v4160-nine-leaf-argv-flags-audit/audit.py
python -O -B experiments/v4160-nine-leaf-argv-flags-audit/audit.py
python -B experiments/v4160-nine-leaf-argv-flags-audit/test_incomplete.py
python -O -B experiments/v4160-nine-leaf-argv-flags-audit/test_incomplete.py
```
