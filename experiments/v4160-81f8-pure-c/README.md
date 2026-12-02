# V4.1.60 `0x81f8` 完整 leaf：純語意 C 原位連結

選取 `[0x81f8, 0x8202)`，不是 `a968` 或 `c462`。原始指令為 PC-relative byte 讀取後 return；依 `src/native/receive/state_leaf_reads.c` 記錄的 `auipc` 和位移，資料位址為 `0x81f8 + 0x20004000 - 782 = 0x2000beea`。`leaf.c` 只以 volatile unsigned byte 讀取並回傳，不含 asm 或指令 byte。資料的物理用途、呼叫者和並發行為未確認。

## 依賴及重現

- Python 3 標準函式庫。
- Android NDK 27.1.12297006 的 LLVM clang 18.0.2 和 ld.lld；預設路徑在 `verify.py`，可傳 `--ndk-bin` 指向 LLVM bin。其他版本產出可能不同。
- `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`；完整 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。映像線性基址 `0x8000` 是既定假設，摘要僅確認輸入身分而非來源認證。

```
python -B experiments/v4160-81f8-pure-c/verify.py
python -OB experiments/v4160-81f8-pure-c/verify.py
```

腳本分別以 C11 和 C++17，RV32IMAC_Zicsr/ILP32、PIC、`-Oz`、no-relax 編譯並連結至 `0x81f8`，以 linker symbol 綁定 `state_byte` 到 `0x2000beea`。ELF 檔只寫入系統暫存目錄。驗證 ELF32 little-endian RISC-V executable、section 位址與 executable PT_LOAD 的檔案映射後，將整個 section 長度及內容對照原始完整函式，而非只比前綴。

## 本機結果與界限

C11 和 C++17 均為 `17450020034525cf8280`，各自與原廠 10/10 bytes 一致。兩種語言均重新編譯 `return state_byte + 1` 負例，因長度與內容不同被拒絕；另拒絕修改的 BIN、修改的參考視窗、截斷 ELF、錯誤 section 位址、不可執行 section/segment、越界 section。

這是指定編譯器、配置及 leaf 的靜態相等性，不證明完整韌體、載入器或硬體行為；未執行韌體、模擬器或硬體。
