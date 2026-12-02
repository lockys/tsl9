# V4.1.60 0xd4e0 局部 linker witness（turn9）

`leaf.c` 為 ISO C11，沒有 attribute、asm 或 compiler builtin；C++17 以條件式 `extern "C"` 包裝。它只宣告外部 volatile byte，並不建立物件。工具使用 `-ffunction-sections -mcmodel=medany -fno-pic`，linker script 以 `KEEP(*(.text.leaf))` 放置於 `0xd4e0`。這是特定工具與設定下的 PC-relative 機器碼，不是一般 PIC 可攜性保證。

以 BIN base `0x8000` 比較完整 `[0xd4e0,0xd4ea)`；本機 C11 和 C++17 均為 `17f5ff1f034545a88280`。這只是一個局部 witness，不能證明原始碼來源、RAM 物件存在或可讀、硬體行為或全韌體完成。

## 重播

Windows、Python 3、Android NDK 27.1 LLVM：

```
python -B experiments/v4160-d4e0-pic-turn9/verify.py
python -OB experiments/v4160-d4e0-pic-turn9/verify.py
```

局部結果在 `local_matches`；即使兩者匹配仍 `passed: false`、exit 1，因為全域完成未建立。差異會報 MISMATCH，錯誤也 exit 1，請檢查完整輸出。

直接解析 ET_REL symtab 和 RELA，包括 witness、PCREL anchor 各欄位與每個 relocation 的 offset/type/index/addend，拒絕額外 leaf relocations；對真實物件的欄位副本逐一 mutation 並驗證指定錯誤。ET_EXEC 檢查 mapping、placement、完整 section、RX LOAD 等；真實 +2 symbol 和 +2 placement 重連結均直接與相應 BIN bytes 比較。僅使用主機編譯器與解析器，不執行目標、模擬器或硬體，也不修改 `src/`。

工具 SHA-256 pins 取自本機安裝，**只是本地 regression pins，不是外部信任或供應鏈認證**。輸出工具版本、hash、限制後的子程序環境、Python 和 verifier hash；驗證器及輸入、工具、host environment 在執行前後檢查。這些快照及檢查不是原子操作，不能排除並行修改後還原或惡意工具；parser 也不是通用對抗性 ELF 驗證器。Windows timeout 不保證清除子程序。
