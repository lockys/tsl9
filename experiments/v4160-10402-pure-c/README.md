# V4.1.60 `0x10402`：隔離純 C leaf

離線實驗，未執行韌體、模擬器或硬體；沒有整合、提交或推送。`leaf.c` 以 C11/C++17 讀取 hidden `extern volatile unsigned short witness`，C++ 使用 C linkage。`CHAR_BIT`、大小及 `USHRT_MAX` 有編譯期斷言；section、visibility、used 是 Clang 擴充。signed short 為負例。沒有內嵌組語或硬編碼指令。

## 重播

需要 Python 3、原 BIN 和 Android NDK LLVM（預設 NDK 27.1.12297006，可用 `--ndk-bin`）。輸出必須是本目錄內不存在的目錄，失敗可能留下部分結果，絕不覆寫；例如從 repo 根目錄：

```sh
python -B experiments/v4160-10402-pure-c/probe.py --out experiments/v4160-10402-pure-c/my-run
python -O -B experiments/v4160-10402-pure-c/probe.py --out experiments/v4160-10402-pure-c/my-run-O
python -B experiments/v4160-10402-pure-c/test_probe.py
python -O -B experiments/v4160-10402-pure-c/test_probe.py
```

**歷史收據警告：** `run-first` 是探索時 PIC 預期錯誤而 fail-closed 的部分輸出；`run-second`、`run-optimized` 及舊 `review-replay-*` 是歷史隔離實驗，舊的 `passed: true` 僅代表當時的 isolated 檢查，未受最新 guard 約束，不可當作現行機器收據或整體成功。現行收據可由 `schema: isolated-leaf-v2`、probe SHA 與 `passed: false` 識別；仍須核對產生時的程式和環境。測試各自新建臨時目錄，以相應 Python 模式重編完整矩陣並做 mutation，不依賴舊 run。任何必要檢查失敗均拋錯、非零退出；不以 Python `assert` 充當驗證，`-O` 亦有效。當隔離檢查全部完成時收據寫 `isolated_leaf_checks_passed: true`，但整體無條件 `passed: false`、exit 1：隔離檢查不證明完整韌體整合或執行結果。舊 run 收據為歷史記錄，不代表目前整體結論。

## 靜態證據與限制

完整 BIN 76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，基址 `0x8000`，原址六 bytes `03d501058280`。參考 BIN 中 PC `0x10470` bytes `eff03ff9` 解碼為 JAL、rd=x1、target=`0x10402`。也核對 startup `0x186aa` bytes `97c1fe1f93816195`；實驗設定 gp=`0x20004000`、witness=`0x20004050`。這些是靜態證據及條件，不證明執行時 gp、RAM 內容、可存取性或對齊狀態。

Android clang/LLD 18.0.2、RV32 `rv32imac_zicsr`/`ilp32`、`-Oz`，實際使用 LLD `--relax --relax-gp`；C11 與 C++17 的完整 section bytes 均逐 case 強制精確比較：

| case | 實際 bytes |
|---|---|
| unsigned 正常 | `03d501058280` |
| witness +2 | `03d521058280` |
| gp +2 | `03d5e1048280` |
| gp 與 witness 均 +0x100 | `03d501058280` |
| PIC | `1745ff1f0355e5c48280` |
| no-relax / no-relax-gp | `37450020035505058280` |
| signed short | `039501058280` |
| missing witness | 連結失敗，核對 undefined hidden symbol 診斷 |

相同位移可以產生相同 bytes，不足以證明絕對地址或 runtime 條件。每 case 記錄命令、linker script、object、readelf、反組譯及成功連結的 ELF；檢查 object section、完整函式範圍、hidden undefined witness、relocation 的 target、symtab、type、offset、symbol index、addend 與 relax；linked ELF 驗證 alloc section 的 32-bit VMA/檔案 bounds，以及其他 alloc section 與 `.leaf` 的 VMA/檔案範圍不重疊（並非所有 section 兩兩不重疊）；唯一 VMA 相交的可執行 PT_LOAD 須完整覆蓋並正確映射 `.leaf`，其他 PT_LOAD 的檔案範圍亦不得與 `.leaf` 重疊，即使 VMA 不同。另檢查完整 bytes、函式 symbol、gp 和 witness 的 symbol 身分。測試對實際 ELF bytes、PT_LOAD 映射、symbol、relocation、來源及缺失診斷等做定點 mutation，並驗證拒絕原因。

收據記錄來源及 probe SHA、Python 模式與工具完整版本；來源讀取一次並以 SHA 固定後複製編譯。工具、Python、檔案系統與讀取期間無並行修改均是本機信任假設；這不是通用對抗性 ELF parser 或外部認證。未驗證呼叫路徑是否執行、硬體行為或完整韌體整合；那些不是本隔離檢查的成功條件。
