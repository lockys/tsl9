# V4.1.60 c462：純 C 完整 leaf 原位比較

獨立選取 `[0xc462, 0xc472)`：既有 `src/native/receive/state_leaf_reads.c` 記錄其入口、讀取 byte、減一、判零及 return。依 `auipc` 的 PC `0xc462`、高位 `0x20000` 與位移 `-1354`，讀取位址為 `0x2000bf18`。此處以 volatile byte 的 `== 1` 重建；用途與並發行為未知。C 檔沒有 asm 或指令 byte；連結器只定義資料符號位址和程式位置。

## 重現

```
python -B experiments/v4160-c462-pure-c/verify.py
python -OB experiments/v4160-c462-pure-c/verify.py
```

需要 Python 3、Android NDK 27.1.12297006 LLVM clang/ld.lld 與 repository 原始 decoded BIN；預設 Windows 工具路徑寫在 `verify.py`，可用 `--ndk-bin` 指定其他 LLVM bin。已驗證 NDK clang 18.0.2，其他版本可能產生不同指令。腳本只在系統暫存目錄編譯及連結 RV32IMAC/ILP32、PIC、no-relax 的 ELF，從原位 `0xc462` 的可執行 section 比較整段與長度；並檢查 ELF 格式、section 和可執行 PT_LOAD 檔案映射。完整 BIN SHA-256 為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；線性基址 `0x8000` 是既定映射假設，摘要確認身分而非來源認證。

本機結果：原始及編譯皆為 `17050020034565ab7d15133515008280`，差異 0/16 bytes。負例把 `== 1` 改成 `!= 1` 後重新編譯，拒絕差異 `0xc46c: 13→33`、`0xc46e: 15→a0`；另拒絕修改的 BIN 身分、修改的參考視窗、截斷 ELF、錯誤 section 位址、不可執行 section/segment、越界 section。兩個 Python 模式均通過。

此結果僅為此 leaf 和工具、連結配置的靜態位元組一致性，不證明完整韌體、載入器、呼叫路徑或硬體行為；未執行韌體、模擬器或硬體。
