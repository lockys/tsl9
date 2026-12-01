# C0 FILTER multi-ID bank builder (0x14848) — readable, named C

The explicit-ID-list branch of the C0 FILTER path (`C0 FF FF <id list>`,
HARDWARE-LOG-PROTOCOL.md). s0 = record, s1 = handle, s2 = payload length. Bins the CAN-ID list
into three receive filter banks and commits them.

```
count = (len-2)/2;                        // 16-bit IDs after the FF FF prefix (rec[2],rec[4],...)
for (i = 1..count) {
    id = LE16(rec[2*i]);
    if      (id <= 0x7FF)  bank0[n0++] = id;   // standard 11-bit IDs  (stack sp+48)
    else if (id & 0x1000)  bank1[n1++] = id;   // (stack sp+24)
    else if (id & 0x2000)  bank2[n2++] = id;   // (stack sp+36)
    // else ignored
}
commit_12abe(0, bank0, 112); commit_12abe(1, bank1, 12); commit_12abe(2, bank2, 12);
notify_13f66(s1, 188, 1);
```
The three banks are zeroed first via provider slot +72 (memset) before the loop fills them.

## Verification
`test.py` drives the real instructions in `rv.py` from `0x14848` with an ID list in the record,
the 3 stack banks pre-zeroed, provider+72/`0x12ABE`/`0x13F66` as boundaries. 6,000 cases over
random ID lists (mix of all four bins) assert: the commit sequence `12ABE(0,sp+48,112)`,
`(1,sp+24,12)`, `(2,sp+36,12)`, the `notify_13f66(s1,188,1)`, and that each ID landed in the
correct bank at the correct halfword slot. All pass. Compiles under
`experiments/compile_check_readable.py`.

Raw Tesla CAN IDs are filtered/forwarded, not decoded, here. Offline static analysis only.
