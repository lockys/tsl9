# R34 native context/EXTI/RTC IRQ implementation
1. Preserve R33 and all prior sealed artifacts. Independently audit original 8440/16D22 and 19928 plus the full RTC helper chain including 18FD6.
2. RED: compile only deliberately wrong MRET entry stubs; the seven-function body/relocation verifier must fail. Freeze the snapshot.
3. Implement actual RV32 C/C++ naked bodies, preserving registers, CSR RMW, MMIO widths/fresh reads, original return kinds and poll loop. RTC direct calls/tailjump use symbolic JAL relocations.
4. Bind the three real entry functions into the observed vector block. Keep 977C/12A34 as explicit unresolved actual handlers. Verify C/C++ standalone native code and five-object platform, pointer slots and prior function preservation.
5. Guarded publication to re-tsl9 with eight backups; verify destination and seal evidence.

No network, original execution/emulation, hardware or flashing. Excluded secret instructions and 13E6A dispatch body remain excluded. The RTC native polling loop is intentionally unbounded as original; do not execute it. Native software evidence does not establish physical IRQ context, SRAM frame producer, gp identity, MCU/ROM or OTA compatibility.

