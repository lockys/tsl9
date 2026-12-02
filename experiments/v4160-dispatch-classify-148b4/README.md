# 0x148b4 single-iteration C event projection

The pinned 102-byte instruction window spans three continuations inside the
original dispatcher frame. `iteration.c` models one iteration after its
halfword load succeeds: it reports the load address, optional halfword store,
updated counters and continuation at 0x1488e. It takes the loaded halfword as
an input and therefore does not perform memory operations or model aliasing,
traps, input reachability, buffer capacity, or concurrency. This is not a
replacement function, CPU emulation, or evidence of device behavior.

With the values set at 0x1487e (threshold 2047, masks 0x1000 and 0x2000),
the low class is tested first, then mask 0x1000, then mask 0x2000; only the
first matching class stores a halfword. The relevant class counter is
incremented and truncated to eight bits; the iteration index is also
truncated before the branch back. Address arithmetic wraps modulo 2^32.
These are local instruction-derived hypotheses, not a product-level label.

`test_iteration.py` pins the original BIN and instruction bytes, builds the
projection with MSVC in C11 and C++17, and compares all 65,536 halfword
values for one correlated register configuration plus 4,096 varied register
cases against a separately written arithmetic oracle. The same cases also
execute `instruction_projection.py`, a restricted decoder of the pinned BIN
instructions (some compressed instructions are exact matched), and compare its
events with the oracle. Four C source mutants (threshold, mask, address and
counter) must be detected. `test_instruction_projection.py` additionally checks
an altered valid instruction, unsupported opcodes and truncation. These models
may still share an error; successful synthetic halfword accesses are assumed,
other registers and the subsequent loop guard are omitted, and no hardware or
full CPU behavior is established. `test_prior_decoder_composition.py` also
compares the continuous decoder against two earlier independently structured
fragment decoders across all 65,536 halfword values and a valid instruction
mutation. Those decoders share the successful-access abstraction and can share
implementation errors; this is not hardware validation. Composition requires
the original classifier tail because the earlier decoder does not track a3.
`test_shared_loop.py` stitches the decoded gate and iteration over synthetic
shared byte memory: length 512/513 reaches the gate exit after 255 iterations,
while length 514 is still running after the 257-iteration cap; a separate case
shows a store changing the next source read. `prefix_projection.py` decodes
0x1486a–0x1488e and explicitly injects s2 after the indirect provider call;
all 65,536 low-halfword inputs are checked when that value is preserved.
A changed injected return can change the bound and exit immediately.
`three_call_projection.py` additionally decodes 0x14848–0x1486a and uses
injected callbacks for all three indirect calls; tests cover reloading the
pointer, s2/s3 changes and a hypothetical destination/pointer-slot alias.
`test_calls_loop_composition.py` connects those calls to the gate and loop
using the same synthetic memory. One hypothetical zero-fill demonstrates that
a provider write can overwrite aliased source data before the loop reads it;
another injected return changes the gate. These are not claims about an actual
provider or reachable stack addresses. The callbacks do not execute the
provider: normal return and stable sp and s0 are assumed for the composition,
and other register effects, prior instructions, alignment, faults, interrupts
and real reachability are not modeled.
`value_dispatch_14800.py` decodes the immediately preceding post-call selector:
0, 0x1000 and 0x2000 take separate paths, while other halfwords branch to
0x14848. Its exhaustive test covers all 65,536 values and composes selected
cases with the existing call/loop projection. `header_gate_147e4.py` adds the
preceding two-byte header gate and both direct-call boundaries; tests enumerate
all 65,536 header byte pairs and inject changes before the later selector.
Entry a5 represents an earlier load, and call effects and six tracked returned
registers are explicitly injected, not inferred. Other registers are unknown;
the returned mapping is not a complete CPU state. `route_gate_14486.py`
decodes the earlier command check: local a1 must be 192 and local s2 must
not be 1 to reach the 0x147e4 gate, passing the just-loaded first byte in a5.
Its tests enumerate 65,536 low-halfword command values and four s2 values,
and connect selected cases through both direct calls, the selector, and the
indirect calls over shared synthetic memory. The model starts locally at
0x14486, not function entry; local registers are injected, not proven to be
unchanged original arguments. Normal returns, successful memory accesses and
continuation frame validity are assumptions, not evidence of the callees'
real effects, alignment, or reachability.
`header_route_projection.c` composes the local command check and two-byte
header gate as C with injected byte-read and two direct-call callbacks. The
callbacks may alter the tracked registers and synthetic memory; the second call
sees the state returned by the first. `test_header_route_c.py` compares the C11
and C++17 builds against the pinned local instruction decoders for every pair
of header bytes, selected command/length and address-wrap cases, modified
post-call state, and five mutants. The six tracked registers are not a full CPU
state; callback behavior, successful accesses, stable execution, and local
entry values are assumptions, not evidence of the actual providers or device.

