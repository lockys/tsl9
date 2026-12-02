# R33 native vector block plan
Goal: implement C/C++ RV32 objects with the fixed V4.1.00 observed vector data, exact confirmed defaults and actual reset/BB/LLE references.
1. Preserve R32 source and sealed analysis. Independently inventory the 82 observed words and 53 default primitives.
2. RED: compile correct pointer table with deliberately wrong MRET loop bodies; prove exact-default-byte checks fail.
3. Replace 52 loop bodies by their actual two-byte self-loops. Keep the original one MRET and five unknown actual handlers explicit.
4. Verify C11/C++17 ET_REL objects, table relocations, image entry JAL, readonly sections and four-component closure. Preserve older function bodies.
5. Publish scoped files to re-tsl9 with five backups, rerun destination checks, seal evidence.
Limits: no image execution/emulation, no network or hardware access. No final linked firmware, no BIN or OTA claim. Slot meanings and physical IRQ count remain unverified. Excluded instruction secrets and dispatch body remain excluded.

