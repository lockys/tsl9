# Offline deallocate differential

`reference_deallocate_model.c` is a standalone host C model of entry `0x431ba` through the pending RET at `0x431e2` or pending JALR at `0x431fc`. Neither transfer nor any helper executes. The C model does not fetch instructions or authenticate a carrier; the Python reference does both. This is not a real-device provider, hardware MMIO implementation, firmware replacement, or evidence of live-device behaviour.

The callback represents a single shared byte-addressed memory, including stack and the synthetic MMIO address. Operations are ordered, little endian and wrap at 32 bits. A failed access is atomic; earlier effects remain in the C state. Because the Python reference returns no state on failure, failure tests instead use explicit independent instruction-boundary expectations for every register, the complete mapped memory and the completed ordered events. They remove each byte of each stack-save word and of the MMIO word, plus the marker byte; stack-save cases include wrapping addresses and aliases with MMIO, and marker failures include those alias layouts. Stop is unspecified on failure. Callback op 0 is read, 1 write, 2 fence.i; fence is an event, not an actual host or hardware instruction barrier. Registers use RISC-V ABI indices; stop is valid only on success.

Run from this directory:

```
python -m unittest test_reference_deallocate_model
python -O -m unittest test_reference_deallocate_model
```

The suite compiles and runs actual host C11 and C++17 binaries with /Od and /O2 on MSVC (or -O0/-O2 on other hosts), including a separately compiled inverted-branch source mutant. It compares all 32 registers, full mapped RAM, ordered events and stop against the identity-checked Python reference. Cases include stack/MMIO save aliases, a marker alias read after clear, zero/non-ff/ff branches, address wrapping and missing mappings. The mutant must be rejected by the same comparator.

Both sides are hand-written interpretations of the same bounded behaviour. They can share decoding, control-flow, endianness, mapping, or architectural mistakes; agreement is not independent execution of the original instructions, proof of correctness, or proof of helper/provider semantics. In particular synthetic RAM-like MMIO and fence event ordering do not model actual peripherals or concurrency.
