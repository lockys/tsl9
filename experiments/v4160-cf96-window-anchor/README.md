# V4.1.60 CF96 reference window anchor

Offline identity and byte-consistency check of the recorded function window
`[0xcf96, 0xd048)`, assuming image base `0x8000`. It checks the pinned
76,800-byte reference BIN and pinned existing evidence, 54 consecutive recorded
rows and 178 reference bytes. The CLI intentionally exits **2** after a
successful partial check, not 0.

```text
python experiments/v4160-cf96-window-anchor/verify.py
python experiments/v4160-cf96-window-anchor/test_verify.py
python -O experiments/v4160-cf96-window-anchor/test_verify.py
```

The tests require both inputs at the paths in `verify.py`. Reads are size-bounded;
special streams can still block. The evidence hash fixes the document but does
not establish its provenance independently. All rows in the selected function
must start inside the window; extra rows outside it are rejected, including
ones that would overlap its beginning. The checks do not decode instructions
or validate disassembly text, instruction reachability, records in other
functions, caller ABI, owner identity, C equivalence or any
runtime effects. The BIN hash is not a full reconstruction comparison. This is
not a replacement for formal pure-C integration and full image acceptance. A
synthetic test deliberately changes the disassembly and semantics annotations,
re-pins that modified input for the test only, and confirms that the byte check
still accepts it; this is a limitation demonstration, not validation of those
annotations.
