# V4.1.60 `0xbd5a`：離線符號化 byte store

本實驗只有獨立純 C store；不修改正式 source，也不執行、模擬或燒錄 target。`candidate.c` 對 `extern volatile unsigned char` 賦值，無 asm、手寫指令或 bytes patch；`section`/`used` 是 Clang 擴充，C++17 透過 `extern "C"` 使用同一符號。ABS witness 由臨時 linker script 人工提供，不宣稱資料 owner 或 RAM 內容。

## 原始 bytes 及地址

完整核對 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`：76800 bytes、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。假設載入基址 `0x8000`，檔案 offset `0x3d5a` 的 10 bytes 為 `97070020a38ca71a8280`：

- little-endian `0x20000797`：`auipc a5,0x20000`，PC=`0xbd5a`。
- `0x1aa78ca3`：`sb a0,0x1b9(a5)`；S-format immediate 高 7 位與低 5 位組合並符號延伸。
- `8280`：`c.jr ra`。

因此 store 地址為 `(0xbd5a + 0x20000000 + 0x1b9) mod 2^32 = 0x2000bf13`。假設基址和靜態解碼不是實機證據。

## 實測矩陣

本機 NDK Clang/LLD 18.0.2，C11 和 C++17 均有下列相同的實際結果。原址 `.leaf`、witness 為 `0x2000bf13`；負例 witness 改為 `0x2000cf13`。所有 bytes 都來自新編譯和連結，直接比對 pinned BIN；未為匹配而改寫產物。

| 固定暫存器選項 | 正例 bytes | base | 等於原始 | 負例 bytes |
|---|---|---|---|---|
| 無 | `97050020a38ca51a8280` | a1 | 否 | `97150020a38ca51a8280` |
| `-ffixed-x11` | `17060020a30ca61a8280` | a2 | 否 | `17160020a30ca61a8280` |
| `-ffixed-x11` 至 `-ffixed-x14` | `97070020a38ca71a8280` | a5 | 是 | `97170020a38ca71a8280` |

負例全不相等且解碼後地址為 `0x2000cf13`；驗證器也要求各組負例精確為表內 bytes。預設 profile 正例的 mismatch 是明確預期的觀察，並非匹配成功。它檢查實際 codegen，並將上述 12 個觀測作為本工具鏈回歸預期；任何不同均非零退出，而非默默當作成功。`passed` 僅表示整個測量及預期檢查成功，**不是所有 profile 都匹配**。

固定暫存器是刻意限制分配器的局部實驗，不證明原始 compiler profile、正式 ABI、跨函式呼叫互通性或完整 firmware 一致；即使 10 bytes 一致亦不能推出上述結論。

## 重播及測試

從 repository 根目錄，在已有本機 Python 3 和下列指定 NDK 工具的離線環境執行：

```text
python -B experiments/v4160-bd5a-symbolic-c/verify.py
python -B -O experiments/v4160-bd5a-symbolic-c/verify.py
python -B experiments/v4160-bd5a-symbolic-c/test_verify.py
python -B -O experiments/v4160-bd5a-symbolic-c/test_verify.py
```

兩種 Python 模式的測試各 12 項通過，各自包含完整新鮮 replay；測試 runner 對任何 skip 或零項測試均非零退出，並測試全 skip、部分 skip 和空 suite。每次 2 種語言 × 3 種暫存器限制 × 2 種 witness 共 12 cases，其中只有兩種語言的固定 x11–x14 正例相同。輸出 JSON 記錄命令、linker script、工具版本、每個 object/ELF hash、實際 bytes、解碼和比較結果；在唯一 temporary directory 產生並清除產物。所有驗證使用明確例外，不依賴 `assert`；缺檔、hash 不符、編譯/連結失敗、timeout、ELF 或結果不符均退出非零，不輸出 `passed`。

Clang 使用 `--target=riscv32-unknown-elf -march=rv32imac_zicsr -mabi=ilp32 -mcmodel=medany -mno-relax -fno-pic -ffreestanding -Oz`，其餘精確 flags 和 linker `--no-relax` 見輸出。ET_REL 驗證 `.leaf`/FUNC、未定義 extern、HI20 type 23、LO12_S type 25、addend 及 local HI20 anchor，並綁定 offsets 0/4 檢查 AUIPC、SB 的 opcode/暫存器、零 immediate placeholder 與 `c.jr ra`。ET_REL 和 ET_EXEC 均要求 symbol 0 的原始 16 bytes 全零，及 `e_flags == 1`（RVC、soft-float ABI，無其他 flags）。ET_EXEC 驗證原址與大小、FUNC、ABS witness、無未解析符號、無重定位及無 PT_LOAD；非空 alloc section 的記憶體範圍不得重疊或溢位，file-backed section 和 ELF header、program/section header tables 的檔案範圍不得重疊（NOBITS 不佔檔案 bytes）。此 ELF 不是可載入映像。限制 REL/DYNSYM/RELR，pinned ELF reader 僅供受控產物，不是完整惡意 ELF 安全驗證器。

測試涵蓋 BIN 截斷/附加/窗口外竄改、指令與 signed immediate、錯誤 codegen、負例、矩陣不完整/重複、合成 ELF record 的 relocation/anchor/ABS/PT_LOAD 等拒絕，以及完整 ELF bytes 經 pinned reader 的 object 指令/relocation、兩種 ELF 的 null symbol 0/e_flags、final alloc/file 重疊、範圍及符號變異；另有 hash 錯誤、CLI 缺 executable/工具非零和實際完整 replay。測試不執行產生的 RV32 ELF。

## 固定輸入與限制

- `candidate.c` SHA-256 `bcdd620449f9eda1c88fb32382689ee0265ccbda91bf458348910a6d088d29a7`。
- `experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py` SHA-256 `2f7a5dc2d4eeb823e0e4c63f81b3c4fdcffe7cbb39262dc7f6731be675016b15`；讀取一次並執行同一份已驗 bytes。
- `C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe` SHA-256 `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`。
- 同目錄 `ld.lld.exe` SHA-256 `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`。

啟動工具前檢查完整 hash；不連網或安裝。Hash pin 不證明供應鏈可信；Python、OS、DLL 和其他依賴未固定。假設 compiler、linker 及臨時目錄中的 source、object、linker script 和 output 在檢查、使用期間均不被並行替換或修改；臨時目錄不是 security sandbox，也不防惡意本機程序或 TOCTOU。
