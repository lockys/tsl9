# V4.1.60 `0xd754`：獨立純 C/C++ leaf

離線實驗，不修改 `src`、其他實驗或原 BIN；沒有執行韌體、模擬器或硬體，也未整合 aggregate。`leaf.c` 唯一的 leaf 以 C11/C++17 回傳 hidden `extern uint8_t witness` 的位址；無內嵌 asm、opcode 或 volatile load。visibility、section 和 used 是 Clang 擴充。C++ 使用 `extern "C"`，object 和 linked symbol 均檢查未改名的 `witness` / `get_witness`。

## 重播

需要參考 BIN `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`、Python 3、Android NDK LLVM（預設 27.1.12297006，可用 `--ndk-bin`）。工具屬受信任依賴，記錄版本但不驗證工具身分。`llvm-readelf` 的文字輸出是受信任的解析邊界，不是獨立的對抗性 ELF 驗證器。`leaf.c` 讀取一次並驗 SHA-256 `006c12006fe3e77e5f57789c7a8eb7e2d378e6a61265ad9163924f091b9fba53`，全部 case 編譯臨時複本；pin 僅固定身分，不認證來源。從 repo 根目錄執行，輸出目錄必須不存在：

```sh
python -B experiments/v4160-d754-pure-c/probe.py --out experiments/v4160-d754-pure-c/my-run
python -O -B experiments/v4160-d754-pure-c/probe.py --out experiments/v4160-d754-pure-c/my-run-O
python -B experiments/v4160-d754-pure-c/test_probe.py
python -O -B experiments/v4160-d754-pure-c/test_probe.py
```

`run-review-final/` 和 `run-review-final-O/` 為本次實際重播結果；`run-normal/` 和 `run-optimized/` 為先前結果；每個 case 有 linker script、object、成功的 ELF、命令、readelf 與反組譯，missing 有 linker 錯誤。檢查失敗立即非零退出並保留部分輸出，可能沒有 summary；拒絕覆寫已存在的輸出目錄。測試讀取已保存的 `run-normal` 證據。

## 結果與限制

BIN 長度 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，映射基址 `0x8000`；hash 是身分 pin 而非來源認證。另核對啟動處 `0x186aa` 的 `97c1fe1f93816195`，依原 survey 的 AUIPC/ADDI 解碼 gp 為 `0x20004000`。靜態解碼 BIN `0x139dc` 的 `ef909fd7` 是 JAL，rd=ra (x1)、target=`0xd754`；僅為 reference 指令，並非 caller 已與此 leaf 整合、或執行時 gp 已驗證。

Android clang/LLD 18.0.2，`rv32imac_zicsr`/`ilp32`/`-Oz`，static `--relax --relax-gp`：C11 和 C++17 在 `0xd754` 整個 section 均等於 BIN 六 bytes `1385c10f8280`（`addi a0,gp,252; ret`）。程式驗證 RV32 ELF、section VA/檔案範圍/可執行 PT_LOAD 映射、函式 symbol 大小與 section 邊界、linked gp 和 ABS hidden witness 位址。object 檢查唯一 leaf、函式範圍、relocation section 的 target 與 symtab、四筆 relocation 的 offset/type/symbol index/addend；static 為 HI20/LO12_I，PIC 為 PCREL_HI20/PCREL_LO12_I（後者指向 leaf 開頭的 local anchor），兩位置 RELAX 必須為 null symbol。各 case 對照確切 linked bytes。

| case（兩語言結果相同） | linked bytes / 結果 |
|---|---|
| 正常 gp `20004000`, witness `200040fc` | `1385c10f8280`，相等 |
| witness +1 | `1385d10f8280`，不等 |
| gp +1 | `1385b10f8280`，不等 |
| 二者均 +`0x100` | `1385c10f8280`，相等但位址設定錯誤 |
| PIC | `1775ff1f1305859a8280`，不等 |
| `--no-relax --no-relax-gp` | `374500201305c50f8280`，不等 |
| 缺 witness | 因 undefined hidden symbol 連結失敗 |

等 delta 只保留相對差，因此相同 bytes **不能證明實際 live gp** 或 witness 位址；linked symbol 是本實驗的設定，非原韌體符號證據。此 leaf 依賴呼叫時 live gp 與有效 ra；沒有驗證 caller 實際路徑、RAM 內容、硬體狀態或完整韌體。其他編譯器/版本可能有不同結果；此檢查不是通用 ELF 安全驗證器。
