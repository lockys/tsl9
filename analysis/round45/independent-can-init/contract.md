# R45 independent CAN initializer contract

Status: static evidence, independent two-body unit RED/GREEN and frozen platform/alias review complete. Parent confirmed actual R45 product copy; the final read-only seal follows that copy and precedes analysis copy. Only the two bodies below are independently interpreted. The other five cohort bodies receive metadata/preservation checks.

## Source and boundary

Fixed server Runtime V4.1.00, base `0x8000`, SHA256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`; canonical linear disassembly SHA256 `82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8`. This is not evidence for the screenshot's V4.1.60.

`static-evidence.json` records full bounded raw bytes, fresh read-only r2 output identities, all decoded instructions, source/tool guards and exact equality with canonical/raw. `0x12B9C..0x12C5E` is 62 instructions/194B; `0x18804..0x188F6` is 99 instructions/242B. Total 161 instructions/436B. Both post-RET clock tails at `0x12C56/0x12C5A` and all six flag-clear tails at `0x188CC..0x188F4` are included. No adjacent functions are retained or interpreted.

## 0x12B9C: sequence and stack

1. Allocate 48 bytes. Save s0 at sp+40 and ra at sp+44; the requested local zero block is sp+0..31. This request does not initialize the unused gap sp+32..39. The native register/frame operations must remain exact.
2. Load a5 freshly from `[0x40048]` at `0x12BA4`, then call it at `0x12BB6` with a0=`0x2000C034`, a1=0, a2=384. Load the pointer freshly again at `0x12BB8`, then call at `0x12BC8` with a0=`0x2000C1B4`, a1=0, a2=228. The instruction evidence establishes a memset-shaped ABI; the actual ROM target, operand units, physical binding and completion/effects remain unproved. No result is checked.
3. Call the existing `0x9A02` GPIO wrapper twice: `(a0,a1,a2)=(0x40010800,4096,24)` at `0x12BD6`, then `(0x40010800,2048,72)` at `0x12BE8`. These are raw arguments, not a claim about physical pins or a specific MCU.
4. Call existing local `0x8518` at `0x12BF4` with `(sp,0,32)`. Then SW value1 at sp+12 (`0x12BFA`), SH value1029/`0x0405` at sp+4 (`0x12C00`). The latter makes byte4=5 and byte5=4 in little endian. All further descriptor defaults depend on this real local callee's fill contract, rather than on the external ROM fill.
5. Read the global word at gp+112 once, at `0x12C08`. Equality with120000000 selects SH10 to sp+0 through tail `0x12C56`; equality with144000000 selects SH12 through `0x12C5A`; equality with96000000 selects SH8 through `0x12C2E`. All merge at `0x12C30/0x12C34`. Any other value performs no halfword store and preserves the initialized descriptor halfword0. No new fallback is permitted.
6. Call `0x18804` with a0=`0x40006400`, a1=sp at `0x12C3E`. After its return, perform fresh LW `[0x40006414]` at `0x12C42`, OR2, SW at `0x12C4C`, regardless of a0. Restore the frame and return. a0 is not subsequently changed, so its returned scalar remains the helper's0/1; the caller never branches on that value.

## Exact relocatable RAM references

`0x12BAE` AUIPC plus `0x12BB2` ADDI computes `0x2000C034` from the original instruction PC; `0x12BC0` plus `0x12BC4` computes `0x2000C1B4`. Both use a0. A relocated image needs genuine HI20/LO12_I references to explicit undefined layout symbols, with each LO pointing to its actual AUIPC anchor; retaining the old PC-dependent immediates would be incorrect.

The second address is384 bytes after the first. The known status-record address `0x2000C28C` is216 bytes after the second. Thus status lies numerically within a228-unit interval beginning at the second address. **Only if** the external fill operand denotes bytes and it actually completes as a fill would the interval be `[0x2000C1B4,0x2000C298)` and include the12 bytes beginning at status. This arithmetic proves neither physical RAM allocation nor actual clearing, status initialization, object identity, or alias permission. Preserve the second block and status as distinct unresolved layout symbols.

## 0x18804: initialization and polls

No stack frame or direct callee. Entry a0 is the register base, a1 the descriptor; a5 retains the base. All register accesses in this body are32-bit LW/SW, while descriptor accesses below retain their byte/halfword/word widths.

At `0x18804..0x18812`, fresh-read base+0, clear bit1, store; independently fresh-read base+0, set bit0, store. The second read cannot be replaced with the first read's cached value.

The first poll starts a4=65536 at `0x18814`. Each iteration reads base+4 freshly at `0x18816`, breaks when bit0=1, otherwise decrements and retries while nonzero. There are at most65536 loop reads, followed by an unconditional independent fresh read at `0x18820`: up to65537 status reads. a0 is set0 before testing this new read. If this fresh bit0 is0, RET at `0x188CA` follows without touching descriptor flags/timing. Neither an earlier observed ready bit nor counter exhaustion determines the result by itself.

If the fresh bit is1, process descriptor words8,12,16,20,24,28 in order. For each, **exact equality to1** sets the corresponding base+0 bit7,6,5,4,3,2; every other raw word clears it. Each update freshly reads base+0, including the clear branch's own post-RET tail. For the first five updates, the **next descriptor word is loaded before the current register store**. This interleaving must survive aliases or live descriptor changes; it cannot become a bulk cached struct read followed by six writes.

| Current descriptor word | Control bit | Next descriptor load before current SW | Current SW |
|---|---:|---|---|
| +8 |7|0x18836: LW +12|0x18838|
| +12 |6|0x18846: LW +16|0x18848|
| +16 |5|0x18856: LW +20|0x18858|
| +20 |4|0x18866: LW +24|0x18868|
| +24 |3|0x18876: LW +28|0x18878|
| +28 |2|none|0x18886|

Read descriptor byte2 (`0x18888`), byte3 (`0x1888C`), byte4 (`0x18896`), byte5 (`0x1889E`), then halfword0 (`0x188A6`), in that order. Compute the raw32-bit expression `(u8[2]<<30)|(u8[3]<<24)|(u8[4]<<16)|(u8[5]<<20)|(u16[0]-1)`, then SW base+28 at `0x188AE`. No field mask, range check, clamp, or prescaler-zero guard exists. Halfword0=0 yields a32-bit subtract-underflow of`0xFFFFFFFF`, forcing the OR result to that value. Conditional on the caller's local zero-fill contract, its recognized values yield timing words`0x00450009`, `0x0045000B`, `0x00450007`; these values are arithmetic observations, not verified bus rates.

Fresh-read base+0 at `0x188B0`, clear bit0 and store at `0x188B4`. The second poll has another65536 budget, now breaks when a fresh base+4 bit0 is0, and always reads base+4 once more at `0x188C2`. Return `(~fresh_status)&1` (0 or1). The final fresh read may differ from the loop's last read. Timeout is finite, yet return1 does not establish physical CAN functionality, interrupt binding, or successful transmission.

## Native acceptance plan and limits

After parent freezes the actual source/header/verifier: snapshot genuine RED/GREEN inputs; compile authored C11/C++17 for freestanding RV32 without executing; independently parse ELF. The two bodies must match all436 original bytes except the four4B JAL sites and two8B PCpairs, with every masked relocation separately proving type/opcode/rd/target/addend/anchor. Expected unmasked bytes404. Verify both aliases as strong hidden same-body references of30B (`0x9A02`) and168B (`0x8518`), not duplicates. Whole-unit and platform metadata and old-body/vector/RO preservation remain separate from the two-body semantic audit. No final seal until parent confirms the actual R45 product-copy phase.

## Retained unit review

Exact native RED/GREEN C/header/verifier snapshots are guarded in `snapshot-manifest.json`; GREEN C SHA256 is`7224e3b6b2a09a49acb1f2a57a541f1e44543ac8789cf0960e0e72716cd21ff0`. Initial product baseline254 files matched every retained size/SHA (`baseline-evidence.json`), at actual R44 manifest`95cc39f82c30288d2a05115b316fa60fa26df53a9c581df6b3b85ac78b082f7f`.

`execution-status.json` records actual independent process exits RED C/C++1/1 and GREEN0/0. Each RED has two scoped body mismatches. Each GREEN raw compiler object is3300B SHA256`52578c1ff6ddb898bac24467a771371820404d53ef45d0cc50de688e2aae80e3`, with7 physical functions/1084B,2 public symbols,5 undefined symbols,23 relocations, no writable/allocated non-executable data and no RELAX. The two deep bodies match404 unmasked original bytes; the two PCpairs and four JAL instructions each prove opcode/register/target/addend/actual LO anchor separately. Other five bodies remain metadata-only here. Parent's later ld-r unit3780B is a different artifact stage and is not conflated with our raw3300B object.

The initial independent verifier adaptation mistakenly left a whole-cohort byte expectation728 instead of1084. Both initial GREEN invocations failed this verifier assertion; `verifier-diagnostic.json` and exact preimage`diagnostic-verifier-before-fix.py` SHA256`e59c7e993e9da62aa8794f2533440f5422869e7ace5861cbb83d2042d3faebf1` retain it. Only this expectation was corrected; all four final runs were then repeated with actual exits retained. No product/native source/original-byte oracle changed and this is not a product finding.

## Frozen platform and shared aliases

`platform-bindings.json` independently parses both parent-emitted16-component ET_REL bundles: C53980B SHA256`329ef2c3ca3a95fb42dc3cddfa4ceee4fbfbcf09f03c669907f8a0cd3d0f5cac`, C++54100B SHA256`f55b548ec4e84d807c543fb50f355ff99a8563b5442a23ebcc72c193edecf67c`. Both have34 public+7 hidden strong global definitions,36 unresolved symbols and427 relocations. Our two deep bodies and their six independently checked symbolic references pass in each bundle. Both prior initializer callsites in `tsl9_entry_init_922e`, offsets36 and48, now resolve to the actual initializer definitions.

All163 previous physical bodies/168 previous function names retain literal bytes. Of15 previous raw component objects,13 retain complete SHA identity. Only scheduler/GPIO and transmit raw objects differ for their new aliases; their old named function bytes, all relocations and data remain identical. Current totals are170 physical bodies and177 function names including7 aliases. The82-word vector block/62 mapped entries and all353 readonly bytes remain identical. No new readonly or writable RAM is allocated. The slots, auxiliary-block and status symbols remain distinct unresolved symbolic references; their final placement/physical alias contract is not solved.

`alias-red-*` and `alias-green-*` are independent parses of genuine parent-produced RED/GREEN objects and their exact retained input preimages, not a new target execution or compilation by that checker. All four RED checker processes exit1 solely because their one new alias is absent; all four GREEN processes exit0. Scheduler/GPIO preserves7 physical bodies/8 old names/10 relocations, with alias`tsl9_internal_gpio_setup_9a02` pointing at the actual30B `tsl9_sgpio_pin_init_9a02` body. Transmit preserves17 physical bodies/17 old names/37 relocations, with alias`tsl9_internal_memset_8518` pointing at the actual168B `tsl9_tx_memset_8518` body. Each alias is GLOBAL/HIDDEN STT_FUNC at exactly the original section/value/size and adds no physical body. GREEN alias units are3156B SHA256`1f3cf8b0007eb5da0f5a3635f1ad7980b0477975a7b53bfd4f43efee7e047a85` and6540B SHA256`26d66615e3d7bb62b9b725c89eb766a9d75fc7c5883273cf81df683d1ce65feb` in both languages.

Platform snapshots preserve34 native sources/dependencies plus2 compact producer receipts (36 copies); the original Runtime is guarded without copying it. Alias snapshots preserve12 exact native source/header/verifier preimages and10 auxiliary receipts/identities. `integration-execution-status.json` retains actual process exits0/1/1/1/1/0/0/0/0 for the platform and eight alias artifact checkers.

An initial snapshot script grouped three intended leaf names into one nonexistent filename because of PowerShell comma/addition precedence. It failed before alias copies; only valid platform snapshots had been copied. `snapshot-diagnostic.json` and exact preimage`diagnostic-snapshot-before-fix.ps1` SHA256`e06443e1fce07faa831f5eef4f7a84f9f96f2863f58a3af6f93a117c78107f79` retain that error. Explicit array grouping fixed the local snapshot helper; the subsequent full snapshot completed with each source/copy hash checked. Parent/native/product sources were never changed by this worker.

## Final phase

Parent's actual guarded R45 product copy completed with current manifest48770B SHA256`06afee503c46fdb347e97610262acf4399a5cdf30494830d855e42d33a19226c`,259 manifest members and190 model inputs. The final auditor independently checks all259 member sizes/hashes and the actual manifest identity. This is static file-integrity evidence; destination behavior/native root verification is separately owned by the parent. The source-baseline254-file attestation and native producers retain their actual prior R44/`95cc39f8...` identity, bound to the exact retained prior-product manifest. They are not relabeled as R45 producer runs. The seal is after-product-copy/before-analysis-copy; no later parent results will be backfilled into this sealed package.

Unresolved: physical MCU/board/pins, ROM identity and fill effects, final RAM placement/aliasing and stack availability, hardware clock, IRQ/controller ABI, successful CAN operation, final linked image and OTA compatibility. No original or rebuilt target was executed or emulated; no network or hardware operation occurred. No excluded identity/secret/callback body was inspected.