`special_selector_projection.py` decodes 0x14812–0x14848, and
`special_selector_projection.c` projects the three non-default cases. For
selector 0, 0x1000, or 0x2000, respectively, the first direct call at
0x12a6e receives a0=0, 1, or 2; two subsequent calls at 0x12aa0 receive
the other two values in ascending order. After the third return the original
instructions set a2=1 and a1=188, then jump to 0x1411a. The final a0 is the
third callback's return, not necessarily the last argument. The test pins
original BIN bytes, decodes each branch and call, compares C11/C++17 with
injected a0/a1/a2 changes across 1,024 correlated register tuples per case,
checks all selector halfwords, and detects four C mutants plus instruction
mutation/truncation. Other registers and callback memory effects are not
tracked; normal calls are assumed, and these are not firmware ABI, provider
semantics, or device-reachability evidence. The separate
`route_selector_composition.c` still stops at these three case boundaries;
this special-case projection is not yet composed into it.

`all_selector_projection.c` joins all four selector paths at the later local
boundary, with a single halfword read before dispatch. It passes that loaded
value to the default-path projection, avoiding a second observable read. The
special callbacks receive explicitly injected a0/a1/a2 state; on the default
path that register structure remains an input snapshot, not the final CPU
state. `test_all_selector_projection.py` compares C11/C++17 against the pinned
local decoders on each special branch and selected default, alias, callback and
loop-cap cases. Three independently compiled mutants test wrong selection,
wrong address, and an extra read. This does not connect the header callbacks to
a2: that register is not tracked in the earlier header model, so this is not a
complete route-to-tail projection or an actual provider/firmware ABI proof.

`route_all_selector.c` is a separate expanded diagnostic interface joining the
local route/header to all four selector paths. Both direct callbacks explicitly
return a2 as well as the six previously tracked registers; the second returned
state supplies the selector input. The header snapshot remains separate from
special-path returned a0/a1/a2, while default-path registers are still only an
input snapshot. `header_gate_147e4.py` can optionally track a2 without changing
its earlier six-register callback contract. C11/C++17 tests compare pinned
instruction decoders on early exits, all selector paths, callback changes to
registers and selector memory, and three wiring mutants; they also reject a
callback that omits a2. The event comparisons are partitioned among callback
classes, not a complete CPU event timeline. These are local synthetic models:
callbacks and accesses must succeed, indirect-call s0/sp remain stable, and
other registers, real providers, interrupts and reachability are not proven.

`route_selector_composition.c` joins the local command/header route to the
selector and default-path classification loop, using the state returned by the
second direct callback rather than the pre-call values. Its `after_header`
output is only a boundary snapshot, not final register state. The C11/C++17
composition test compares selected branch and shared-memory paths with pinned
instruction decoders, including direct-call register/memory changes, provider
writes aliasing the source, and four independently compiled wiring mutants.
Only the default selector path is followed; successful synthetic accesses,
normal callback returns, stable indirect-call `s0`/`sp`, and a finite loop cap
are assumptions, not device, reachability, or full firmware ABI evidence.

