# BOOT2580 command adapter: existing seams and remaining granularity

The useful addition is a **numeric/live command request adapter**, not another TC_BOOT, Flash engine, parser, startup policy or resident ABI. This review reads existing source only. It binds41 complete C function bodies (line/byte positions and SHA256), verifies162 saved original BOOT instruction rows and7 source-gate counterfixtures, and identifies9 existing composition seams. It has not built or run a new adapter.

The original selected BOOT is ID2580 /12,288B, model `[1000,4000)`, SHA `650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb`. `boot-acceptance/final-audit.json` and every member are checked; its source spans, raw operands and exact facts are reused. This does not establish which BOOT/resident is physically installed.

## What should remain delegated

| Role | Existing entry | Boundary |
|---|---|---|
| Authoritative SRAM / known bits | `ta_model.memory` / `tf_model` | Host64KB storage, not a physical-capacity claim. Avoid a second shadow SRAM. |
| Full BOOT256B program wrapper | `fp_program_page` with `FP_BOOT`; `ta_program_page` after `ta_set_flash_backend` | Preserves20E6 CSR800 clear136 → unlock/status49/erase/program256/lock → set136. `FP_ADDRESS` reads aligned shared SRAM live during programming; unaligned/unbacked source requires an explicit primitive. No Flash-status success is invented. |
| Individual lower Flash helpers | `fp_dispatch_helper` | BOOT2FE2/2FEA/3008/3016/3044 only; these omit the enclosing20E6 CSR operations. Use the full wrapper for BC_PROGRAM256 rather than reimplementing it. |
| Metadata selector | `tc_metadata_select`, `tc_metadata_initialize` | Existing five attempts, no sixth read, eight initialized bytes /248 unknown program-source bytes. This is an abstract record/page-view contract, not proof of numeric native-stack aliases or original ROM-copy ABI. |
| Reply composition | `tc_gatt_reply` + `tc_backend.gatt_wrapper` | Public hook. `reply_view`, `general_reply`, `native_reply_builder` and `candidate_reply` in ram_bridge.c are **static**, not direct public APIs. A thin new descriptor/bridge can delegate through existing hooks; do not duplicate the encoder. |
| Startup cancellation / delayed callbacks | `br_stop_startup`, `br_schedule`, `br_dispatch` | Original startup task2 cancellation and registry tick conversion. Scheduling is a request, not automatic delivery. |
| Delivered BOOT callbacks | `ta_dispatch_native` / `nc_run` with NC_BOOT_DISCONNECT, NC_BOOT_JUMP, NC_BOOT_RESET | Existing explicit primitive effects and HALT/TRANSFER semantics. No actual jump/reset is executed. |
| Separate startup decision | `bs_startup_policy_tail`, `bs_stay` | Keep the weak first-byte6F startup policy separate from the OTA E path. E's scheduled jump does not pass that guard. |

## What TC_BOOT / ta_receive already represents

The high-level core already preserves W's active/1026/page0..95 checks, four ordered256B helpers and Flash-before-source readback; metadata's five attempts and unknown248-byte tail; and E's lack of payload revalidation/full-image barrier. `ta_receive` already uses the original BOOT SRAM map, leaves zero-length payload bytes stale, and performs command callback effects before its final parser-state reset. Provider bridges export/import active state around calls. These are positive reuse points, not gaps to rewrite.

The normal BOOT parser payload is `200090AA`, so its data pointer `payload+2=200090AC` is aligned. The supplied alignment2 in current ta_receive is appropriate to that normal route. The command's incoming command/n can legitimately be value arguments taken at the original call boundary; merely caching them is not proof of a source bug.

## Granularity still missing

1. **Identity and fresh mode:** tc_identity/token only compares a staged14-byte value. Original1C4A requests nominal4004C copy8 from1FFFF7EC and6 from1FFFF7E8 into an output buffer, and1C82 returns raw0 for match. S reads mode at22E2 after the identity call22DA returns. A numeric request contract must expose that provider-return/effect boundary and read the mode afterwards. It must not obtain/log real identity values or serialize a real UID packet.

2. **General unaligned command boundary:** core's aligned[1024] temporary and void rom_copy do not carry numeric source/destination/flow. The original moves payload+2 down1..3B, can affect a byte before payload, and later uses the same numeric destination. Core copies only nonnegative indices back into d and then keeps using its temporary, losing some subsequent RAM-alias behavior. This is a gap for the general numeric command boundary; it does not mean the normal aligned BOOT parser always takes that path. Do not substitute an unproved memcpy/memmove ABI.

3. **Readback visibility:** core already reads Flash first and then compares source. In the aligned ta_receive path, d is shared SRAM, not necessarily a whole-page snapshot. New requests should make the two32-bit numeric addresses/widths/known masks visible in that order; later provider effects must remain observable. Preserve first-mismatch silent return.

4. **Metadata flow vs ignored scalar:** S stores active, cancels startup, calls2184 selector2 and ignores its returned numeric scalar before echoing live payload/n. Existing core correctly continues on returned0 or exhausted1. Its negative statuses describe unresolved/busy/transfer, not an original checked scalar. Distinguish established RETURNED with an ignored/unknown scalar from HALT/TRANSFER; do not treat the former as failure or the latter as a successful no-op. Delegating the existing metadata algorithm does not turn its abstract stack into proven numeric stack storage.

5. **TX wrapper level:** original2AA0 goes directly to1848 when pointer==0 or length==0; otherwise it goes through29CE allocate/copy/free. Existing candidate opt-in already performs allocation, live source copy, builder header-before-byte reads and free. Without a candidate, commit_reply is a coarser snapshot/scalar model. The public tc_gatt_reply hook is usable, but those two evidence levels must remain distinct. Keep numeric source vs abstract local-byte ownership explicit and do not generalize the public array API to arbitrary NULL/nonzero-length native pointers. A returned slot commit/link scalar is not BLE delivery or ACK.

E should continue to request192C/200 and20E2/400 without an invented image-complete barrier. GATT R has no established page-read route here; secondary UART R is a different reset event. Candidate SDK models, physical MMIO/Flash success, resident return/copy ABI, root-loader, IRQ/stack and installed identity remain external conditions.

`review.json` contains the detailed findings, reuse interfaces and bounded synthetic follow-up cases. `source-map.json` contains the exact C bodies and raw original rows; no C source is edited. Seven literal source counterfixtures reject changes to the preserved wrap guard, metadata returned-scalar handling, quarters, unknown metadata tail, numeric Flash source, candidate fallback distinction and E/startup separation. They are source-fact checks, not compiled execution tests.

Read-only replay:

```powershell
python -X utf8 -B apk-analysis/tsl9-boot2580-command-adapter-2026-10-21/reuse/check-reuse.py --check
```

This replay is local Python byte/source analysis. No compiler, target execution/emulation, network, hardware, real UID packet, old-code/ROOT/D change or provider is produced. This scope stops writing after seal/readback; any new adapter composition review belongs to a separate scope.
