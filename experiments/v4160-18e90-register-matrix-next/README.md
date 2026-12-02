# V4.1.60 `0x18e90`：fixed-register × 最佳化矩陣

只做離線 C11 編譯、連結與靜態比較，未執行產生的 ELF、韌體、模擬器或硬體；沒有使用網路、安裝或 Git。所有寫入均限本目錄。這是特定來源、目標、工具和選項的有限實驗，**不是全域最小性、原始來源、ABI 或硬體行為證明**。

## 輸入與可用性

前實驗的 `experiments/v4160-next-c-leaf-native/leaf.c` 實際存在，**與本實驗來源不同**：前者函式名為 `leaf`，使用 `.leaf` section 屬性，並含 `NEGATIVE` 條件分支；本實驗函式名為 `candidate_18e90_direct`，沒有該 section 屬性或分支。本次使用的是既有 `experiments/v4160-18e90-direct-c/candidate.c` 的 bytes，完整保存為本目錄 `leaf.c`，SHA-256 `a2a291bc18c69ec4911de3e46149234e9d968ea2fac0f5df3180edb180aa0536`；不聲稱與前實驗 leaf 相同。驗證程式每次從本目錄讀取並核對來源 hash，再將同一 bytes 快照寫入每個 case 編譯，重播不依賴其他來源檔。

完整參考映像 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，長度 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，基址 `0x8000`。`[0x18e90,0x18e98)`（檔案偏移 `0x10e90`）是 `b7270240c8c78280`；先驗證完整 BIN，再核對此視窗。

工具為 `C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin` 中的：

- `clang.exe` Android clang 18.0.2；SHA-256 `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`。
- `ld.lld.exe` LLD 18.0.2；SHA-256 `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`。

每次執行驗證這兩個程式檔 hash 並記錄版本、完整命令與 stdout/stderr；不 pin 它們的 DLL、其他依賴或執行環境，hash 不是供應鏈認證。Python 為 `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe` 3.11.15，版本及 optimize 旗標存於收據，Python 本身未 pin。`matrix.py` SHA-256 `2b41090d9b1ca7b26372f23b0f2af6046eea43d3b71fcc81504ea3e9119bcb19`。另以 `C:\Users\locky\Tools\radare2\bin\rasm2.exe` 6.2.4 靜態反組譯下列五種 bytes，其 SHA-256 `ec528e887466301b3c6699d212baed9b833e2fd6ad858ede556bc8d9b8c0a96d`；它僅供結果說明，不是 verifier 的依賴或由 verifier 驗 pin。

## 實驗與結果

16 個 mask 的 bit 0/1/2/3 分別表示加 `-ffixed-x11`/`x12`/`x13`/`x14`。每個 mask 各編譯 `-Oz`、`-O1`，其餘為 `--target=riscv32-unknown-elf -march=rv32imac_zicsr -mabi=ilp32 -std=c11 -ffreestanding -fno-pic -fno-stack-protector`，以 LLD `-m elf32lriscv --no-relax -Ttext=0x18e90 -e candidate_18e90_direct` 連結。這是 ISO C11 無 asm 來源；編譯器的 fixed-register 選項是目標相關擴充，不是 C 語言承諾。

以下每列的 **`-Oz` 和 `-O1` 結果均完全相同**，全部 section 大小為 8 bytes。列出的是完整 linked `.text`，不是只比對前綴；參考 BIN 為 `b7270240c8c78280`。

| mask | fixed | 完整 bytes | 位址暫存器 | 與 BIN |
|---|---|---|---|---|
| 0 | — | `b7250240c8c58280` | x11/a1 | 否 |
| 1 | x11 | `3726024048c68280` | x12/a2 | 否 |
| 2 | x12 | `b7250240c8c58280` | x11/a1 | 否 |
| 3 | x11,x12 | `b7260240c8c68280` | x13/a3 | 否 |
| 4 | x13 | `b7250240c8c58280` | x11/a1 | 否 |
| 5 | x11,x13 | `3726024048c68280` | x12/a2 | 否 |
| 6 | x12,x13 | `b7250240c8c58280` | x11/a1 | 否 |
| 7 | x11,x12,x13 | `3727024048c78280` | x14/a4 | 否 |
| 8 | x14 | `b7250240c8c58280` | x11/a1 | 否 |
| 9 | x11,x14 | `3726024048c68280` | x12/a2 | 否 |
| a | x12,x14 | `b7250240c8c58280` | x11/a1 | 否 |
| b | x11,x12,x14 | `b7260240c8c68280` | x13/a3 | 否 |
| c | x13,x14 | `b7250240c8c58280` | x11/a1 | 否 |
| d | x11,x13,x14 | `3726024048c68280` | x12/a2 | 否 |
| e | x12,x13,x14 | `b7250240c8c58280` | x11/a1 | 否 |
| f | x11,x12,x13,x14 | `b7270240c8c78280` | x15/a5 | **是** |

