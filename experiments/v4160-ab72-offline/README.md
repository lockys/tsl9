# 0xab72 isolated C candidate

The pinned original BIN contains `17150020034555378280` at `0xab72`.
The checked AUIPC/LBU/return decoding addresses `0x2000bee7`. The candidate
expresses the unsigned volatile byte load in C, without inline assembly.

`test_verify_compiled.py` freshly compiles and links the candidate in C11 and
C++17, using a numeric data-address witness and checking the executable section
at the original PC against the BIN. Wrong address, signed byte, increment and
constant-return variants differ, in both profiles. Normal and optimized Python
modes are supported. The test pins the firmware and the two tool executables;
it does not pin their full dependency closure or the imported ELF checker.

`test_link_original_caller.py` checks the actual saved aggregate relocation in
`.text.tsl9_events_13aec`: offset 4, `R_RISCV_JAL`, addend 0, initially
undefined `tsl9_events_external_ab72`. It directly links that real caller
section to the isolated C candidate under strict undefined-symbol checking.
The resulting caller's `0x13af0` JAL bytes `ef702f88` and candidate bytes
match the BIN for C/C++; missing or duplicate candidate, missing data witness,
and wrong data address are detected. The other aggregate sections are
discarded; this does not integrate the original owner or compact alias map.
The saved aggregate is hash-pinned but its original provenance is trusted.
`test_instruction_caller.py` also searches every halfword-aligned BIN offset
for the syntactic JAL-to-AB72 encoding and finds only `0x13af0`; data can
resemble instructions, and indirect or compressed calls are outside this scan.

These are local diagnostics, not a complete call graph, runtime RAM proof,
full-source integration, or flashable firmware claim. The current formal mixed
C/assembly source remains unchanged. The standalone verifiers intentionally
return `passed: false` and exit 1.
