# Original reset → V1.31 reference entry: reuse and obligations

The existing readable reset model already provides the correct narrow bridge point: `RC_HANDOFF` at18730 with target40000. Its backend may acknowledge a declared host effect, but `rc_reset` still terminates with `RC_TRANSFER`; it does not invent fallthrough to18734. Reuse that boundary and the shared numeric memory/effect-provider style. Do not rewrite the original reset, substitute an IRQ restore function, or resolve the native resident symbol with an address-only witness.

The original ID2966 raw138-byte startup is independently checked: GP20004000, SP20010000,128-byte initializer from1AB60, BSS end2000C958, BC0 WRITE31,804 WRITE3, MSTATUS **SET/OR1888**, MTVEC WRITE803B, clock call18720→1874A, then MEPC WRITE9008 at1872C.18730 is JALx0→40000, so it neither writes RA nor establishes a normal C return. The reset host model's `initial_gp`/`initial_sp` are prefix diagnostics, not live register values after the clock provider. It does not store a live CSR bank or RA.

The separate V1.31 candidate's40000 jump reaches6DE7E. Its own prelude sets GP/SP to the same numeric constants and calls initializer6DE0C at6DEBA, establishing RA6DEBE. The initializer subtracts16 from SP, stores RA atSP+12 (2000FFFC), calls the copied word helper twice, **freshly loads RA** at6DE72, adds16 to SP, then tail-jumps to copied zero helper20000022. That helper returns through the restored RA. Only the expected route reaches outer MRET6DEBE; a changed/unknown stack word must not be replaced with constant6DEBE. Candidate entry/init/seed contains no MEPC or MSTATUS writer: MRET relies on inherited live CSR state and physical semantics not established here.

The current stage's actual C and C++ merged objects independently contain691 allocated sections,8,280 RELA and one true global UND, `__tsl9v4160_rom_entry` (NOTYPE0,size0,value0,SHN_UNDEF). Their numeric witnesses instead carry that name as NOTYPE0,size0,SHN_ABS,value40000. This is explicitly an address witness, not a resident implementation. The receipt records strict rejection; this read-only audit inspects actual ELF metadata but does not rerun a link. Original-image byte fidelity and a conditional SDK candidate do not change that native obligation.

Recommended minimum new interface:

- Select V1.31 explicitly, without changing `RC_WCH_64BE955_V130` or reusing its whole RC/RK/GB profile. The audited existing sources have no complete V1.31 entry/seed/initializer C implementation; `rp_copy` models only the slot4004C byte-copy body.
- Share a known-mask memory context and an explicit CSR/register-state provider with reset and clock. Keep MSTATUS's OR operation and prior unknown bits. Carry MEPC from the provider's live state after1872C; a snapshot must not silently become immutable across callbacks or asynchronous effects.
- Let candidate prelude apply its own GP/SP writes. Never reinterpret reset `initial_gp/sp` fields as proof of a postclock live snapshot or physical RAM validity.
- Bind the copied seed code's bytes and source profile before applying its wordcopy/zero data semantics. Do not execute RAM code, infer instruction visibility/coherence or invent a FENCE.I absent from this entry.
- Preserve linked copy-helper continuations6DE52/6DE72 and the saved/fresh RA stack word. Keep ordinary helper return, divergent transfer, unknown control and MRET as separate effects. `IQ_MRET` is a useful terminal-boundary pattern; `iq_restore_8448`/`iq_irq_8498` are not reusable entry routines because they impose128-byte IRQ frames and different CSR/memory effects.
- Keep inclusive wordcopy endpoints and overlapping final words. The second copy requests140 bytes from6EAA4 but the original sparse HEX supplies136;6EB2C..6EB30 is absent. The later zero overwrite of destination20002EF8 is not proof that the earlier source read succeeds. A missing read must halt unless an explicitly declared synthetic provider supplies a successful, possibly unknown, result; no source byte may be fabricated.
- Emit MRET as a terminal control obligation with available live MEPC/MSTATUS/GP/SP knowledge. An acknowledged host request is not a physical privilege transition or an ordinary return to the reset caller. Preserve strict native UND, all existing storage/RELA and physical-unknown flags.

`source-map.json` contains focused original/native and reference raw rows plus nine exact current API/body functions. `check-reuse.py` checks source operands, current C/CPP ELF roles, source hashes and ten in-memory counterfixtures. These reject MSTATUS overwrite/wrong mask, linked ROM handoff, wrong MEPC CSR, RET-for-MRET, missing initializer link, wrong RA frame offsets, exclusive wordcopy and a numeric-ABS provider masquerade. They are host byte/metadata checks, not compiled target fixtures or target execution.

Read-only replay:

```powershell
python -X utf8 -B apk-analysis/tsl9-resident-entry-reference-2026-10-21/reuse/check-reuse.py --check
```

`--repo-root <retained-input-root>` relocates the required workspace input tree. The checker reads original firmware, candidate carrier/HEX, fixed native stage/objects and the listed current C sources; it does not access D or a network. r2 was used only for preparing focused source rows and is unnecessary during replay.

This is a source-conditional integration recommendation. Original installed resident identity, vendor CSR/ISA/MRET behavior, physical RAM/stack capacity, reserved lowRAM ownership, code coherence, clock success, IRQ interleaving and original C/callback/IRQ ABI remain unproved. No provider, native change, hardware result or OTA-readiness claim is produced.
