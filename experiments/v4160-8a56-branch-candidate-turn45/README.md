# 8a56–8a5e semantic branch candidate

This is a pure ISO C semantic candidate, not eventual machine branch code. It returns a5=1039 and TAKEN exactly when unsigned a3 > 1039; otherwise FALLTHROUGH. Both operands are converted to uintmax_t before comparison, avoiding integer-promotion surprises. CHAR_BIT must be 8 and uint32_t must exist. No call, branch target, other registers, memory or hidden state are modeled.

`probe.py` reads the actual pinned reference BIN (assumed image base 0x8000) and formal source, decodes the two instructions directly, and checks the exact formal source node and candidate structure. It re-reads and checks both complete pinned files even on validation or argument errors. It deliberately reports `passed: false` and exits 1 for all CLI arguments: static evidence does not establish compiled code equivalence. In particular the source relocation and its eventual emitted branch are distinct from this semantic C candidate. No compiler, C execution, target simulation or hardware is used.

`test_probe.py` tests every bit mutation of the actual eight bytes, direct source/candidate mutations, error-path snapshots and CLI behavior. Run it using the indexed Python in normal and optimized modes, with `-B`.
