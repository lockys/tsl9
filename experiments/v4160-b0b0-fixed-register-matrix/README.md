# b0b0 fixed-register matrix

本目錄提供離線可重播檢查；**本次建立程式及測試時沒有執行 compile/link 矩陣**。其他紀錄中的 16 次觀測不是此程式的執行結果。需要 Python 3、已存在且可信的指定 NDK 工具及本 repository 的固定輸入；不下載任何東西。工具 hash pin 不證明其來源可信，也不隔離工具或其動態依賴，請在受信任的離線環境使用。

從此目錄執行（以下路徑是範例，必須為絕對檔案路徑）：

```powershell
python -B verify.py --clang 'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe' --ld 'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\ld.lld.exe'
```

啟動工具前檢查下列 SHA-256；BIN 同時要求長度 76800。source 複製到獨立臨時目錄，16 組各自生成 object 和 ELF，結束清理；不執行生成物。工具以 `shell=False`、30 秒 timeout 執行，任一錯誤或不符預期返回非零。工具和檔案的 hash 檢查不是防止同機並發替換的安全沙箱。

| 輸入 | SHA-256 |
|---|---|
| clang | `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6` |
| ld.lld | `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f` |
| `../v4160-b0b0-symbolic-c/leaf.c` | `290336e8361500a563b725efed97714de0b293587fb79a3a2a762f2cc214d1ba` |
| `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`（相對 repo 根目錄） | `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` |

編譯 flags 為 `--target=riscv32-unknown-elf -march=rv32imac_zicsr -mabi=ilp32 -mno-relax -mcmodel=medany -fno-pic -ffreestanding -fno-stack-protector -Oz -std=c11`；mask bit 0..3 分別選用 `-ffixed-x11`..`-ffixed-x14`。連結 flags 為 `--no-relax --section-start=.text=0xb0b0 --defsym=destination=0x2000beeb -e candidate`。外部符號地址只是此連結的 witness，不是完整環境或行為證明。ELF 檢查小端 ELF32 RISC-V ET_EXEC、`e_flags == 1`（ILP32 soft-float、RVC，拒絕其他 ABI/功能 bits）、原址 `.text` 與唯一可執行 PT_LOAD 的映射，並要求實體和虛擬映射的 section 起點均為 `0xb0b0`；每個 PT_LOAD 的實體範圍不可溢出，其他 segment 不可在實體地址與 `.text` 交疊；比較該原址 10 bytes 與 BIN 偏移 `0x30b0` 的 10 bytes。預期只有 mask 15 相同；其他任一匹配、mask 15 不匹配或任何異常均失敗。這僅涵蓋此工具鏈和這 16 組的局部 bytes，不證明全圖相同、完整功能或其他 flag 的結果。固定暫存器會限制可用暫存器並可能破壞一般 ABI 互通性；不能推廣為可直接使用的整體 ABI。

## 合成測試

不編譯、執行 C/ELF 或模擬；只測 Python 合成資料。從此目錄執行：

```text
python -B -m unittest -v
python -B -O -m unittest -v
```

本次兩次均為 `Ran 7 tests ... OK (skipped=1)`；Windows 不具建立 symlink 權限（WinError 1314），因此 symlink 測試明示跳過。測試故意印出 `FAIL: Command 'tool' timed out ...` 與 `FAIL: tool must be an absolute file: relative`，這是拒絕路徑的預期訊息。mock 測試讓 main 實際走 16 組合成 ELF 流程，檢查 32 個命令、參數及輸出，並測試額外或缺失匹配、壞 ELF、timeout、工具錯誤、假工具身份，以及 ELF flags、實體映射、虛擬不交疊但實體交疊及實體範圍溢出負例；未執行真實工具。

## 目錄檔案

- `verify.py` SHA-256 `243a1e8703f07daf5263788dd109be2dae1ab028c5f4548906cb7080d5df1dc8`
- `test_verify.py` SHA-256 `82f4acb8bc612524830876f9bfcc14e7d283b2dc24f9c7afd81b8064d09804fa`
- `README.md`：本說明（不在自身列自我雜湊）。
