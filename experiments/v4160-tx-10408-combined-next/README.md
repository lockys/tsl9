# TX reconstruction and 0x10408 combined diagnostic

This offline experiment links the pinned eight-leaf candidate with the TX instruction reconstruction under the 0x10408 diagnostic's relaxation and GP assumptions. It checks the selected 73,672 bytes against the pinned original, requires the same-configuration baseline's 93 differences to be confined to TX, and checks the eight TX entry relocations before and after stripping, including an actual addend mutation. It also inventories undefined symbols and rejects PT_LOAD segments. All three TX symbol metadata records and their selected output-section ownership are checked against the combined baseline, with a real same-address SHN_ABS negative control.

Both snapshots must contain exactly the planned selected sections at their expected output names, addresses and sizes; missing, extra and misplaced entries are tested separately. Each C/C++ final snapshot checks the opcode, rd and target of all 12 diagnostic JAL call sites. Separate actual linked ELF copies mutate one JAL rd and the 0x10408 caller and leaf bytes; each must fail its specific guard. The actual linked GP symbol is checked against the assumed `0x20004000` in both baseline and replacement. A separately combined-linked wrong-GP control is rejected by that symbol guard; a separately combined-linked `tsl9_witness_10408+1` control is rejected by the original 0x10408 leaf-byte guard. These controls do not claim subsequent guards ran. The replacement's fixed-PC AUIPC/ADDI pair is independently decoded to `0x2000b18c`, and an actual linked-byte mutation is rejected by the address guard. The numeric witness is only a synthetic link witness, not proof of a runtime binding or RAM ownership. This is an eight-leaf TX A/B comparison, not an independently linked seven-versus-eight comparison.

The four eight-leaf objects are read once each, checked against the hardcoded pins, and written as independent files in a private temporary directory. Audit and links use these copies, whose original and snapshot paths are reported and whose pins are checked before and after use. Later changes to the originals cannot change the copies. This is not OS-enforced immutability: another process with access could alter a copy between checks or during use. Other dependencies and TOCTOU risks remain; the post-use check does not prove what a tool read in between.

The verifier contains explicit SHA-256 pins for exactly six direct Python helpers. It reads each helper once and compiles and executes the verified bytes, including the ELF parser at the path supplied by the authenticated diagnostic. The verifier and its pins must themselves be trusted: these checks authenticate only those direct files, not transitive imports, data, tools or other dependencies, and do not establish historic provenance. Updating a helper requires independently reviewing and explicitly updating its pin.

The script **intentionally exits 1**, even when these bounded checks pass. The eight-leaf provenance is not completely established, and broader ownership controls remain incomplete. The inputs include non-C and opaque material and address witnesses; the check does not prove device behavior, full source recovery, formal integration or a flashable image.

On the development host, run with the same LLVM tool directory used by the neighboring diagnostics:

```powershell
$llvm = 'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'
python -I -B experiments/v4160-tx-10408-combined-next/verify.py --tool-dir $llvm
python -I -OB experiments/v4160-tx-10408-combined-next/verify.py --tool-dir $llvm
```

Run the full local unit suite with `python -I -B experiments/v4160-tx-10408-combined-next/test_verify.py` and `python -I -OB experiments/v4160-tx-10408-combined-next/test_verify.py`. The real linked negative control runs as part of the diagnostic above.

Validation after adding helper pins: both 12-test runs passed. A fresh eight-leaf rebuild in a temporary directory under this experiment used the indexed NDK tools; the build wrapper's `probe.HERE` output-parent guard was set to that temporary directory to keep all output here. Its inner build exited 0 and its wrapper remained fail-closed. Both isolated combined diagnostic modes ran against that rebuild: C and C++ each had zero selected-byte differences and passed the bounded controls before the intentional fail-closed exit 1. Temporary rebuild output was removed.

A zero selected-byte difference is a diagnostic result, not the overall acceptance verdict. Check the final error and exit status.
