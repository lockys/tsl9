# V4.1.60 `0xbd64`：符號化純 C byte getter

獨立離線局部實驗；不修改正式 source。`candidate.c` 從外部 `volatile unsigned char record_flag_bd64` 讀取並回傳值，沒有 asm；`section`/`used` 是 Clang 擴充，C++17 使用 C linkage。linker script 的人工 ABS `0x2000bf13` 僅是 data witness，不配置資料或證明 RAM owner。

## 原始指令與負例

完整讀取 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，檢查長度 **76800**、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，假設 base `0x8000`。`0xbd64 - 0x8000 = 0x3d64` 的 10 bytes `170500200345f51a8280` 完整解碼：

| 位置 | 指令 | 效果 |
|---|---|---|
| `0xbd64` | `0x20000517`: `auipc a0,0x20000` | `a0 = 0xbd64 + 0x20000000 = 0x2000bd64` |
| `0xbd68` | `0x1af54503`: `lbu a0,0x1af(a0)` | 無符號 byte 讀取 `0x2000bf13`，結果放 `a0` |
| `0xbd6c` | `0x8082`: `c.jr ra` | 返回 |

對 +`0x1000` 負例獨立按 relocation 公式：`P=0xbd64`、`S=0x2000cf13`、`A=0`；`S+A-P=0x200011af`、rounded HI20=`0x20001`、signed LO12=`0x1af`，編碼必須精確為 `171500200345f51a8280`，不僅是不等於原始 bytes。正例 delta `0x200001af`，HI20=`0x20000`、LO12=`0x1af`。解碼器亦分別確認目標和完整 return 指令。

## 重播及本次結果

在 repo 根目錄執行：

```text
python -B experiments/v4160-bd64-symbolic-c/verify.py
python -B -O experiments/v4160-bd64-symbolic-c/verify.py
python -B experiments/v4160-bd64-symbolic-c/test_verify.py
python -B -O experiments/v4160-bd64-symbolic-c/test_verify.py
```

本次四個命令均退出 0；每種 Python 模式外層測試 **11 項通過、無 skipped**（包含實際重新 replay）。C11/C++17 各自正例和錯址負例共四個連結均實測通過；正例 `.leaf` 的 10 bytes 與對應 BIN window 相同，**不是整個映像相同**；負例均為上述精確 bytes。測試另以真實 Clang 分別編譯無效 C/C++ 確認失敗，也讓驗證 CLI 實際遇到編譯失敗，確認非零且不輸出 `passed`。空 suite 被拒絕，任何 skipped 使測試入口非零；測試包含全 skipped 子程序的非零負例與部分 skipped 負例（這些是有意建立的內層測試）。錯 section/FUNC/ELF ABI flags/symbol/anchor/offset/relocations、BIN pin 損壞及不完整 matrix 均有拒絕測試。fixture 使用有界完整 ELF32，包含直接修改 raw ELF 的 ABI、symbol 0 與 alloc 重疊負例；部分其他錯誤透過解析後的 records 變異。另對真實 C/C++ 編譯 object 的 `.leaf` 做全零及 opcode/register/return 變異，均遭拒絕。這不是全面 ELF 測試。測試與驗證不依賴 Python `assert`，`-O` 不會移除檢查。

每次在系統 temp 目錄以固定 source snapshot 編譯，link 在原始 `0xbd64` 並 `--no-relax`，結束清除暫存。JSON 記錄實際工具版本、指令、linker script、relocation、object 和 final 的 e_flags 與 symbol 0 的 16 bytes、leaf bytes 及本次產物 hashes；只有全部成功才印 `passed: true`。主要選項 `--target=riscv32-unknown-elf -march=rv32imac_zicsr -mabi=ilp32 -mcmodel=medany -mno-relax -fno-pic -ffreestanding -Oz`，完整 flags 見輸出。

- ET_REL：ELF32 little-endian RISC-V、`e_flags=1`（RVC/soft-float flags）、恰好 10-byte `.leaf`；未重定位的 AUIPC/LBU opcode、a0 registers 和 `c.jr ra` 亦須合法（不限制 relocation immediate），GLOBAL FUNC 與唯一未定義 data symbol；offset 0 的 type 23 `PCREL_HI20` 指向 data symbol，offset 4 的 type 24 `PCREL_LO12_I` 指向同 section、value 0 的 local HI anchor，兩個 addend 都是 0。
- ET_EXEC：entry 0、無 PT_LOAD、無 undefined symbol 或剩餘 relocation；section 位址和大小精確，其他非空 SHF_ALLOC sections 不得與 `.leaf` 虛擬地址範圍重疊，GLOBAL FUNC 非 ABS 且歸屬該 section，data symbol 是精確 ABS。`PT_NULL` 不代表可載入映像。`e_flags` 檢查不等於完整驗證 RISC-V attributes 或 runtime ABI。
- 每個 ELF 要求唯一常規 SYMTAB 和字串表，解析器完成有界解析後，語意檢查先驗證 STN_UNDEF symbol 0 的完整 16 bytes 全零，再對未定義 symbol 等做索引例外判定；拒絕 REL、DYNSYM、RELR；共用 bounded parser 檢查 RELA links、索引與檔案邊界。其他未知 section types 沒有全面分類，不適合驗證任意惡意 ELF。

## 固定依賴與限制

候選 SHA-256 `9b91d7ec92934269d9a0436d18751fca836501063a3ba75525759adc4a8c4bfd`。讀取既有 `experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py` 一次並 hash pin `2f7a5dc2d4eeb823e0e4c63f81b3c4fdcffe7cbb39262dc7f6731be675016b15`，直接執行同一份已驗 bytes。工具路徑為 tool-index 登錄的 NDK Windows clang/ld.lld；執行前固定 SHA-256 分別為 `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`、`fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`。hash 不是供應鏈認證，也不代表隔離或排除 TOCTOU；未 pin Python、OS、DLL 等依賴。假設整個讀取、編譯、連結及驗證期間，任何相關檔案（包括 compiler、linker、原始及中間 source、object、linker script、output 和其他依賴）均不被其他程序並行替換或修改；此腳本不提供該隔離保證。

未安裝、連網、執行或模擬 target、燒錄或接觸硬體。局部 bytes 相同不證明資料實際 owner、RAM 內容、runtime ABI 或完整 firmware 行為。
