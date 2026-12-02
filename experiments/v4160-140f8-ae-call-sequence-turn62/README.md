# AE zero-return successor: static call events

New work follows `v4160-140dc-ad-ae-prefix-turn61`, which stops at 0x140f8, and the entry/register evidence in `v4160-14062-entry-dataflow-turn57` and `v4160-14056-register-contract-turn56`; `tsl9-ota-ae-source` already contains assembly integration, not this event contract. The candidate is not integrated.

Reference file `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, offset zero mapped to 0x8000, length 76800, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Raw-field decode:

| PC | instruction | effect / destination |
|---|---|---|
|140f8|auipc a0,0|a0=140f8|
|140fc|addi a0,a0,-368|a0=13f88|
|14100|jal ra,90b0|resume 14104|
|14104|jal ra,81aa|resume 14108|
|14108|c.beqz a0,14114|zero skips both following calls|
|1410a|c.li a0,0| |
|1410c|jal ra,9ef0|resume 14110|
|14110|jal ra,e20c|resume 14114|
|14114|c.li a2,1| |
|14116|addi a1,zero,174| |
|1411a|c.mv a0,s1|full 32 bits|
|1411c|jal ra,13f66|resume 14120|
|14120|c.j 14098|outside interval|

Entry assumes AE path and 0x92f2 returned zero (a0=0 at 140f8). Other caller-saved registers are unknown after that call. Under the assumed RV32 calling convention, returning external callees preserve s1 and sp; otherwise no claim. s1 originates in entry a0 at 14066, not the saved old s1 at frame+180: the prologue at 14056 subtracts 192 from entry sp and saves old s0/s1/s2/ra/s3 at +184/+180/+176/+188/+172. This provenance is conditional on that entry path, valid stack, preserved callee-saved registers and no interfering writes; it is prior experimental evidence, not revalidated here. No stack access occurs within this interval. Other register, memory, callee effects and exceptions are unknown; the event fields denote known arguments only, not zeroed machine registers.

`state.phase` starts at 0 with full uint32 `s1`. Calls to `next` report events sequentially without executing external functions. After reporting 81aa, supply its full a0 return on phase 2; the other external returns are not used for control and no values are assumed. Zero selects 13f66 directly, nonzero selects 9ef0 then e20c then 13f66. `resume` is the architectural link PC, not a guarantee of return. After phase 5 the zero target is a sentinel, not a machine event; successor 14098 is not modeled. Valid state pointer, sequential phase usage and returning calls are assumptions. C event values for unknown arguments are placeholders distinguished by `known=0`. This is a narrower static contract, not C or machine equivalence.

`verify.py` independently pins the BIN, decodes every instruction field and exact PC-relative destination, then directly mutates each instruction in memory and invokes the decoder, bypassing identity. Candidate is guarded by exact SHA-256 content (stronger than a token-only structural guard but not a C semantic proof); LF/CRLF C translation-phase line splices are rejected before content checks. Snapshots cover all experiment inputs and are emitted before/after failures too, but are not atomic. Global `passed` is always false and CLI exits 1; `local_checks_passed` concerns only these static checks. No compiler, C execution, target/ISA simulator or hardware is used.

Run indexed Python with `-B` and `-OB` on `test_verify.py`; tests exit 0. Run `verify.py` in either mode for the fail-closed JSON receipt (exit 1).