只有 mask `f` 在這兩種最佳化下與 BIN 精確匹配。五種序列都是 `lui aN,0x40022; sw a0,12(aN); ret`，但 `aN` 隨 mask 改變，因此**變體仍會改變寄存器序列**；同一 mask 在本次 `-Oz` 與 `-O1` 不改變。mask `f` 是此固定來源和四個候選 register 的 16 組內唯一匹配；不代表其他 register、C 寫法、工具鏈或旗標不存在較小限制。即使 bytes 相同亦不證明整體 ABI、呼叫者兼容性或實際 MMIO 行為。

## 檢查與重播

各 case 都經由 `validate_outputs` 使用同一組 `validate_bin`、`validate_rel`、`validate_exec` 接收檢查。它們從新編譯的 ET_REL 和新連結的 ET_EXEC 讀取 ELF32 LE section，檢查 `.text` 的完整檔案範圍、類型及執行權限，唯一 global function symbol 的 section、完整 size 和入口；ET_REL 入口為 section offset 0，無 `.text` relocation；ET_EXEC section VMA、function symbol 與 ELF entry 均為 `0x18e90`。檢查所有 PT_LOAD 與目標 `.text` 的記憶體／檔案虛擬範圍是否重疊（亦涵蓋畸形 `p_filesz > p_memsz`），只允許一個重疊 load，且它須完整、可執行、檔案與記憶體均涵蓋 section，並精確對應 section 檔案偏移。逐 byte 比較完整 ET_REL、linked `.text` 和各 mask 的完整回歸 bytes，再比較 pinned BIN 視窗並核對預期 match 狀態。非匹配 case 是觀察結果，不是測試失敗。

在 repository 根目錄執行，`--out` 須為本實驗目錄內**不存在的直接子目錄**，失敗時可能留有部分輸出：

```text
python -B experiments/v4160-18e90-register-matrix-next/matrix.py --out my-normal
python -B -O experiments/v4160-18e90-register-matrix-next/matrix.py --out my-optimized
```

本次 `review-p2-final-normal-20261112/summary.json` 和 `review-p2-final-optimized-20261112/summary.json` 各記錄完整 32 case、每案來源快照、物件、ELF 與 hash、命令、實際 bytes 和比對結果。兩次均完成；Python `-O` 不會移除檢查（不使用 `assert`）。原有 `run-normal/`、`run-optimized/` 未覆寫；較早的 `review-p2-normal-20261112/`、`review-p2-optimized-20261112/` 是此次修改過程的中間收據，不是最終版本。

兩次均經相同接收 guard 測試錯位址、ELF／ET_REL 原始 section byte、ELF entry、錯誤 BIN byte，以及保留合法 code load 而以原始 program header bytes 增加衝突 load：同 VMA 不同檔案偏移的非執行 file-backed、zero-filled、`filesz > memsz`，及部分重疊。拒絕原因依序為 `text address`、`ET_EXEC full bytes mismatch`、`ET_REL full bytes mismatch`、`executable entry`、`bin digest`，四種衝突皆為 `conflicting PT_LOAD overlap`；收據記錄逐案結果。另測 missing BIN、missing C 編譯與 missing object 連結。測試暫時以替身移除各正式 guard：原本對 REL byte、EXEC byte、衝突 load、錯誤 BIN 的負例會因錯誤接受而失敗；收據記錄該失敗被預期檢出。這些不是執行語義測試。產物與輸入在檢查、編譯及連結期間假設未遭並行竄改；解析器不是通用抗敵意 ELF parser。

候選中的整數轉指標與 volatile MMIO 需要實作和執行環境支持；地址有效、對齊、物件模型、fault、原子性和硬體副作用都未驗證。無 target 執行、無整合測試、無 ABI 證明。
