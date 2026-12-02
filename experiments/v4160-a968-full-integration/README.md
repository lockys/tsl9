# A968 全映像隔離整合嘗試

**尚未整合成功；沒有執行韌體或硬體。** 本實驗不輸出已驗證可刷寫的映像，也沒有完成 C/C++ 完整映像或逐 byte 比較。

## 本次結果

`run-guard-specific-01/` 為更新後的新 work：複製、更新及還原 guard 均通過，三個負例均核對到各自預期的錯誤訊息；builder 仍以 `Unexpected unresolved inventory` 返回 1，未執行韌體或硬體。詳見該目錄的 `guard-checks.json` 與 `attempt.json`。

`run-snapshot-02/` 是先前實測副本（`run-snapshot-01/` 是加入 inventory 負例之前的同一 builder 嘗試）。`probe.py` 先讀取並驗證參考檔的長度及固定 SHA-256，再將該次讀到的 bytes 以獨占建立方式寫入 work 的 `reference.bin`，傳給 builder，而不是傳原始路徑。實測快照為 76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；builder 實際命令見 `attempt.json`。這不是防止其他同帳號程序事後改寫快照的機制。

先複製 `src`、`scripts`、TX 實驗，然後在副本上呼叫既有 `metadata()`，再僅於副本替換 A968、同步該來源 manifest hash 與 manifest pin。`guard-checks.json` 實測：複製後 guard、更新後 guard、還原後 guard 均通過；來源、manifest、額外 `.c` inventory 三個負例分別被 `Source hash changed`、`Pinned source build manifest changed`、`Source inventory changed` 拒絕。檢查邏輯及其餘 manifest 內容未放寬。副本中的 guard 程式本身並非由外部信任根認證。

`input-sha256.json` 是複製的輸入摘要紀錄，**不是**其他 builder inputs 的認證：包括 scripts、TX 實驗、manifest 範圍外檔案與工具鏈。manifest guard 僅涵蓋其明確檢查的檔案及條件；工具鏈亦未納入摘要。事後將摘要中 433 個檔案與原工作樹比較，均相符；這只證明比較時的內容相同，不是整個工作樹或並行變動的完整證明。

隔離 C 將 `ENTRY extern` 改為 `ENTRY`，builder 越過了重複 extern 編譯錯誤，但返回 `Unexpected unresolved inventory`。對 `run-snapshot-02` 既有 aggregate 物件作唯讀符號檢查，C 與預期 80 個 unresolved 相同，C++ 多出 `state_byte`（81 個）：在此上下文 `ENTRY` 對 C 展開為空、對 C++ 展開為 `extern "C"`，故 C 意外在 `.sbss` 定義該 byte，C++ 則保留未定義引用。C 的 guard 通過不代表資料位址正確。兩者皆有指向此符號的 relocation；下一步需在兩種語言均使用真正的外部宣告、精確更新隔離副本的 unresolved 契約並於連結時有證據地綁定 `0x2000bed1`，再處理 leaf 專屬 PIC。這些修正及完整映像比較尚未完成。完整 stderr 與命令在 `run-snapshot-02/attempt.json`；先前 `run-guard-sync/` 保留重複 extern 編譯錯誤。

另以 `probe.py` 本身作為錯誤參考輸入，驗證大小或 SHA-256 不符時拒絕，且未建立 `run-invalid-ref-01/`；重用已存在的 `run-snapshot-02/` 也被拒絕。原始來源與 manifest 未修改。

## 重播（Windows，從 repo 根目錄）

選擇本實驗目錄下一層**尚不存在**的 work 子目錄；不得覆蓋既有結果：

```powershell
python -B experiments/v4160-a968-full-integration/probe.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin' --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin --work experiments/v4160-a968-full-integration/choose-a-new-work-name
```

完整背景及單 leaf PIC 結果見 `../v4160-a968-pure-c/integration-report.zh-TW.md`。既有 builder 依賴 opaque original spans 等輸入，並非完整原始碼重建；本實驗沒有事後替換 A968。
