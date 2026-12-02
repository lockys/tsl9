# R56 independent callback scope and caller contracts

Sources are fixed server RuntimeV4.1.00 SHA
32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc,
base8000, and canonical SHA
82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8.
This does not establish physical hardwareV4.1.60 equivalence.

## Scope history and retained evidence

Initial authorized canonical-only windows were13156..133FA and13CC8..13E6A.
They contain8 complete functions,371 instructions/1094B, retained in
canonical-candidates.json and window-classification.json. Their full disassembly
was decoded only within those windows. No protected adjacent body/data was
decoded. The parent then selected only13156 and13CC8 and admitted two exact
additional code ranges13960..139BA and13CAC..13CC8 to close their direct callers.

The selected four functions total105 instructions/258B:

| Complete half-open range | Instructions | Bytes |
| --- | ---: | ---: |
|13156..13160|3|10|
|13960..139BA|42|90|
|13CAC..13CC8|12|28|
|13CC8..13D4A|48|130|

Four own fresh r2 calls actually completed and each raw/canonical comparison
passed, but the final metadata assertion incorrectly expected5 indirect edges
instead of4. That producer ended with exit1 before its full stdout/digests were
retained. fresh-observation-notes.json and the exact initial checker disclose
this limitation. The corrected fresh checker is reproducible but was not rerun.
No unselected body received a fresh read. Independently,
retained-selected-proof.json compares the parent's complete retained fresh
candidate to this worker's canonical capture and immutable original code bytes.
It identifies that engine output as the parent's producer, not this worker's.

## Minimal code closure

The four selected bodies reference only existing numeric RAM origin2000C790
through2 HI/LO pairs. R39's original14A5E pair already supplies the same
__tsl9_config_records symbol; retain it as an unresolved layout symbol without
allocating a guessed structure. No new lookup/table/data payload is needed.

Four direct4B edges are13994→8CFA(rd1),13CC0→8CFA(rd0),
13CC4→13960(rd0),13D20→13CAC(rd1). There are no compressed external edges.
Expected caller-port relocations are4 JAL plus2 HI20/LO12 pairs=8, one I pair
and one S pair. With the two helper bodies local, the native unit's only required
external names should be the existing data symbol and a new hidden alias to8CFA.
No new physical MCU, GPIO, allocation or ROM binding assumption is required to
preserve these caller-level instructions. Existing ROM/GP/transport ABI remains
unproved, so this is a native caller closure, not physical firmware closure.

The R55 native ELF already contains LOCAL/FUNC tsl9_ble_frame_8cfa,280B, whose
emitted body SHA is25e57f495b21a998882ab0d5a7950e4e60c4c15c47234acc2949d52669a2d23e.
Expose one strong GLOBAL/FUNC/HIDDEN alias with identical section/value/size280.
Keep the original private name/body and all its relocations. Do not add a jump
stub, duplicate code, writable/RO allocation or substitute a shortened entry.
At unit scope this alias remains undefined; at platform scope both new references
must resolve to the actual defined alias at that same body.

##13156..13160: clear byte, preserve raw return

The AUIPC13156 plus SB1315A targets2000C790 exactly. It stores zero to one byte
and returns. It neither initializes adjacent bytes nor loads contents. a0 is
never assigned, so the incoming raw a0 remains the returned scalar. Do not force
a status0 or infer successful hardware work from this flag clear. The scratch
a5 PC-relative formation must be relocated with an actual HI20/LO12_S pair;
copying the old PC-dependent immediate into a new image is insufficient.

##13CAC..13CC8: raw pointer/length short circuit and two tails

Incoming registers are A=a0,B=a1,P=a2,N=a3. The first four moves put A in a6,
B in a7,P in a5,N in a4. Those scratch-register side effects are real.

If P!=0 AND N!=0, tail13960 at13CC4 with original a0..a3 still live. Otherwise
restore a3=N,a2=P,a1=B,a0=A from the scratch registers and tail8CFA at13CC0.
Thus P==0,N!=0 is forwarded directly to8CFA; P!=0,N==0 is also forwarded. Do
not add a null-source/length clamp, Boolean conversion or forced return. Both
paths inherit their tail callee's raw return. There is no local stack frame,
ROM access, allocation, table or data-content read.

