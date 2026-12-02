# Original registration-data gap assessment

Do not integrate new callback-record providers this round. Two private12B
observed windows can describe missing source content, but the original resident's
record extent/read domain and callback ABI are not closed. Both canonicals and
all23 UND remain unchanged. This scope produces evidence only, not native data.

The actual source baseline is `finite-data-extension-190bd08439fa480cbb4400235344099e`,
receipt SHA256 `19d64ea10cafb390d859689c234a87d02fc8efb58ea27664f52ef7a7ffec2b45`.
Both C/C++ actual objects have651 nonempty allocations (650 non-RAM),8,107 RELA,
23 UND and identical bytes. The independently sealed native-image report refers
to this same stage and identifies31 unrepresented intervals totalling2,074B.

| Original window | Actual Runtime use | What is known |
|---|---|---|
|19DE0..19DEC,12B|887A/887E computes a2=19DE0; a1=0;8884 calls nominal401A4.|Words `[8B90,0,85C8]`; one canonical HI and own LOW_I; no local record dereference or12B bound.|
|19DFC..19E08,12B|8FBC/8FC0 computes a3=19DFC; a0=GP,a1=4,a2=16;8FCC calls nominal40130.|Words `[0,888C,0]`; one canonical HI and own LOW_I; neither4 nor16 proves12B callback-record extent.|

The materialization-to-call paths are fully covered by the recorded raw fields
and actual witness bytes. They prove pointer arguments, not resident field loads,
retention/copy behavior, return rules or execution context. Saved-register slot
base assumptions remain conditional. Prior SDK layouts are only hypotheses;
this review reuses the sealed registration/frontier context without upgrading
candidate headers or matching numeric addresses to an original ABI proof.

19E00 is specifically original little-endian `8C 88 00 00`. Its numeric value
matches the real captured entry at888C. Current witness LOAD padding supplies
`00 00 00 00` instead: two bytes differ. At19DE0/19DE8, four nonzero source bytes
across the two other words similarly differ from current loader zeros. Zero
padding is not reconstructed record data, even though these ranges are inside
a file-backed LOAD.

The three original words have real existing section-relative private identities:

- 8B90: `__tsl9v4160_residual_code_8b90`,242B captured code storage.
- 85C8: `__tsl9v4160_residual_code_85c8`,76B captured code storage.
- 888C: `__tsl9v4160_gatt_code_888c`,458B captured code storage.

Each identity is actual GLOBAL NOTYPE,size0 in real AX PROGBITS, not ABS and not
a callable signature. The complete captured body in each numeric witness matches
the fixed original ID2966 source. An aligned-word scan finds these three words
at19DE0,19DE8 and19E00 respectively; it is not an arbitrary alias analysis or
proof that a resident actually dereferences them.

A possible future representation is a private RO OBJECT12 per selected window,
with two explicit zero words where observed and three total R_RISCV_32 expressions
to those true code-address labels. RV32 pointer width, exact section layout and
actual relocation counters would need fresh compiler/link checks; no such C
module/object was generated or tested here. Untyped address labels can be used
without inventing function prototypes. An integer ABS address, a canonical alias
or a raw pointer with an unstated relocation policy would not supply this proof.
Even a correctly emitted private object would preserve selected source bytes,
not establish original full-record extent or reduce canonical UND obligations.

19DF9..19DFC is three source zeros after the already admitted13B AD payload.
It is excluded from both candidate windows. There is no demonstrated local
reader, original padding semantics or inertness proof for these three bytes.
Do not extend AD13 or prepend them to a supposed whole callback record.

The known reset copy uses source1AB60..1ABE0 and destination20004000..20004080,
separate from both record windows. The actual128B initializer and the pinned
reset evidence agree. That does not exclude other resident/IRQ copies, writes,
aliases, flash mutation or lifetime changes. No immutable live RAM record is
substituted for the original direct flash-address arguments.

`check-data.py` rechecks original source/receipt/reader/image pins, both actual
ELFs and LOAD bytes, unique HI/LOW references, private target identities,13 raw
caller instructions and six raw mutation fixtures. The candidate12B windows
are conditional snapshots, not a minimum/maximum Runtime-proved object domain.
The main decision is to retain the evidence and defer integration while better
reachable-code implementations are captured elsewhere.

Replay from any directory:

```powershell
python -X utf8 -B path/to/gatt-data/check-data.py --check
```

Replay is read only. No producer, compiler, linker, target, emulator, network,
hardware, D/native mutation, provider, BIN or OTA-ready result is involved.
