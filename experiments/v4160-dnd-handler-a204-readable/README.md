# DND (免打擾) complete handler 0xA204 — readable, named C (consolidated)

Consolidated, readable/named reconstruction of the whole TSL9 **免打擾 (Do Not Disturb)**
handler `0xA204`, goal "完全可讀化". It unifies the separately-verified slices plus the gate
head and count/decrement path into one named function.

## Structure
```
dnd_handler_a204(raw):
  if (gate[gp+172]) {                 // immediate-dispatch gate (0xA208)
      if (!raw) return; if (!query_8202()) return; tail dispatch_d05c(3,1,0);
  }
  if (!raw) {                          // decrement path (0xA2A8)
      if (!count[gp+179]) return; count--; if (count) return;
      value[gp+178] ^= 1; goto select;
  }
  if (count[gp+179]) return;           // (0xA22C)
  count[gp+179] = raw;
  branch[gp+180] = {0:0,1:1,2:toggle,3:3}[conn[4]>>6];        // (0xA234)
  value[gp+178]  = {0:0,1:1,2:unchanged,3:random56&1}[conn[9]&3]; // (0xA254)
select:                                 // (0xA26E)
  if (branch==0){ if (blocked[gp+174]) return; req = value?3:1; }
  else if (branch==3) req = value?10:12; else req = value?11:9;
  tail latch_b6ea(req);
```

## Verification
`test.py` drives the real instructions in `rv.py` from `0xA204` end-to-end, stubbing
`0x8202`/provider+56 and treating `0xD05C`/`0xB6EA` as terminal tails. 120,000 random cases over
raw/gate/count/branch/value/blocked/conn[4]/conn[9]/random/query assert the terminal reached,
the tail arguments, and the final `[gp+178]/[gp+179]/[gp+180]` state against a Python model. All
pass. Compiles under `experiments/compile_check_readable.py`.

## Evidence note
TSL9 module-internal DND states/codes, grounded in the firmware and the project DND model — not
decoded Tesla CAN-bus signals (no TSL9-specific Tesla CAN spec available; the public
flipper-tesla-fsd/opendbc reference is a different, direct-CAN device). Offline static analysis
only; no hardware was accessed.