##13960..139BA: raw allocation/copy/reply/release order

Input A=a0,B=a1,P=a2,N=a3. Frame48 saves old s1+36,s2+32,s3+28,
RA+44,s0+40 and P+12,N+8. Local bytes0..7 and16..27 are not initialized.
Preserve A in s2 and B in s3. Fresh ROM40070 receives a0=N exactly, unlike
R55's13AF0 wrapper which supplied low32(N+1). Other live argument registers
are not zeroed. If its return is0, restore and RET0; no copy/reply/release follows.

For nonzero Q:
1. Reload N fromSP+8, freshly load ROM4004C, reload P fromSP+12, set a1=P,
   a2=N and preserve Q in s0. Invoke the copied target with a0=Q. There is no
   locally written length/header prefix in this function.
2. Reload N fromSP+8 again and call8CFA(a0=A,a1=B,a2=Q,a3=N).
3. Ignore that call's raw result, set a0=Q, restore saved registers, freshly load
   ROM40068 into t1 before restoring old s1, restoreSP and JR t1.

The overall nonzero-allocation result is the release-like tail provider's raw
scalar, not the builder result and not a local success value. No local condition
tests copy or builder success. Allocation/copy/reply prefixes are not rolled back
if a later dependency does not return. ROM prototypes, allocation span, overlap
behavior, ownership and physical effects are unknown. Stack reloads and fresh
ROM loads must retain their original order; no invented provider completion is
proved by static code.

##13CC8..13D4A: exactly two live slot attempts, then release tail

Input P=a0. P==0 reaches the separate RET13D48 without frame creation or writes;
a0 remains0. Otherwise frame32 saves old s2+16,s0+24,s1+20,s3+12,
s4+8,s5+4,RA+28; bytes0..3 remain uninitialized. Keep P in s0,
S=low32(P+1) in s5 and B=2000C790 in s4. Iterate i=0 then i=1 only; stride4
is an observed overlapping field view, not proof of a structure size.

For each i use R=B+4*i and short-circuit in this order:
1. Fresh LHU[R+2]; if equal0xFFFE skip this slot.
2. Fresh LBU[R+5]; if nonzero skip.
3. Fresh LBU[R+4]; if zero skip.
4. Fresh LHU[R+2] again into a0; do not reuse the first halfword snapshot.
5. Fresh LBU[P] into a3 for this eligible attempt; a2=S,a1=186(0xBA).
   Call13CAC(a0=the newly loaded handle,a1=186,a2=S,a3=that byte).

Ignore the call's raw result and proceed to the second round. Callback/copy/
ROM effects may change slots or P's first byte before that round, so the next
reads cannot be hoisted. S is computed once from the original P and uses raw32
addition; P=0xFFFFFFFF therefore yields S=0. N is an unsigned byte and may be0,
which selects13CAC's direct8CFA path. There is no extra span/alignment guard.

After both rounds, even if neither slot was eligible, put original P in a0,
restore saved registers, freshly load ROM40068 at13D3C, restoreSP and tail it.
The return comes from that tail provider. Do not return the last reply result,
preserve P as a claimed return, free only on an eligible attempt or infer that
any physical BLE transmission succeeded. Post-JR loop setup13D44..13D48 belongs
to this complete body and must remain included.

## Initial-window functions not selected for reconstruction

window-classification.json retains every direct site, indirect site, GP access
and numeric PC-relative reference for these six canonical-only bodies:

