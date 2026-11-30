# v4.1.60 BIN 完整線性反組譯（離線）

原始 BIN：`firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76,800 bytes，SHA-256 `0ee64183…fb667`，映像基址 `0x8000`，RV32IMAC（含壓縮指令）。

- `linear.asm`：radare2 6.2.4（`-a riscv -b 32`，`asm.cpu=rv32imac`）對 `0x8000..0x1ac00` 的線性反組譯，26,535 筆。
- `call-targets.tsv`：417 個 `jal ra` 直接呼叫目標及次數（共 1,191 次）。
- `verify_listing.py` → `verification.json`：離線檢查清單位址連續無缺漏、每筆 bytes 與原 BIN 逐 byte 相同、總覆蓋 76,800 bytes。

限制：線性掃描不分辨程式與資料；表格與 `0xFFFF` 填充（578 筆）會顯示為 `invalid`／假指令，另有 130 筆非填充 invalid 多為資料。語意重建見 `experiments/v4160-*-readable/`。
僅離線靜態分析，不執行 BIN、不連接或刷寫硬體。

```sh
python -I analysis/v4160-full-disassembly/verify_listing.py
```
