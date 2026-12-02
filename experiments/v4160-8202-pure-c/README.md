# V4.1.60 `0x8202` 完整 leaf：純 C 原位連結

選取完整範圍 `[0x8202,0x820c)`，不是先前五個 leaf。既有靜態記錄 `src/native/receive/state_leaf_reads.c` 的 `tsl9_state_leaf_entry_8202` 顯示 PC-relative unsigned byte 讀取後返回，無呼叫；位址為 `0x8202 + 0x20004000 - 801 = 0x2000bee1`。`leaf.c` 使用 volatile unsigned byte 讀取，無 asm 或指令 bytes。固定 linker symbol 和 hidden visibility 是編譯配置，不是原始符號可見性主張；物理用途及呼叫契約未知。

## 重現

需要 Python 3 及 Android NDK 27.1.12297006 的 clang/LLD，其他工具目錄可用 `--ndk-bin` 指定。參考 BIN 為 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；按線性映像基址 `0x8000` 解讀，摘要只固定檔案身分。

```
python -B experiments/v4160-8202-pure-c/verify.py
python -OB experiments/v4160-8202-pure-c/verify.py
```

腳本以 RV32IMAC_Zicsr/ILP32、PIC、`-Oz`、no-relax 分別編譯 C11 和 C++17，連結至原位；產物只寫自動清理的暫存目錄。檢查 ELF32 little-endian RISC-V executable、section 地址與 executable PT_LOAD 檔案映射，比對整個 section 的長度及 bytes。

## 結果與界限

兩種語言均為 `174500200345f5cd8280`，與 BIN 原位完整 10 bytes 相同；兩種 Python 模式均通過。正負測試包括兩語言各自重新編譯 `return state_byte + 1`（均因長度及內容不符被拒），以及修改 BIN、修改參考視窗、截斷 ELF、錯誤 section 地址、移除 section 或 segment 執行權限、section 超出檔案等拒絕測試。

驗證器不檢查 entry 或完整 ELF 合法性，也不固定工具版本。這僅證明指定配置下單個 leaf 的靜態 bytes 相等，不證明全韌體重建、loader、呼叫者或硬體行為。未執行韌體、模擬器或硬體。
