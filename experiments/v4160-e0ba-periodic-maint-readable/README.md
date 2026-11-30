# 0xE0BA — periodic (1 Hz) maintenance dispatcher

Reconstruction of the original v4.1.60 function at image offset `0xE0BA..0xE1A2`. This is the
periodic maintenance task scheduled every second by `0xE20C`. It runs eight unconditional
maintenance handlers, then fourteen "check → follow-up" pairs where each checker reports whether a
state changed and, if so, a follow-up handler is invoked. It finishes by tail-calling the
deferred-work entry `0x13D48`.

## Behavior

1. Unconditional: `0xBD00(0)`, `0xFA3C()`, `0xFD6A(0)`, `0xFA4A()`, `0xFAFE()`, `0xF838()`,
   `0xB5C6()`, `0xB242()`.
2. Check → follow-up (follow-up runs iff checker returns non-zero):
   `0x8440→0x17344(0,0)`, `0xA968→0xA6AA()`, `0xD314→0xD2EE(0)`, `0x181C4→0x1811A(0,3,1)`,
   `0xC35A→0xBD6E(0)`, `0xCD44→0xCC8C(0,0)`, `0xF7D2→0xF796(0,0)`, `0xF6B0→0xF688(0,0)`,
   `0xF714→0xF6EC(0,0)`, `0xF78C→0xF750(0,0)`, `0xF6E2→0xF6BA(0,0)`, `0xF746→0xF71E(0,0)`,
   `0xCC82→0xCC78(0)`, `0xF67E→0xF672(0)`.
3. Tail `0x13D48(0)`.

## Verification

- `test.py` drives the real instructions from `0xE0BA` in `rv.py` over 8,000 iterations with **all**
  called targets as boundaries. Each checker's return is injected (0 / non-zero, randomized per
  pair), and the full ordered call sequence is recorded and compared against the model (the eight
  unconditional calls, each checker, each follow-up present iff its checker returned non-zero, and
  the tail `0x13D48`). The follow-up argument lists for `0x17344(0,0)` and `0x1811A(0,3,1)` are
  spot-checked. All pass.

Offline static analysis only; no hardware was accessed.
