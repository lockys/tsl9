# V4.1.60 `0x81ee`：symbolic 純 C 局部實驗

`candidate.c` 仿 `experiments/v4160-81ee-pure-c-candidate-turn73/leaf.c`，未修改原檔：宣告外部 `volatile unsigned char tsl9_81ee_byte`，以 `unsigned int` 回傳一次 byte 讀取。沒有 asm；`section`、`used` 是 Clang 擴充，C++ 使用 C linkage。外部符號代表**執行時資料**，不是常量或由程式建立的儲存空間。link script 中的 ABS 是單獨的地址 witness，不配置或初始化該物件。實際執行必須由環境提供相容、存活、可存取且實際位於該地址的物件；此實驗沒有證明這些條件。

## 原始視窗及精確負例

完整讀取 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，檢查長度 76800 與 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；以假設 base `0x8000` 擷取 `0x81ee` 的完整 10 bytes `17450020034575ce8280`：

| 地址 | 指令 | 局部效果 |
|---|---|---|
| `0x81ee` | `auipc a0,0x20004` | `a0 = 0x2000c1ee` |
| `0x81f2` | `lbu a0,-793(a0)` | 無符號 byte 讀取 `0x2000bed5`，結果放 a0 |
| `0x81f6` | `c.jr ra` | 返回 |

對正例，`S-P = 0x20003ce7`，rounded HI20 為 `0x20004`，signed LO12 為 `-793`。負例 `S=0x2000ced5`（正例 + `0x1000`），`S-P=0x20004ce7`，HI20 `0x20005`、LO12 `-793`，**必須精確**為 `17550020034575ce8280`。程式另外解碼目的地址，不只比較不相等。

## 重播

在 repo 根目錄（Windows，使用本機 Python 3）執行：

```text
python -B experiments/v4160-81ee-symbolic-c/verify.py
python -B -O experiments/v4160-81ee-symbolic-c/verify.py
python -B experiments/v4160-81ee-symbolic-c/test_verify.py
python -B -O experiments/v4160-81ee-symbolic-c/test_verify.py
```

本次四項均成功；normal 和 `-O` 外層各 12 tests，無 skipped 或 expected failures，均包含真正重編譯、重連結與驗證的 replay。輸出的 skipped 和 expected failure 是實際內層 suite 的刻意負例；policy 拒絕空 suite、任何 skipped 或 expected failures。每模式分別實測 C11 / C++17 正確 ABS 與錯誤 ABS 四個連結。正例與 BIN **這個 window** 完全相同；負例符合上述 exact bytes，不是整個 firmware 相同。測試及 probe 的關鍵檢查均不使用 Python `assert`，`-O` 不會移除。

`test_verify.py` 直接讀取 `verify.py` bytes 並 `compile`/`exec`，全 skipped 子行程也直接執行目前的 `test_verify.py` bytes，不依賴普通 import。normal 和 `-O` 均在無現有 `.pyc` 的隔離暫存目錄重現同 timestamp、同長度的 stale cache：普通 import 使用會錯誤放行的舊 policy，而同一子行程 bytes loader 使用新 policy 並拒絕；另有 probe bytes 載入控制。候選、編譯及 linker 的暫存檔在本實驗目錄下建立並清除。JSON 只在所有檢查成功後輸出 `passed: true`，含工具版本、命令、script、ELF hashes、relocation 與 bytes；錯誤非零退出。

## 檢查範圍

- Clang `--target=riscv32-unknown-elf -march=rv32imac_zicsr -mabi=ilp32 -mcmodel=medany -mno-relax -fno-pic -ffreestanding -Oz`；LLD 原址 `0x81ee`、`--no-relax`、人工 ABS witness。
- ET_REL：ELF32 little-endian RISC-V，entry 0，`e_flags=1`，無 program header；唯一 10-byte `.leaf` 與 GLOBAL FUNC；完整未重定位指令 bytes、唯一外部 undefined 符號、完整全零 symbol 0；只接受 HI20 offset 0 指向外部符號和 LO12_I offset 4 指向同 section/offset 0 的 local anchor，兩個 addend 為零，拒絕額外 relocation。
- ET_EXEC：同 ABI flags、entry 0、無 PT_LOAD、無 undefined/剩餘 relocation；`.leaf` section 和 VMA/size/function 精確；資料符號必須為預期 ABS；SHF_ALLOC 的 VMA 終點不得超過 32-bit 位址空間，其他非空 SHF_ALLOC section（包括 NOBITS）不得與 leaf 虛擬區間重疊。`PT_NULL` 並非可載入映像。
- 測試有 bounded synthetic ELF 及 C/C++ 真實編譯 ELF 的負例，包括錯 anchor/addend/symbol、指令與 immediate、symbol 0、flags/ABI、section/VMA、overlap、截斷、錯 witness 和 matrix；raw ELF NOBITS `0xfffffff0 + 0x8200` 溢位必須失敗，恰到 `0x100000000` 的半開區間終點可接受。額外驗證實際編譯與 CLI 失敗不得報 passed。並非全面測試所有畸形 ELF 或所有 RISC-V attributes；ELF `e_flags` 不證明完整 runtime ABI。

## 固定依賴與限制

`candidate.c` SHA-256 `e4316f094430edd9183ba185ea0cc5a521358d31baadfefe0e1e7daca638d237`（以工作目錄的原始 bytes 為準；改變換行亦會失敗）。固定讀取並執行 `experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py` 的同一份 bytes，SHA-256 `2f7a5dc2d4eeb823e0e4c63f81b3c4fdcffe7cbb39262dc7f6731be675016b15`。工具使用 reverse-skill `tool-index.md` 記錄的 NDK clang 18.0.2 和 ld.lld，執行前檢查 SHA-256，分別 `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6` 與 `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`；執行時也回報實測版本。pin 不認證供應鏈；Python、OS 和 DLL 未 pin。假設讀取和建置期間工具、依賴及中間檔沒有被並行替換；不提供隔離或 TOCTOU 防護。

此 witness 不證 RAM owner、實際資料內容、正式 caller ABI、完整 profile 或整機行為；不能從局部 bytes 推論硬體身分或全映像等價。沒有安裝、連網、執行或模擬 target、燒錄或接觸硬體。
