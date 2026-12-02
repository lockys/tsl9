# 105c4 fresh original — incomplete

`python -B experiments/v4160-105c4-fresh-original-turn/verify.py` and the same command with `-O` snapshot and check local SHA-256 pins for the receipt, formal and curated sources, resource header, and compiler. They compare source bytes and deliberately return `passed: false`, exit 1. The local pins are not an external trust root.

This is only a preliminary guard. Receipt parsing, isolated preprocessing, compiler invocations, ELF examination, post-run hashes and requested negative controls are **not implemented**. No object was produced, target run, historical provenance inferred, or comparison claimed. Do not treat this as the requested experiment.
