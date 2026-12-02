# V4.1.60 `0xb3da` 完整 leaf：純語意 C 原位連結

選取 `[0xb3da,0xb3e4)`，依 `src/native/receive/state_leaf_reads.c` 的既有指令紀錄，讀取 unsigned halfword 並 return，沒有巢狀呼叫；位址由 `0xb3da + 0x20001000 - 1252 = 0x2000bef6` 求得。`leaf.c` 僅以 volatile `uint16_t` 讀取並轉為 `uint32_t`，無 asm 或原始指令位元組。用途、呼叫路徑、並行與實際記憶體硬體性質未確認；假設該位址可供對齊的 16-bit 讀取。hidden visibility 使 PIC 直接尋址，非宣稱原始符號可見性。

## 重現

```
python -B experiments/v4160-b3da-pure-c/verify.py
python -OB experiments/v4160-b3da-pure-c/verify.py
```

需要 Python 3 及 Android NDK 27.1.12297006：LLVM clang 18.0.2、LLD 18.0.2，預設路徑見 `verify.py`，可用 `--ndk-bin` 指定。腳本分別使用 C11、C++17、`--target=riscv32-unknown-elf -march=rv32imac_zicsr -mabi=ilp32 -mno-relax -fpic -ffreestanding -fno-stack-protector -Oz` 編譯，以 `--no-relax` 和 linker symbol `state_halfword = 0x2000bef6` 連結至 `0xb3da`。編譯產物置於系統暫存目錄並自動刪除。

參考為 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，全檔 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，假定線性映像基址 `0x8000`；hash 確認身分而非來源認證。驗證 ELF32 little-endian RISC-V executable、完整 section 長度與原位、可執行 section 與 PT_LOAD 映射。兩種語言均 10/10 bytes 相同；將連結 section 覆蓋到原始映像副本後，完整 76,800 bytes 亦相同。這是單一 leaf 替換的映像比較，不是全韌體從 C 重建。

## 負例與限制

兩語言重新編譯 `return state_halfword + 1` 均因內容及長度不同拒絕；亦拒絕修改 BIN 身分、修改參考視窗、截斷 ELF、錯誤 section 位址、非可執行 section/segment 和越界 section。最初未設定 hidden visibility 的純 C 版本以 PIC 產生 GOT 間接載入，14 bytes 而非 10 bytes，原位比較失敗；此負例說明連結條件不可省略。兩個 Python 模式皆通過。

ELF 檢查只涵蓋所列 section 與載入段映射條件，不驗證 entry、所有 RISC-V flags、函式符號或完整 ELF 合法性；工具版本亦由使用者指定，驗證器不固定版本。全映像替換比較的其他 bytes 沿用原檔，不能證明其餘部分由 C 重建。結論只適用上述工具、配置及目標映像，其他編譯器可能不同；靜態相等不證明 C 在其他環境的行為或完整韌體、loader、呼叫者與硬體行為。沒有執行韌體、模擬器或硬體，沒有提交或推送。
