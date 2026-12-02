# Minimal source-backed counter link

This offline experiment compiles the actual `input_state_decoders.c` and `input_counter_data.c` separately in C and C++ using the pinned source manifest and its compile profiles. In an external temporary directory it selects only `.text.tsl9_input_state_decoders_block_a146` and `.rodata.tsl9_input_counter_read_window_1ab48`, places them at `0xa146` and `0x1ab48`, and links them together with `--no-undefined --no-relax`. The consumer provider is `--defsym` **alias to the owner symbol**, not a numeric witness. All other source sections are discarded. No baseline aggregate is needed or consumed.

For each language the checker verifies the input owner section, owner symbol offset and `.size=8`; the actual caller's HI20 and LO12-I relocations and label at offsets 8 and 12; the linked owner and alias are in the same non-absolute section at `0x1ab48`; and the decoded AUIPC/ADDI target at `0xa14e` is `0x1ab48`. The reference decoded BIN must be exactly 76800 bytes with SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. The entire caller section and all eight provider bytes are compared to that BIN, assuming BIN offset = address minus `0x8000`. The provider bytes are `9600b4006aff4cff`. The diagnostic ELF has no PT_LOAD and is deleted with the temporary directory.

Tests compile and link real objects in both languages, including negative controls that omit the owner, use owner+2, and mutate one byte in the compiled provider object. Each must fail for its specific reason. Modifying the BIN outside those windows or appending data is also rejected through the same verifier. Missing tools also fail closed. No Python `assert` is used for verification, so checks remain active under `-O`.

Example (set `TSL9_TOOL_DIR` for the tests if the LLVM directory differs):

```powershell
$tools = 'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'
python -B experiments/v4160-105c4-closure-next/source_backed_counter.py --tool-dir $tools
python -B experiments/v4160-105c4-closure-next/test_source_backed_counter.py
python -B -O experiments/v4160-105c4-closure-next/test_source_backed_counter.py
```

This establishes only the minimal conditional source-provider unit, **not** integration into the `105c4` paired aggregate or its selected-link observer, which still uses an absolute witness. It does not prove counter bounds, actual GP/RAM, runtime behaviour, or firmware readiness. The eight bytes are a bounded window, not a complete table. No device access or flashing is involved; the tools supplied through `--tool-dir` are not verified against a trusted source or version, and the source manifest is not independent provenance proof.
