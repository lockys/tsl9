# V4.1.60 `0xd322` 完整小 leaf：純語意 C 原位連結

離線選取 `[0xd322,0xd332)`。既有靜態記錄 `src/native/receive/state_leaf_reads.c` 的 `tsl9_state_leaf_entry_d322` 顯示：讀取 unsigned 16-bit 值、判斷非零、乘二並返回，沒有巢狀呼叫；讀取位址由 `0xd322 + 0x1ffff000 - 966 = 0x2000bf5c` 算得。`leaf.c` 使用 volatile 16-bit 讀取及普通 C 運算，沒有 asm 或指令 bytes。固定地址的連結符號與 hidden visibility 是重現配置，並非宣稱原始符號可見性。此語意依賴該位址可供對齊 16-bit 存取；用途、呼叫契約及實際硬體性質未確認。

## 重現與實測

```
python -B experiments/v4160-d322-pure-c/verify.py
python -OB experiments/v4160-d322-pure-c/verify.py
```

需 Python 3 和 Android NDK 27.1.12297006 的 clang/LLD；其他工具路徑可用 `--ndk-bin` 指定。腳本以 `--target=riscv32-unknown-elf -march=rv32imac_zicsr -mabi=ilp32 -mno-relax -fpic -ffreestanding -fno-stack-protector -Oz` 分別編譯 C11、C++17，以 `--no-relax` 原位連結；產物只寫入自動清理的暫存目錄。

參考檔為 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，全檔 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，映像基址按 `0x8000` 解讀。hash 固定檔案身分，不證明來源。兩種語言的整個 16-byte 執行 section 均與原 BIN 原位視窗相同；將其覆蓋至原 BIN 副本後整個 76,800-byte 檔案亦相同。兩個 Python 模式皆通過。

負例：兩語言改為只回傳 0 或 1 時，編譯連結後均因 bytes 和長度不同被拒絕；修改 BIN 身分或參考視窗、截斷 ELF、修改 section 位址、移除 section/segment 執行權限及使 section 超出檔案也均被拒絕。

## 限制

這是單一 leaf 的靜態比較，不是全韌體由 C 重建；整檔比較的其餘 bytes 仍來自原檔。驗證器檢查 ELF32 little-endian RISC-V executable、原位 section 與可執行 PT_LOAD 映射，但不檢查 entry、所有 flags 或完整 ELF 合法性，也不固定工具版本。結果限於該映像、編譯器及配置；靜態相等不證明呼叫者、loader 或硬體行為。沒有執行韌體、模擬器或硬體。
