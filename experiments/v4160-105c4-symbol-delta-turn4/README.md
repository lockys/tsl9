# Symbol delta observation

`result.json` and `result-O.json` are historical pre-fix reports. They are outdated and untrusted; they do not establish that the symbol guards are sound.

The observation entry point is disabled and fails closed. Real-binary adversarial mutation tests with exact expected rows, including normal and `-O` actual builds, are still required before it can be enabled. The CLI prints its failure record to stdout and does not write either historical report.
