# Conditional dispatcher execution fragment

This component preserves the original 96 bytes at model addresses [0x901A,0x907A), with seven semantic relocations: five local direct-control instructions and the 0x9034 HI / 0x9038 own-LOW pair. It is compiled as C11 and C++17 containing RV32 assembly data directives. No target instruction is executed or emulated.

The only new global is `__tsl9v4160_conditional_code_901a`, GLOBAL NOTYPE, size zero, default visibility, in `.text.tsl9v4160.conditional_dispatcher_901a`. The header declares a byte-array storage identity and supplies no C-callable function prototype. There is no FUNC symbol or canonical alias. All original 16 opaque canonical names, including `__tsl9v4160_address_901a`, remain NOTYPE, size zero, UND after actual partial linking. Capturing a conditional execution fragment at the same numeric VA does not implement the opaque canonical identity or prove resident invocation/ABI.

The pair materializes numeric RAM 0x2000BE08 using the existing real `__tsl9v4160_ram` OBJECT at 0x20004000 plus 0x7E08. No RAM storage, value or address view is added. At 0x9040 the original LW loads slot+4 into a3; the zero guard at 0x9042 skips 0x9058 C.JALR a3. Its return continuation is 0x905A. The prior pinned registration certificate supplies the conditional pointer-store-to-load mechanism. Runtime pointer lifetime, alias writers, original resident behavior and C ABI remain unknown.

`audit-native.py` builds fresh actual objects and ET_REL partials in a new build directory, checks exact raw bytes, symbols including raw `st_other`, normalized RELA multiplicity and independently decoded raw control/PCREL coverage. It then partial-links the supplied old 599-allocation object without recompiling that project. Both language modes preserve all old 599 allocations, global symbol metadata and 6,672 semantic relocations. The result has 600 allocations and 6,679 relocations; all original 23 UND remain. Actual strict links fail on the expected dependencies. Standalone and combined ADDRESS-WITNESS-ONLY ELFs reproduce the original bytes at original VAs. Their numeric bindings and any ELF LOAD/file padding are not providers or firmware BINs.

The final receipt is `build/233af79e49174195bd75b99ae67e4f3c/verification.json`. Both language modes produce identical original objects, partials and combined objects. Thirteen actual ELF negative fixtures per language (26 total) are rejected by the same inspector:

- accidental canonical same-section alias with no extra bytes;
- extra storage defining the original canonical name;
- helper promoted to FUNC, changed to SHN_ABS, given nonzero size, or given nondefault visibility;
- original RAM dependency replaced by a numeric ABS symbol;
- changed HI addend, LOW I-to-S type, own-HI addend, direct branch addend, or missing control RELA;
- changed original instruction byte.

Every negative receipt records its actual fixture path, reread SHA and inspector reason. Earlier build artifacts remain; `f1a8c36d778a4bfa8167572a2f51b35a` was the first successful audit and is superseded by the final receipt, which also independently recomputes raw relocation coverage. Failed diagnostic runs carry no successful receipt and are not delivery claims.

Run `python audit-native.py` to repeat the host-only compile/audit. It writes only a fresh directory in this scope. `generate-native.py` reconstructs the four pinned inputs from the sealed triage but should not be rerun against sealed files during integration. `seal.json` pins the final sources, plan, CFG, scripts and successful receipt. No ROOT/D project, frozen verifier or previous sealed scope is modified by this work. There is no network, hardware, target execution, emulator, BIN generation, OTA or physical-readiness claim.
