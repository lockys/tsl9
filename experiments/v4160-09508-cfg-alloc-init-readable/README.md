# 0x09508 — config-struct allocate + init

Reconstruction of the original v4.1.60 function at image offset `0x09508..0x0954C`.

## Behavior

```
cfg = 0x9410(3);            // allocate a kind-3 object
[0x2000BECC] = cfg;         // cache the pointer in a global
if (cfg == 0) return;
cfg->f0 = 435; cfg->f2 = 80; cfg->f4 = 80; cfg->f6 = 435;
cfg->f8 = 130; cfg->f10 = 0; cfg->f12 = 0;        // default 16-bit parameters
0x93AA(cfg);                // register / process (tail)
```

It allocates a configuration struct through the allocator `0x9410` (passing the size/kind `3`), caches
the pointer in the global at `0x2000BECC`, and on success stamps seven default 16-bit parameters before
handing the struct to `0x93AA`. The sibling `0x0954E` does the same for a kind-6 struct with a larger
default set. The parameter values (435/80/130…) look like default timing/interval settings for a BLE
characteristic.

## Verification

- `test.py` drives the real instructions from `0x09508` in `rv.py`, with `0x9410` and `0x93AA` as
  boundaries, over 20,000 iterations with the allocator returning either NULL or a fixed pointer. It
  asserts the `0x9410(3)` call, the global store, the NULL early-return, and — on success — the seven
  default field values and the tail `0x93AA(cfg)`. All pass.

Offline static analysis only; no hardware was accessed.
