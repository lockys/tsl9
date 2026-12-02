# R20 native core: A1 leaf to 17048 and selected dependencies

This is local static evidence for the fixed 76,800-byte Runtime, SHA-256
`32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`,
RV32+C, base `0x8000`. It does not establish a physical AP/do-not-disturb
effect, driver-alert behavior, hardware identity, ROM implementation, real
timing, successful cancellation, or vehicle response. No target code was
executed or emulated. No network, hardware, flashing, private external
processing, model changes, or executable vehicle-control implementation was
used.

## Coverage and evidence

The fresh bounded coverage is **16 complete selected function bodies**
(482 instruction records), **one caller window** (5 records), and **one
initializer window** (14 records): 501 distinct instruction VAs altogether.
The complete bodies are:

- Core: `16F4A..17024`, `17024..17048`, `17048..170E2`,
  `170E2..17176`, `17176..171C2` (exclusive ends).
- Helpers: `81AA..81B0`, `843A..8440`, `1049A..104AE`,
  `9770..977C`, `908E..9102`, `9102..922E`, `9432..94CC`,
  `8214..823E`, `8294..829E`, `9EDC..9EE2`, `AB12..AB1C`.
- Windows: A1 leaf `14704..14716`; GP setup/initializer copy
  `183FE..18432`. These are not counted as complete enclosing functions.

[evidence-core.json](evidence-core.json),
[evidence-helpers.json](evidence-helpers.json), and
[evidence-windows.json](evidence-windows.json) retain every selected VA,
file offset, raw instruction bytes, size and opcode, plus the exact read-only
r2 command. Each record matches both the fixed canonical listing and a fresh
r2 decode. Immediate direct-branch targets are independently decoded from
instruction bytes and compared as well. A four-byte initializer data slice
is separate from instruction coverage.

[contracts.json](contracts.json) records ten principal contracts and the
supporting memory aliases. [callgraph.json](callgraph.json) records 23 direct
edges, 15 indirect ROM call-site conventions and explicit unexpanded
frontiers. These are selected bodies, **not dependency closure or whole
feature reconstruction**. `A212`, `13B5C`, `93EE`, `9388`, and the code behind
the raw ROM slots remain frontiers of this subtask. The root caller census
adds other caller windows separately; those are not included in these counts.

## What the A1 leaf passes

At `14704`, the leaf loads one unsigned byte through `s0`, sets feedback
argument `a1=1`, normalizes the loaded byte with `snez`, and calls `17048`
at `1470E`. This leaf therefore supplies only `0` or `1`. The enclosing
selector/authentication/dispatch chain is outside this five-record window.

`17048` itself is broader than a boolean contract. It retains the original
32-bit `a0` in `s0`, tests that full word, and stores only its low byte at
gp364 (`0x2000416C`). Raw nonzero first requires `81AA()` (gp175 at
`0x200040AF`) to be nonzero. Raw zero bypasses that admission read.
For example, admitted raw `0x100` stores enable byte zero, makes `16F4A`
return on that zero, but still takes the full-word nonzero feedback/event2
branch. That edge case is not produced by the normalized A1 leaf.

## Enable/disable ordering and raw event conventions

For every admitted call, `17048` stores the byte, calls `16F4A`, and then,
when the feedback word is nonzero, calls `9770` with the full original
enable word. Only then does it choose its full-word enable/disable branch.

For raw nonzero, it reloads the live config pointer and reads cfg7 low3.
Values1..7 tail-call the pointer loaded from `0x40058` (ROM base+88), with
`(a0=taskbyte, a1=2, a2=(cfg7&7)*960000)`. Zero makes no event2 request.

For raw zero the order is:

1. ROM+92 with `(taskbyte,2)`.
2. ROM+92 with a freshly read `(taskbyte,1)`.
3. `9102(callback13B5C,flag0,delay20,opaque0)`; return ignored.
4. Tail `1049A`, which clears byte `0x2000BFB4` and tails
   `908E(callback1049A)`.

There is no event4 cancellation in this body and no clearing of BF0C,
gp187 or direct-request BF34. That is a bounded statement about its stores
and calls, not a guarantee that pending work or output has stopped.

## Interval helper and live aliases

`16F4A` first reads the unsigned enable byte through `843A`; zero returns.
If its first live cfg3 low4 read is15, it additionally requires
`8214(1)==0`, or both cfg8 bit4 and `9EDC()!=0`. `8214(1)` itself requires
cfg4 bit3 clear and reads `gp194<3`; `9EDC` reads unsigned gp180.

It then reloads the config pointer and cfg3 low4. This second result15 is
replaced with1. Calling the two reads one immutable setting snapshot would
lose a real native load distinction. Let this selected value be `n`:

| n | base | unsigned remainder from raw ROM+56 return q |
|---|---:|---|
| 0 or1 | 2000 | q mod1001 |
| 2 | 3000 | q mod2001 |
| 3..14 | (n−2)×5000 | q mod5001 |

