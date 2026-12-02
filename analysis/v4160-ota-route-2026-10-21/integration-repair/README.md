# Explicit code-view schema repair

The first ROOT OTA staging used the sealed `native/` v1 inputs. Its new 13B4C view declared `type: 0` but omitted the separate `elf_type` field required by the unchanged 542-line integration engine. The parent stage preflight initially exposed that missing field, then the complete engine rejected the staged v1 plan at its own NOTYPE gate. That attempt has no successful overall integration receipt. `attempt1-spec.json` preserves its exact spec bytes (SHA256 `3482ac70e37cd975c3d2f088bfaef03b4cff6f74c55b1f559ad07172818eba87`).

The sealed v1 evidence was kept intact. `native-v2/` adds explicit `elf_type: 0` consistently in the plan/CFG and reruns the actual C/C++ inspection, negative fixtures and the frozen engine's extracted code-view input gate. The C and H remain byte-identical to v1. No original instruction, inherited provider, firmware byte or engine validation was changed.

The stage helper's one-use `--repair-view-schema` path first checks the four staged v1 preimages plus the backed-up v1 spec, and then replaces only this round's OTA source/plan/CFG/spec with the pinned v2 inputs. All 26 prior native source pins remain intact. The boundary owner for 13B4C is the actual prior graph rooted at 13E98, with original instruction `7971`; an earlier spoken 13CDC attribution was corrected against that raw graph, never substituted into the final proof.

The v2 complete ROOT CLI subsequently passed at `build/data-anchor-extension-674b00a38c9f45b1a783ca47e4a38b4a/verification.json`: 620 allocations, 7,308 RELA, 63,222 code bytes, 3,676 RO bytes and the same 31 true UND. This is static storage/layout evidence, not target execution or OTA readiness.
