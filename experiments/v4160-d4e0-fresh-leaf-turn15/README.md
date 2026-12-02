# 0xd4e0 fresh leaf turn15 — disabled

`leaf.c` is a copy of the turn9 ISO C leaf, not a claim that its machine code or linkage has been verified here. `verify.py` deliberately reports both `local_checks_passed` and `passed` as false and exits 1; it does not import or execute old helpers.

This experiment is incomplete: the turn14 same-session source, tool and dependency safety model has not been copied and extended to C11 and C++17 original/split/independent leaf compilation. Strict target symbol and actual HI20/LO12 relocation validation, actual ET_REL mutation controls, isolated `-fPIC -mno-relax` linking at `0xd4e0` with the `0x2000bf64` witness, full reference section comparison and the actual +2 link negative are also missing. Enabling a local success result before all these checks are implemented and validated would be unsafe. No source merge, whole-image claim, target execution or hardware operation is performed.

Run `python -B experiments/v4160-d4e0-fresh-leaf-turn15/verify.py` to see the disabled status; exit 1 is intentional.
