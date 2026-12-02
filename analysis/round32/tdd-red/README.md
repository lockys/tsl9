# Compiled native RED

The authored mret-only preimplementation stub compiled as RV32 C, but exact original-body verification failed for both entries:4B versus the required12B BB and134B LLE. native-receipt.json contains the compiler/object/source identities and both mismatches; src contains exact native-copied preimplementation sources. No IRQ was executed and no final firmware was generated.

The final implementation must pass complete function-body equality against the fixed Runtime SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc. This only proves the scoped code bytes; it cannot establish physical IRQ context handling or safe flashing.
