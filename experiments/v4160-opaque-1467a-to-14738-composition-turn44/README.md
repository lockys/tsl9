# Conditional static wiring, 0x1467a–0x1473c

This is a conservative **contract**, not an implementation or a proof of actual composition semantic equivalence. It reads the six entire actual C files from turns 36, 37, 38, 39, 40, 42, the full reference BIN and four actual source files. Every file has its own hardcoded SHA-256 pin; no candidate, target, simulator or compiler is invoked, and there is no external linking. The bytes at the transfer instructions are checked against literal expectations and independently decoded, with image base 0x8000. Reachability, normal return and real callback behavior are not established.

## Ordered candidate semantics and seams

All words below are little endian; arithmetic is modulo 2^32. Each stage refers to the C candidate as written, not a claim that the BIN implements it. Frame is the stage's own memory input. For each seam the **entire returned memory and register file** are fresh unknown inputs, including x10, x9 and any frame bytes; they are not automatically copied from the preceding stage. A separately supplied and justified callback contract could constrain those fresh inputs, but none is asserted here. The following wiring is conditional on each call returning to its link and restoring sp. Inputs for subsequent stages are taken from that fresh post-call snapshot, never from stale candidate outputs.

1. `1467a`: if frame[38] is 8, v=(frame[45]<<8 | frame[44]) & 1023, otherwise v=1. w=LE32(frame+68); x13=0xfffc00ff, x14=w & x13, x15=(v<<8)|x14; store x15 at +68. Then `146a8` JAL x1 to `d4ea`, link `146ac`.
2. `146ac`: fresh x10=r and frame; x15=(r & 1023)<<18, x14=0xf003ffff, x10=(LE32(frame+68)&x14)|x15; store x10 at +68. `146c2` JAL x1 to `d472`, link `146c6`.
3. `146c6`: fresh x10=r and frame; x14=r<<30; store (LE32(+68)&0x3fffffff)|x14 at +68; x15=LE32(+72)&0xffffff80; x10=((r>>2)&127)|x15; store x10 at +72. `146e4` JAL x1 to `d322`, link `146e8`.
4. `146e8`: fresh x10=r and frame; x15=(r&3)<<28, x14=0xcfffffff, x10=(LE32(+68)&x14)|x15; store at +68. `146fc` JAL x1 to `d4e0`, link `14700`.
5. `14700`: fresh x10=r and frame; x15=(r&127)<<7, x14=0xffffc07f, x10=(LE32(+72)&x14)|x15; store at +72. `14716` JAL x1 to `1008a`, link `1471a`.
6. `1471a`: fresh x10=r, x9=s1, x2=sp and frame; x14=r<<14, x15=(LE32(+72)&0x3fff)|x14; store at +72, byte (r>>18) at +76; x13=29, x12=sp+48, x11=208, x10=s1. `14738` JAL x1 to `8a56`, link `1473c`. On its return, `1473c` C.J to `14098`. No successor semantics are claimed.

At each stage unchanged registers are unchanged only **within that candidate's modeled interval**, not across a call. Inputs must be valid ordinary nonvolatile accessible memory, with sufficient frame size (at least 77 bytes for the whole description), properly aligned nonwrapping target word addresses, and disjoint candidate result/state objects; no concurrent access, asynchronous interrupts or external mutations except those expressly represented by the unknown call snapshots. No faults or exceptional control transfers are assumed on the described conditional path. These are assumptions, not demonstrated facts. The `uint32_t *` candidates additionally require valid aligned ordinary uint32_t objects with compatible effective type; a byte array alone does not establish that C precondition. The model does not invoke C and does not resolve object representation or aliasing between stages.

## Reproduction

From this directory, using indexed `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe`:

```
python -B -m unittest -v
python -B -O -m unittest -v
python -B contract.py
```

Tests change all bits in each pinned transfer in memory, each full pinned file, and seam order, absence and alias assumptions. The CLI reads every input both before and after, including error paths, emits both hashes, and always exits 1 with global `passed: false`; `bounded_passed` only describes the static checks. The machine-readable stage/seam tables enforce exact ordering and explicit unknown post-call snapshots, not correctness of the unexecuted C.
