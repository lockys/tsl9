# 八 leaf image snapshot 可行性（離線，不啟用 image）

此原型只針對停用的 `v4160-eight-leaf-image/probe.py` 中 `OBJECTS` 清單的 four/six/seven/eight 共 16 個本地 ET_REL 做個別 `ld.lld -r`，不是 image link、audit、來源認證或韌體執行。每個物件先檢查完整祖先和末項的 lstat（拒絕 symlink/Windows reparse 和不符類型），一次讀入 memory、核對舊 probe 本地 SHA pin、exclusive create 臨時檔、比較實際 bytes；link 前後再次比較，LLD argv 僅使用 snapshot。無法建立或驗證即失敗。輸出 JSONL 只有來源及 snapshot 名稱/SHA、工具身份 SHA、argv、stdout、stderr、返回碼及輸出 SHA。收據是程序報告，不是 LLD 的 OS-level read attestation。snapshot 與輸出會在執行結束刪除。

工具選擇明確 `--tool-dir`，對目錄、末端 exe 和全部祖先同樣 lstat，記錄工具 SHA 與 `--version` stdout；不認證工具。輸出檔不提供給其他工具。pins 僅本地觀察、不是外部批准。信任 OS、Python、LLD、其動態依賴及暫存目錄，並假設檢查和使用間無並行修改；這只是檢查 link 前後的 snapshot bytes，無法證明 link 期間未被瞬間修改後還原，也不防惡意 OS 或 hardlink。`-r` 測試不論證 image 布局、語義或可刷寫性。

## 舊 Python 執行依賴靜態清單與 fail-closed

讀取 `v4160-eight-leaf-image/README.md`、停用 probe、seven/four image README；沒有執行任何舊 probe 或舊 Python。從停用 probe 靜態讀到以下歷史不可達路徑（不是完整閉包）：

* Python children：`v4160-six-leaf-aggregate/audit.py`、`v4160-seven-leaf-aggregate/audit.py`、`tsl9-tx-whole-inline/verify.py`；後者讀取旁邊 `tx.c` 並啟動工具。six audit 以 `__file__` 相對定位 four aggregate audit，再 `runpy` work tree 的 `elf32.py`；seven audit 同樣載入 six audit 和其 work tree parser。four audit 又載入 `v4160-a968-b3e4-pic-aggregate/audit.py` 和 work tree parser。
* 直接 `runpy`：`v4160-four-leaf-pic-link/probe.py`、`v4160-four-leaf-relax-ab/probe.py`、four work tree `elf32.py`、`scripts/verify-tx-branch-images.py`。four link probe 還有 subprocess audit 和 parser；relax probe 載入 OLD probe、可啟動 OLD Python subprocess、載入 parser 和 LLD。分支可能依 argv 和路徑改變。
* 舊 wrapper 以 `sys.executable -B [-O] -c` 執行，手動改 `sys.path[0]` 和 argv 再 `runpy.run_path`；直接 child mode 不代表 descendants mode。腳本可能讀自己的 `__file__`、父目錄、工作目錄、相對路徑或自行 exec/啟動 interpreter；僅搬 entry 檔會改變解析或重開未 snapshot 依賴。interpreter、stdlib、環境與動態載入亦未封閉。尚未確定完整遞迴 Python/data/tool 依賴與所有寫入，因此舊 image 路徑仍 fail-closed；本原型完全不執行上述任何舊腳本，不試圖解除其停用。

## 重現與驗證

在 repo 根目錄：

```
python -B experiments/v4160-eight-leaf-image-snapshot-feasibility/test_probe.py
python -O -B experiments/v4160-eight-leaf-image-snapshot-feasibility/test_probe.py
python -B experiments/v4160-eight-leaf-image-snapshot-feasibility/probe.py --tool-dir C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin
python -O -B experiments/v4160-eight-leaf-image-snapshot-feasibility/probe.py --tool-dir C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin
```

`expected-manifest.json` 的 16 項由停用前舊八 image probe 中的 `OBJECTS` 歷史固定值靜態獨立轉錄（該值也是本地觀測，不是歷史簽章或外部認證）；fixture 自身 SHA-256 固定為 `6faeec1ea938fafd0c70b9d999566a0336bd664ef4f7514845c943ff9df613c5`。測試不從新 probe 的 PINS/GROUPS 推導 expected。測試包裝 `subprocess.run` 執行真正工具，以實際 argv、main 輸出及每次 link 前後的 snapshot SHA 檢查 16 次 link；另以同一檢查器拒絕來源替換、錯誤 snapshot、重複與缺少 link。單次 link 注入非零返回碼及 stdout/stderr，檢查 main 立即失敗並保留完整錯誤；另在真實 link 後持續修改 snapshot，檢查立即拒絕。測試使用新暫存目錄，不讀取以下舊收據；可用 `SNAPSHOT_TEST_TOOL_DIR` 指定 LLD 目錄，若工具不存在則明確 skip 整合測試。

`normal.jsonl`、`optimized.jsonl` 為先前各 16 次真實 link 成功收據，LLD 18.0.2；當時負例兩模式皆通過：來源變異/pin mismatch、重複、缺檔、relative escape、已存在 snapshot、snapshot bytes 不同。symlink 負例本機因 Windows 建立權限不足 skip；guard 實作仍拒絕 lstat symlink/reparse，並未聲稱實測通過。測試使用顯式例外而非 assert。本機沒有執行 firmware、hardware 或完整 image。
