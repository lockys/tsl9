# V4.1.60 `0x10408`：隔離純 C leaf

離線編譯與靜態檢查；未執行韌體、模擬器或硬體，未整合其他程式。`leaf.c` 的正常路徑以 C11/C++17 讀取 `extern volatile unsigned char witness` 並回傳提升後的 `int`；不使用內嵌組語或 opcode。`SIGNED_NEGATIVE` 是同一來源的負例，改為 `volatile signed char`。visibility、section、used 為 Clang 擴充，C++ 使用 C linkage。

## 重播

需要原 BIN `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`、Python 3 和 Android NDK LLVM（預設 NDK 27.1.12297006；可用 `--ndk-bin`）。輸出必須是本目錄內不存在的目錄（父目錄須已存在），不覆寫；失敗可能留下部分結果。從 repo 根目錄：

```sh
python -B experiments/v4160-10408-pure-c/probe.py --out experiments/v4160-10408-pure-c/my-run
python -O -B experiments/v4160-10408-pure-c/probe.py --out experiments/v4160-10408-pure-c/my-run-O
python -B experiments/v4160-10408-pure-c/test_probe.py
python -O -B experiments/v4160-10408-pure-c/test_probe.py
```

既有 `run-final`、`run-optimized`、`run-normal` 是舊重播，並非本次測試證據。測試每次以 subprocess 執行目前的 probe，在全新 TemporaryDirectory/out 產生完整 C/C++ matrix，並從該次產物檢查與 mutation；兩種 Python 模式各自執行。每 case 保存命令、linker script、object、readelf、反組譯及成功連結的 ELF；missing 保存失敗診斷。

`summary.json` 是本機收據：記錄 probe.py 原始 bytes SHA-256、編譯使用的來源快照 SHA-256、Python `sys.version` 與 `sys.flags.optimize`，以及四個實際執行工具的完整 `--version` stdout+stderr。端到端測試比較目前檔案、快照 pin、Python 和完整版本輸出，並驗證該次 case 產物；不使用舊 run。假設 probe、來源、工具和輸出在讀取及執行期間不被並行修改（檔案讀取不是抗競態的原子快照）；來源讀取一次並驗 pin，全部編譯使用同一臨時快照。hash 和版本均非外部認證或可信時間戳；Python、檔案系統、工具及其輸出均為本機信任依賴，檢查不是通用對抗性 ELF parser。

## 證據

完整 BIN 長度 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，基址 `0x8000`；`0x10408` 六 bytes `03c521058280`。靜態解碼 `0x139aa` 的 `efc0ffa5` 為 JAL rd=x1、target=`0x10408`。另核對 startup `0x186aa` bytes `97c1fe1f93816195`；設定 gp=`0x20004000`、witness=`0x20004052`。這是實驗配置，不是 live gp 或 RAM 實證。

Android clang/LLD 18.0.2，`rv32imac_zicsr`、`ilp32`、`-Oz`；下表 C11/C++17 均相同。各 case 對整個 section 強制精確比較，非僅比較不相等：

| case | 完整 linked bytes |
|---|---|
| 正常 | `03c521058280`（lbu；與 BIN 相等） |
| witness +1 | `03c531058280` |
| gp +1 | `03c511058280` |
| 二者同 +0x100 | `03c521058280`（相同 delta，絕對位置不同） |
| PIC | `1745ff1f0345a5c48280` |
| no-relax / no-relax-gp | `37450020034525058280` |
| signed-char 負例 | `038521058280`（lb，不是 lbu） |
| missing | undefined hidden witness，連結必須失敗並核對診斷 |

Object 檢查唯一 leaf 與函式完整範圍、witness 的 GLOBAL/HIDDEN/UND、relocation section 的 sh_info 與 symtab link；逐筆驗證 HI20/LO12_I 或 PIC PCREL_HI20/PCREL_LO12_I 的 offset、type、精確 symbol index 和 addend，兩筆 RELAX 必須引用 null symbol，PIC anchor 必須 LOCAL。Final ELF 檢查 section VMA、檔案完整範圍、可執行 PT_LOAD 檔案與記憶體映射、完整 bytes、函式 symbol 的 section/大小/連結、gp 與 witness 的絕對 symbol。測試對 object relocation、symbol、section、ELF mapping、bytes、來源及診斷做定點 mutation 並核對各自錯因，亦在 `-O` 運行。

相同 bytes 不證明實際執行時 gp、witness 的位置或 RAM 值；呼叫路徑、硬體行為及完整韌體整合均未驗證。其他工具鏈可能產生不同結果。
