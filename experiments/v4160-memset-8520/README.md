# v4.1.60 `0x8520..0x85C8`：memset

`memset.c`：標準 `memset(dst, c, n)`，回傳 `dst`。原始實作先在 `n>15` 時把 `dst` 對齊 16（透過 `jalr`/`jr` 進入 `0x855A..0x8592` 的展開 `sb` 階梯），再以 4 次 word store 為一圈寫 16 bytes，剩餘 0..15 bytes 由同一階梯收尾；填充值為 0 以外時先複製成 32-bit word。完整線性清單在 `0x851E` 的 2-byte 填充後錯位，`resync.asm` 自 `0x8520` 重新對齊。

`test.py`（`rv.py` 增補 `sub` 與帶偏移的 `jr`/`jalr`）直接執行原指令，5,000 組隨機 dst 對齊（0..39）、長度（0..69）與填充值（含 0、0xFF、高位雜訊）：記憶體結果與標準 memset 完全相同（範圍外 bytes 不變），且 `a0 == dst`。結果見 `verification.json`。

限制：C 以標準 memset 語意撰寫，未經編譯器編譯、也未逐指令對應原始跳躍表。僅離線靜態分析。

```sh
python -I experiments/v4160-memset-8520/test.py
```

編譯檢查：`python -I experiments/compile_check_readable.py` 以 clang（riscv32、`-Wall -Wextra -Werror`）編譯本輪與先前所有 `v4160-*-readable` C 檔，C11 與 C++17 皆通過；此為語法／型別檢查，不比對位元碼。
