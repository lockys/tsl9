# 九 leaf exploratory build（已停用，非正式整合）

`probe.py` 目前 hard fail-closed：正常及 `-O` 均在讀取輸入、載入外部 Python、建立輸出或執行任何工具之前，以 stderr JSON `passed:false` 說明 disabled 並 exit 1；不覆寫任何既有 run。CLI 參數錯誤或 `--help` 由 argparse 處理，**不保證 JSON receipt**；Python 啟動失敗等也無法保證 receipt。原 guard 和 nonleaf protection 未修改，停用不代表它們已通過。

## 歷史證據限制

`run-normal-03`、`run-O-02` 的修改後 child **自報** C11、C++ 各 149 個 inputs、72 aliases、16 unresolved，以及 exit 0；不能據此證明實際各 149 個不同 source/object 或確切 linker inputs。實際 build objects 已不存，`build-inventory.json` 只是當時留下的 hash。child 成功不是原 guard 通過，也不是正式 build 核准。compact map 未證明歷史來源、原址、relocation、witness/gp 或硬體行為。

`argv.jsonl` 只記錄 aggregate `run` helper，並非所有 OS 呼叫；resource-dir 等不在範圍。`run-normal-01` 的 argv JSON 損壞、`run-O-01` 少一筆 clang：兩者均為 **historical unusable**，不可作完整 argv 證據。所有既有 runs 和歷史 reports 均保留原狀，不改寫；包括其他 runs 也不因此取得完整性證明。

## 重新啟用前提

必須先實作及驗證：輸入及祖先、工具路徑和 resource-dir 的 symlink/reparse 保護；外部 Python 只對已 pin 的同一 bytes compile/exec；嚴格擷取實際 argv，按語言交叉核對 pinned expected manifest，證明 149 個 distinct source/object 與確切 linker inputs；cleanup 前驗證檔案 size/hash、child report schema 與正確 input。僅 wrapper trace 不得宣稱涵蓋所有 OS 呼叫。所有正常 stage output 前的錯誤應以 stderr JSON false 回報，仍須 no overwrite。以上尚未完成，所以執行仍停用。

信任 Python、OS、檔案系統及工具；path 檢查與使用之間存在競態，不能聲稱 race-safe。inventory 不涵蓋 ACL、hardlink、alternate streams 等。工具或本地 pin 不是獨立授權。

`make_patch` 對所有 old/new bytes 檢查：非空而無結尾 LF 時，以 `ValueError` 拒絕（訊息 `old file lacks final LF: <name>` 或 `new file lacks final LF: <name>`）；空 bytes 有效。另外拒絕 NUL、未緊接 LF 的 CR 和無效 UTF-8；路徑只接受相對 POSIX 路徑，每個 component 限 ASCII `[A-Za-z0-9_.-]+`，不可為 `.`、`..`、空字串或以 `-` 開頭。diff 保留 LF/CRLF；新增空檔使用 Git diff metadata，因此需用 `git -c core.autocrlf=false apply -p1` 重播，不保證一般 `patch` 支援新增空檔。合成 fixture 測試新增 leaf、不同位置修改、CRLF 和空檔，重播後比較檔名與 bytes SHA-256；並測試不安全內容及路徑被拒絕，以及新增檔已存在時 Git apply 失敗且內容不變。這些僅為合成 fixture，不是實際 nine tree 的重播或整合證明。歷史 patch 不會被更改或執行。

`load` 測試只以暫存腳本和 mock bytes 驗證正確 pin 執行已驗證 bytes、錯誤 pin 不 exec；不載入實際外部 Python 依賴。disabled main 測試攔截 child 和依賴載入，檢查無 stdout、無新輸出。另有既有 manifest 的唯讀格式 roundtrip，並非 nine tree 驗證。測試信任本機 Python 和 Git；不執行目標硬體。

```
python -B experiments/v4160-nine-leaf-build-attempt/test_disabled.py
python -O -B experiments/v4160-nine-leaf-build-attempt/test_disabled.py
```

上述命令不執行 `test_negative.py`：該既有測試會載入實際 pinned 外部 Python，並非本次安全測試範圍。
