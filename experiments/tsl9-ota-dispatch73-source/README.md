# OTA dispatcher continuation [0x14bf6, 0x14c10)

The local static instruction record in `experiments/tsl9-v4160-startup/src/gatt_ingress_native.c` supports an in-frame call to 0x13052, followed by arguments a3=0, a2=100, a1=0 and a PC-relative address 0x960e in a0, a call to 0x9124, and a jump to 0x14bbc. These addresses and register effects are observed statically; the callees' semantics and the incoming frame are not established. The static record and carrier are not independent evidence. The code is not independently callable.

`verify.py --tool-dir <LLVM-bin>` compiles C and C++, links at 0x14bf6, compares all 26 bytes against the digest-checked carrier, and checks that changing 100 to 99 differs. Both modes and negative controls passed with Android NDK 27.1 LLVM.

The candidate builder and conditional diagnostic now compile and compare this interval before replacing the carrier bytes. Source isolation copies the fragment and checks that mutating its immediate causes the builder to reject the candidate. The isolated C/C++ builds and both builder negative controls passed with Android NDK 27.1 LLVM. The remaining payload still includes opaque original bytes. No REA Evidence, runtime observation, ROM/ABI validation or hardware safety proof is claimed. Do not flash on this basis.