| Complete range | Instructions / bytes | Dependencies and limits |
| --- | --- | --- |
|13160..133FA|221 /666|24 distinct direct targets listed in the JSON, including protected9298 as address only;6 indirect ROM calls;C790,GP+84,GP+356 references. Existing host/provider report model is not proof of a native ABI-compatible body. No fresh R56 read or port selected.|
|13D4A..13D7A|18 /48|Null input returns;otherwise loads descriptor+8 halfword,+4 word,+2 byte,+0 halfword, calls13CAC then fresh ROM40068 tail with original descriptor. No descriptor contents inspected.|
|13D7A..13D92|9 /24|Writes low8(a2) atSP+15, sets source pointer there and length1, calls13960, returns raw callee result;remaining stack bytes are not a payload claim.|
|13D92..13D9C|3 /10|Moves original a1 into a2, sets a1=189, tails13D7A.|
|13D9C..13E20|42 /132|Two C790-based eligibility attempts call13D7A(handle,175,2);then tail94CC(address94E6,0,1).94CC and94E6 remain outside this read scope.|
|13E20..13E6A|27 /74|Calls13124;9102 with address8E12/delay100,then address99C6/delay200;restores original a0/a1,sets a2=1,tails13D7A.13124 and address targets remain outside scope.|

The selected closure does not require these six functions, their callback
addresses or any unread branch/lookup table. Existing scheduler9102 can be shared
if a later explicit scope selects those other callers, but no such expansion is
performed here. This worker did not compile or execute a firmware/target object;
no network,BLE/CAN/UART/Flash or hardware operation occurred. The later frozen
parent-native artifacts were independently inspected read-only as summarized
below; they remain ET_REL objects, not proof of OTA-loadable firmware.

## Frozen native evidence, independently inspected read-only

native-readonly-proof.json verifies10 retained producer groups: C/C++ unit
RET-only RED and GREEN; C/C++ bridge missing-alias RED and GREEN; and C/C++
26-object platforms. The four GREEN bodies equal the selected original code
except for the4 exactly bound JAL and2 own-anchor HI/LO pairs. Every relocation
opcode/register/rd bit and zero placeholder is checked, and all other bytes
(including fresh reads, raw returns, stack operations and post-tail paths) are
unmasked. Unit GREEN is2,300B SHA
41a157195b5dd09fb941910dfe5589e8427d57b5083f00c8967b5e96915a4963,
2 UND/8 reloc/zero allocated data. The two external tail JALs retain rd0.

The bridge alias GREEN is2,012B SHA
8d2cabd6fa573faa08d4adc527c2e4b9dd8005001a5a56c4c010b4b3b996b74d.
Both original bridge bodies remain byte-identical, and
tsl9_internal_ble_frame_8cfa is strong GLOBAL/FUNC/HIDDEN with the exact same
section/value/size280 as tsl9_ble_frame_8cfa. Missing-alias RED preserves the two
old bodies and lacks only that new alias.

Platform C is97,336B SHA
db5b38dd288fab2ac897ce48902e431a04b5ab45e071ec8114b5371721c095f0;
C++ is97,456B SHA
a8123165905fc85aca9ef7a5fa1f27862bcc0327e5b2cec32d69a81beea19ffb.
Old254 physical bodies/280 FUNC names/26 aliases,24 unchanged raw components,
441B RO and old vector/IRQ/reset bindings are preserved; only the bridge raw
container gains alias metadata. Current totals are258 physical/285 FUNC names,
55 public/27 hidden/118 UND/886 reloc. Both pre-existing R55 callback-address
references and both new8CFA alias references resolve to the real defined bodies.

Four host-only mutations are rejected: change13156's zero-store source register,
alter13CC8's fresh handle reload, turn13CAC's rd0 tail into rd1, and remove
8CFA alias HIDDEN visibility. No target or original instructions are executed or
emulated by these metadata/byte checks. The parent compiler/source identities
and exact RED preimages are guarded rather than claimed as this worker's own
compilation.

The final seal intentionally precedes R56 product copy: the actual destination
is still published R55,310 members/221 inputs,manifest
1ed8c330f702bc668c6ea49cfeae8ac306cbb8fda041988fb779d348a802dea5.
Later R56 destination execution is a separate producer and must not relabel this
phase. Physical ROM/provider ABI, BLE transmission, hardware layout, final linked
image and OTA-loadable BIN all remain unverified.
