# R20 independently derived expected facts — frozen before candidate comparison

Derived from the pinned canonical raw RV32+C listing and the original bytes, before opening R20 author reports. These are static observations and explicitly bounded equations, not a firmware implementation or execution result.

## F01 — input width and call order at 0x17048

`x = u32(entry a0)` and `y = u32(entry a1)` are retained in s0/s1. If x is nonzero, getter 0x81AA must return nonzero before any state store; that getter loads the byte at gp+175. Zero x bypasses that gate. At 0x17056, `state_byte = x & 255` is stored at gp+364. Then 0x16F4A runs. If y is nonzero, 0x9770 receives the original full x, not the narrowed byte. 0x9770 maps zero to 2 and nonzero to 250 before tail-calling 0x9432; no physical feedback effect is established here.

The post-feedback branch at 0x17066 also tests full x. Therefore x=0x100 can store zero, cause the getter-gated inner 0x16F4A to return immediately, select the nonzero 250 feedback argument, and take the nonzero outer timer path. Actual A1 entry 0x14704..0x1470E applies SNEZ to its payload byte and explicitly sets a1=1, so that caller supplies only x=0 or 1. Do not generalize its Boolean ABI to the whole 0x17048 function.

For nonzero x after the gate, n=`config[7]&7`; n=0 returns, otherwise ROM slot +88 receives `(u8(task_id),2,n*960000)` as a tail call. For zero x, ROM slot +92 receives `(u8(task_id),2)`, then a fresh slot/task-id load supplies `(u8(task_id),1)`. Next 0x9102 receives `(0x13B5C,0,20,0)`, then 0x1049A is tail-called with a0=0. The ROM providers may have effects; their absence prevents closing semantics merely because all local assembly exists.

## F02 — 0x16F4A eligibility and unsigned arithmetic

The getter 0x843A loads the entire byte at gp+364. A zero byte returns before configuration reads or ROM +56. On a nonzero byte, the first configuration mode read is `config[3]&15`. If it is 15, call 0x8214(1). Only if that returns nonzero must both `config[8]&16` and getter 0x9EDC be nonzero; otherwise return. If 0x8214(1) is zero, the special mode proceeds without those two requirements. 0x8214(1) itself returns `(config[4]&8)==0 && u8(mem[gp+194])<3`; 0x9EDC loads gp+180.

After that gate the mode is reloaded, `m=config[3]&15`, with 15 normalized to 1. ROM slot +56 is called exactly once on this accepted local path, even when the later random-enable bit is zero. Let unsigned R be its return. The observed REMU/base alternatives are:

| Normalized mode | Base B | Modulus M |
|---|---:|---:|
| 0 or 1 | 2000 | 1001 |
| 2 | 3000 | 2001 |
| 3..14 | 5000*(m-2) | 5001 |

After the call, config pointer and config[4] are reloaded; `q=config[4]&1`. The first ROM +88 argument tuple is `(u8(task_id),1,floor(((B + (q ? R%M : 0))*1000)/625))`. MUL is RV32 low-word and DIVU/REMU are unsigned; the finite native mode range bounds the numerator below 2^32. The later call reloads ROM +88 and task-id and tail-calls `(u8(task_id),4,80)`. Do not treat task-id/config reads separated by external calls as one immutable snapshot.

## F03 — event handler 0x170E2

Entry a0 is not used by the bounded handler; full a1 is saved as E. Priority is bit 0, else bit 1, else bit 2. At most one local branch is handled per call.

* E&1: call 0x16F4A first; derive v=`config[8]&15`; when `config[3]&15==15` and 0x8294()==1, cap v at 3; call 0xA212(v); return E XOR 1.
* Else E&2: if config[4]&16 is zero, call 0x17048(0,1). If it is nonzero, call 0xAB12 and call 0x17048(0,1) only on its zero result. Return E XOR 2 in both cases.
* Else E&4: call 0x13B5C(0); return E XOR 4.
* No bits 0..2: return zero, even if other bits were present.

Handled branches preserve the other E bits; unhandled-only E does not pass through unchanged. Native 0x17024 separately calls ROM +80 with `(u8(task_id),1)` only when getter 0x843A is nonzero.

## F04 — state, initialization, serialization, shared configuration

Startup at 0x183FE..0x18402 establishes gp=0x20004000. State is the byte 0x2000416C; task-id is the byte 0x2000416D. 0x17176 initializes one byte using ROM +72, registers callback 0x170E2 through ROM +128, and narrows its returned a0 using SB at 0x1719A. Timer sites use LBU, so task-id is passed as 0..255; neither the provider's original return width nor a task count beyond that byte is proved. Optional initialization path config[6]&1 calls 0x17048(1,0).

0x132BE calls getter 0x843A; 0x132C2 stores the whole returned byte at sp+39. Other getters are shifted/ORed into that byte subsequently, without masking this initial getter to bit 0. The local 76-byte payload begins at sp+20, making this payload offset 19. This is a stored software state observation, not proof of an alert suppressor or physical do-not-disturb behavior.

Configuration is reached through the pointer at gp+84. Calls at 0x14148 and 0x1415A pass ROM +76 arguments `(config,input+24,16)` and `(config+96,input+59,16)`. A memcpy-like interpretation implies alias writes to fields used above, but provider semantics remain inferred. Definite direct stores at 0x152F8 replace config[4] bit 3 with `(entry a0&1)<<3`; 0x14A30 clears that same bit. That bit also gates 0x8214; config[4] bit 4 separately gates event bit 1. These fields are not isolated independent flags.

## F05 — required unknowns and evidence limits

ROM +56, +72, +76, +80, +88, +92, +128 are function-pointer slots; this raw payload does not establish their bodies or complete scheduler semantics. Selected local callees are not automatically an end-to-end closed behavior. No original instructions were executed or emulated, no hardware was connected, and no physical effect was observed. An APK label such as A1/勿擾 or do-not-disturb can be correlated to this caller only with separately sourced APK evidence; the label cannot prove what alerts are disabled.
