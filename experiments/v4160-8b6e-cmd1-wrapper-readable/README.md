# 0x8B6E — one-byte command wrapper (opcode 773)

Reconstruction of the original v4.1.60 function at image offset `0x8B6E..0x8B8E`. A thin wrapper
that places the caller's byte argument on the stack and issues a single-byte command with opcode
`773` (`0x305`) through provider `+372` (the command/attribute setter). It is called from several
advertising-control paths (`0x8C36`, `0x8C6E`, `0x8C98`).

## Behavior

`0x8B6E(val)`: `uint8_t b = (uint8_t)val; provider_372(773, 1, &b);`

## Verification

- `test.py` drives the real instructions from `0x8B6E` in `rv.py` over 20,000 iterations, random
  32-bit argument. The provider `+372` call is a stop; it asserts the call arguments are
  `opcode == 773`, `len == 1`, and that the one byte at the passed pointer equals `val & 0xFF`.
  All pass.

Offline static analysis only; no hardware was accessed.
