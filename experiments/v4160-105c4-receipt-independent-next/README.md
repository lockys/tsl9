# Independent receipt check: 0x105c4

**Result: bounded checks PASS; original experiment remains INCOMPLETE / FAIL CLOSED.** This independently parses both surviving `run-inventory.json` and `run-optimized.json`, without importing or rerunning the old probe. It compares all four C/C++ × original/split rows in each receipt and their case copies against the actual 76,800-byte BIN (SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`); all 11 labels and 122 bytes match in every row. It checks progress and case-copy symbol metadata, exact recorded negative checks and selected relocations, and normalized complete command arguments, working directories and recorded output/status, including two expected missing-leaf link errors per receipt. Current inputs are checked against pins; current tool/header files are reported separately as PASS, UNAVAILABLE, or FAIL. The two command lists each contain 18 entries: 16 recorded successes and two recorded missing-leaf failures. These are recorded outcomes, not independently reproduced commands.

**Mapping assumption:** `PC = 0x8000 + BIN file offset`; the BIN hash does not establish its load address. All PC and byte correspondence below is conditional on that assumption.

| receipt label / input section suffix (`.text.` prefix) | assumed PC | size |
|---|---:|---:|
| target / tsl9_feature_state_records_provider_105c4 | 0x105c4 | 12 |
| boundary / tsl9_feature_state_records_provider_105d0 | 0x105d0 | 6 |
| fallthrough / tsl9_feature_state_records_block_105d6 | 0x105d6 | 6 |
| fallthrough_next / tsl9_feature_state_records_block_105dc | 0x105dc | 8 |
| return / tsl9_feature_state_records_block_105e4 | 0x105e4 | 4 |
| taken / tsl9_feature_state_records_block_105e8 | 0x105e8 | 4 |
| trampoline_b / tsl9_feature_state_records_provider_107c6 | 0x107c6 | 18 |
| trampoline_a / tsl9_feature_external_1083c | 0x1083c | 12 |
| caller_a / tsl9_feature_external_10944 | 0x10944 | 22 |
| tail / tsl9_feature_state_records_block_10bbe | 0x10bbe | 4 |
| caller_b / tsl9_feature_state_records_block_10bde | 0x10bde | 26 |

The receipt records output labels and symbols, not the original input section headers; the table states the expected suffixes and the validator checks the corresponding recorded symbols. The retained ELFs were deleted; their actual section headers, ELF hashes, relocation records, original linker outputs and prior mutation artifacts cannot be independently rechecked. The selected receipt bytes are checked directly, not asserted to be authenticated ELF evidence. Command and negative-result checks compare records to explicit expectations; they do not replay or authenticate historical execution. Current tool hashes do not prove historical tool identity; unavailable current tools are reported but do not invalidate the separate receipt checks, while a current hash mismatch causes failure. No original receipt or artifact was modified.

## Independent bounded compressed-instruction decoding

The separate decoder extracts compressed RISC-V bit fields directly from the pinned BIN, without the old instruction inventory. It recognizes only these encodings; it is not a general decoder or reachability proof.

| assumed PC | bytes (little-endian halfword) | decode | bounded consequence |
|---|---|---|---|
| 0x105ce | `82 80` (0x8082) | `c.jr x1` | register-indirect transfer, no sequential fallthrough; target unresolved |
| 0x105d4 | `91 eb` (0xeb91) | `c.bnez x15, +20` | taken 0x105e8, not-taken 0x105d6 |
| 0x105da | `09 e7` (0xe709) | `c.bnez x14, +10` | taken 0x105e4, not-taken 0x105dc |
| 0x105ea | `ed bf` (0xbfed) | `c.j -6` | target 0x105e4; no sequential fallthrough |

These are static instruction interpretations, not evidence that those bytes are reachable or executed, that other entries do not exist, or that an ABI holds. No firmware was executed, emulated, flashed, or installed.

## Reproduction and results

From repository root (no output redirection, so no artifacts are overwritten):

```sh
python -B experiments/v4160-105c4-receipt-independent-next/validate.py
python -B experiments/v4160-105c4-receipt-independent-next/test_validate.py
python -B -O experiments/v4160-105c4-receipt-independent-next/validate.py
python -B -O experiments/v4160-105c4-receipt-independent-next/test_validate.py
```

All four commands exited 0. Both test runs passed four test methods: two actual-receipt positives, receipt-copy mutations of bytes, addresses, hashes, command arguments and output, case symbols, negative results, relocations, and schema; a mutated actual BIN copy; and independent positive/negative decoder fixtures. These are in-memory fixtures; historical mutation outcomes cannot be replayed from the saved receipts. `-B` prevents bytecode writes and tests use explicit checks that remain active under `-O`.

The requested prior review was read: it documents that an older exploratory `run.json` was overwritten and an oversized harness output was saved outside the prior experiment directory, with its path and disposition unrecorded. Neither loss is repaired by this check. There is no claim of boundary closure, full image correctness, ABI equivalence, or target runtime behavior.