`selector_provider_projection.c` connects the value selector, three injected
provider boundaries, and `loop_projection.c`. Each indirect target is read
again from the synthetic memory at the current `s3+72`; callbacks can alter
that memory and return new `s2`/`s3` values. The C11/C++17 test checks all
65,536 selector values, selected shared-memory traces, wraparound, provider
changes, iteration caps, and four independently compiled mutants against the
local decoders. This assumes stable `s0` and `sp`, normal callbacks, and
successful ordinary memory accesses; it neither executes the real providers nor
proves their behavior, device reachability, alignment safety, or firmware ABI.

`loop_projection.c` implements the initialized classification loop as a host C
projection with caller-supplied halfword memory callbacks, preserving their
read/write order and byte-level alias effects when the callbacks do so. Its cap
limits synthetic iterations; it is not a firmware ABI or trap model.
`test_loop_c_projection.py` builds C11 and C++17 variants and compares them
against the gate/iteration decoder and shared-memory model, including exact-cap
exit, counter wrap, 96 deterministic varied layouts and bounds, modular address
wrap, partial-byte source/destination overlap, all three class-counter wraps,
and seven source mutants. The 96 generated combinations are deterministic
and correlated, not an exhaustive Cartesian product. The callback
contract requires successful accesses; it does not establish alignment, MMIO,
interrupt behavior, provider effects, actual reachability, or real buffer size.

The test does not assemble or validate the `.inc` sources. The test uses this machine's
Visual Studio BuildTools `vcvars64.bat`; other environments need an equivalent
host compiler. `vswhere.exe` warnings from that batch setup were emitted here
but compilation and all tests succeeded.

```text
python -B experiments/v4160-dispatch-classify-148b4/test_special_selector.py
python -OB experiments/v4160-dispatch-classify-148b4/test_special_selector.py
python -B experiments/v4160-dispatch-classify-148b4/test_route_selector_composition.py
python -OB experiments/v4160-dispatch-classify-148b4/test_route_selector_composition.py
python -B experiments/v4160-dispatch-classify-148b4/test_selector_provider_c.py
python -OB experiments/v4160-dispatch-classify-148b4/test_selector_provider_c.py
python -B experiments/v4160-dispatch-classify-148b4/test_header_route_c.py
python -OB experiments/v4160-dispatch-classify-148b4/test_header_route_c.py
python -B experiments/v4160-dispatch-classify-148b4/test_loop_c_projection.py
python -OB experiments/v4160-dispatch-classify-148b4/test_loop_c_projection.py
python -B experiments/v4160-dispatch-classify-148b4/test_route_gate_14486.py
python -OB experiments/v4160-dispatch-classify-148b4/test_route_gate_14486.py
python -B experiments/v4160-dispatch-classify-148b4/test_header_gate_147e4.py
python -OB experiments/v4160-dispatch-classify-148b4/test_header_gate_147e4.py
python -B experiments/v4160-dispatch-classify-148b4/test_value_dispatch_14800.py
python -OB experiments/v4160-dispatch-classify-148b4/test_value_dispatch_14800.py
python -B experiments/v4160-dispatch-classify-148b4/test_calls_loop_composition.py
python -OB experiments/v4160-dispatch-classify-148b4/test_calls_loop_composition.py
python -B experiments/v4160-dispatch-classify-148b4/test_three_call_projection.py
python -OB experiments/v4160-dispatch-classify-148b4/test_three_call_projection.py
python -B experiments/v4160-dispatch-classify-148b4/test_prefix_projection.py
python -OB experiments/v4160-dispatch-classify-148b4/test_prefix_projection.py
python -B experiments/v4160-dispatch-classify-148b4/test_shared_loop.py
python -OB experiments/v4160-dispatch-classify-148b4/test_shared_loop.py
python -B experiments/v4160-dispatch-classify-148b4/test_prior_decoder_composition.py
python -OB experiments/v4160-dispatch-classify-148b4/test_prior_decoder_composition.py
python -B experiments/v4160-dispatch-classify-148b4/test_instruction_projection.py
python -OB experiments/v4160-dispatch-classify-148b4/test_instruction_projection.py
python -B experiments/v4160-dispatch-classify-148b4/test_iteration.py
python -OB experiments/v4160-dispatch-classify-148b4/test_iteration.py
```