The ROM+56 call occurs even when the later live cfg4 bit0 is clear. That bit
controls whether the remainder is added. The body calls ROM+88 with
`(taskbyte,1,floor(duration*1000/625))`, ignores its return, then tail-calls
ROM+88 with a reloaded `(taskbyte,4,80)`. The bounded maximum duration is
65000 and converted value104000; the interval multiply does not overflow
RV32 in this domain. ROM+56 randomness and the delay units are unproven.

The GP setup window sets gp to `0x20004000`. Its initial-data copy includes
the word at VA `0x1A834`, raw `98c20020`, initializing gp84 to
`0x2000C298`. The runtime code repeatedly loads the pointer at gp84 rather
than preserving an immutable config snapshot. Neither its current RAM
value nor concurrent updates were observed. gp364 enable, cfg6 bit0 boot
setting, gp365 task byte and the observation byte at `0x2000BEE0` are
distinct locations; the core does not persist its enable byte.

## Task mask priority and initialization

`170E2` uses full-width incoming `a1` as the event mask; incoming `a0`
does not influence selection. It handles one branch per invocation:

| Priority | Selected bit | Calls and native condition | Return |
|---|---:|---|---|
| 1 | 1 | `16F4A`, then `A212(cfg8&15)`; cap to3 only for cfg3 low4=15 and mode byte=1 | original mask XOR1 |
| 2 | 2 | `17048(0,1)` unless cfg4 bit4 and `AB12()!=0`; skipped disable still consumes bit2 | original mask XOR2 |
| 3 | 4 | `13B5C(0)` | original mask XOR4 |
| 4 | none | no selected callback | 0 |

Mask7 therefore handles bit1 and returns6. Mask8 alone returns0; mask9
handles bit1 and returns8. An external scheduler deciding whether to call
again is not established by these returns. The bit1 branch does not
independently gate `A212` on enable: `16F4A` can return early while `A212`
still executes. This subtask does not decode the A212 consumer chain.

`17176` calls ROM+72 with `(&gp364,0,1)`, then ROM+128 with explicitly set
`a0=callback170E2`. The former resembles byte initialization but its
implementation is unavailable. The latter raw return is truncated into
gp365 without checking a status convention. If the subsequently loaded
cfg6 bit0 is set, initialization tails `17048(1,0)` and still encounters
the gp175 admission condition. No successful ROM registration is observed.

## Callback wrappers, feedback and return boundaries

`908E` and `9102` operate on 15 native slots at `0x2000BE08`, stride12:
byte+0 scheduling flag, word+4 callback pointer, word+8 opaque value.
They identify free slots by callback==0. `908E` takes the first callback
match, optionally calls ROM+104 on its nonzero opaque value, clears the
callback and opaque words, and tails ROM+92 with a slot bitmask. No match
returns literal1. The scheduling-mode byte is not cleared there.

`9102` converts delayed requests using low32(delay×1000), then unsigned
division by625. Thus the core's delay20 becomes raw32 if a slot is
selected. For flag0 it calls ROM+88 and returns whether the raw return
equals zero. Table exhaustion also returns1. The caller `17048` ignores
that result. Full nonzero flag uses a distinct ROM+556 tail path; flag
storage itself is only low8. Zero-delay immediate post has its own first
free-slot path through ROM+80. No ROM success/error or timer unit can be
inferred reliably from the wrapper's mixed returns.

`9770` chooses `9432(250)` for a full nonzero argument and `9432(2)` for
zero. The selected `9432` body obtains a pointer through `93EE`. A zero
return exits directly; pattern writes and the `9388` tail both require a
nonzero returned pointer. That path writes native halfword patterns,
stores the pointer at `0x2000BECC`, and tails `9388`. Selector2 makes two
triplets `(3000,40,80)` followed by a zero
terminator; selector250 makes `(3000,250,0,0)`. The meanings and units of
those patterns, allocator details, downstream output and audibility are
outside this subtask. A feedback call is not proof of any driver alert.

## Recheck

[audit.py](audit.py) is a read-only auditor, not a firmware emulator. It
only invokes the pinned local r2 with `-N -q -n -a riscv -b32 -m0x8000`
and bounded `pDj`; it never opens write/debug/emulation mode. It guards
the BIN, canonical listing, r2 executable and Python executable before and
after, compares all bytes/size/opcode, independently decodes immediate
targets, validates complete-body conditional destinations, regenerates
the callgraph and checks contract anchors. r2 dependent DLLs are not
individually hashed.

From the workspace root:

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -B 'apk-analysis/tsl9-function-hardware/twentieth-round/native-core/audit.py' --verify
```

The command writes nothing and emits one JSON verification object to
stdout. The separately saved [verification.json](verification.json)
records the fresh recheck. Earlier R6 AP notes were leads only; native
claims here use this round's fixed-input fresh evidence.
