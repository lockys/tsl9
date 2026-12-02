# R55 native service-event support
Goal remains the original hardware/BLE OTA-loadable C/C++ BIN; not achieved by ET_REL.
Previous goal turn: progress, verified by current R54 root hashes and final receipt.
Sources: fixed V4.1.00 Runtime76800B and BOOT12288B, immutable SHA256 identities retained; not hardwareV4.1.60.
Use official REA/native route, existing r2 CLI for focused static evidence (native provider unavailable in prior matching session; no redundant setup). No target execution/emulation/network/hardware.

## Exact code scope
All ranges half-open, original width/order/branches/tails kept:
10C16..10C48 50B16ins;10C48..10CFE182B65ins;
111D2..112BE236B83ins;112BE..1135E160B55ins;
133FA..13474122B40ins;13AF0..13B5C108B44ins;196B0..19736134B49ins.
Total7functions/992B/352instructions. Public entries112BE and196B0 close existing registered-callback references; C prototypes carry raw register entries, not portable host ABI.
Shared helper1950C6B stays one existing private body via a strongGLOBAL/FUNC/HIDDEN alias in target_ble_services; existing15 bodies must remain exact. No duplicated helper.
No readonly data/table-content scope added. Only numeric original ROM/GP/RAM and deferred code-address references. No initialized payload/lookup/table contents.

## Behavioral contracts
112BE priority2,1,16,8,4, raw mask XOR single processed bit; none returns0. Preserve originaltask for bit8 ROM40058(originaltask,4,2).
196B0 prioritybit15,bit0,bit13,bit14; raw return and pre-call a0 from originalmaskXOR1, original ROM slots and1950C order retained.
10C16 returns first sentinel index0/1/2 or3;10C48 has unframed/framed tail paths and original42slot/3record scans.
111D2 preserves live reads,42x6 scan, original15378 calls and schedule/tail paths; downstream15378 remains unimplemented.
133FA includes side effect and scheduling: set byte0,9102(13156,0,300,0),force1; no pure predicate claim.
13AF0 preserves raw N+1 wrap, byte-length prefix, ROM4004C copy,133FA before9102(13CC8,0,10or100,Q). Schedulerzero returns0 withoutfree; nonzero tailsROM40068(Q); no inverted "success" guess.
Deferred15378 dispatcher and13156/13CC8 callback contents are unresolved, not replaced with stubs. Partial canonical15378 preview revealed broad dispatch targets and an unread branch-table dependency; not reconstructed this round.
Earlier106EC..109DC record-mutator candidates remain deferred. Historical104AE preview disclosure retained; all earlier protected/opaque exclusions unchanged.

## Verification and delivery
TDD: new full checker with RET-only seven-body RED in both C/C++; then faithful GREEN. Separate missing/present1950C alias RED/GREEN, retaining all15 old bodies in bothlanguages.
25object integration must preserve allold247physical/272names/25aliases/441RO/vector82/62/IRQ/MEPC; only target_ble_services raw container may change for alias. New254physical/280names,53public26hidden; finalUND/reloc counts measured.
Independent workers isolate contract and ELF/link/preservation questions; no shared-source edits.
Actual fixed destination integrity+newunitC/C+++platformC/C++, then exact manifest/readback,8backups, alloldsealed packages preserved.
Expected product310members/221C,H,PS1 inputs; added3native module files+R54manifest/verification evidence. Keep goal active and native_bin=false until physical boot/update evidence exists.

