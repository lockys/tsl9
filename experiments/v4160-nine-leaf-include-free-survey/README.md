# Nine-leaf include survey (disabled, fail closed)

The entry point currently returns `passed: false` and `import closure unresolved`; it does **not** execute the candidate tree helper or produce a current survey. The helper's pinned bytes do not pin its standard-library import closure or protect against `sys.path`/`sys.modules` shadowing. This does not attempt to secure the Python interpreter itself. Restoring candidate execution requires addressing that closure; a matching helper hash alone is insufficient.

Earlier results (440 baseline files, 442 candidate files, 149 units and five without recognized literal includes) are **historical only**, not current verified counts. Even those results were not a dependency-closure or buildability proof: compiler builtins, external macros, forced includes, generated inputs and search paths remain unverified. The scanner is not a C preprocessor. No compiler, target execution or hardware is involved.

The scanner tests mutate actual source bytes in memory and check that malformed quote/newline syntax is unknown and cannot classify the target as include-free, without affecting a control unit. Run in normal and optimized modes:

```
python -B experiments/v4160-nine-leaf-include-free-survey/test_audit.py
python -O -B experiments/v4160-nine-leaf-include-free-survey/test_audit.py
```
