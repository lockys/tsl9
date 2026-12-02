# Candidate BLE configuration layout

The retained WCH V1.40 header is compiled as RV32 freestanding C11 with eleven static assertions. This confirms the candidate declaration's 64-byte layout, 32-bit pointers and listed field offsets. Compiler, probe, checker and actual included header bytes are pinned by `layout.json`; `verify-layout.py --check` reruns syntax-only compilation and compares the report byte for byte.

The actual ID2966 caller's 64-byte record and pointers at +56/+60 can be compared against candidate `readFlashCB`/`writeFlashCB`. Its +8 flash-looking address corresponds to candidate `SNVAddr`, +18 value to candidate `TxNumEvent`, +44 pointer to candidate `tsCB`, and +48 pointer to candidate `rcCB`. These are declaration-based candidate interpretations. The installed resident's version, actual calls, object lifetimes and physical hardware remain unproved. No target object or executable is produced, no firmware or emulator is run, and no OTA compatibility is claimed.
