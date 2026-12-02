# Six-leaf fresh rebuild（離線中間物件）

在全新系統臨時目錄複製 `v4160-six-leaf-aggregate/run-01/tree` 全部 439 個檔案，檢查內容 inventory 後，在副本執行其 `scripts/verify-source-aggregate.py --compact-map --source-tx`。其輸出位於副本以外、同一臨時目錄下的全新 `out`；不直接執行原 probe，也不寫原 `src` 或既有 run。複製前後以 `lstat` 檢查輸入 tree 根、repo root 至 tree 根各祖先及子項；副本檢查臨時目錄根至 tree 根及子項，拒絕 symlink、Windows reparse point 與特殊檔。路徑必須位於各自的 lexical boundary，跨磁碟或 boundary 外拒絕；不檢查 repo root 或系統臨時目錄之上的祖先。臨時目錄完成後刪除。這些檢查不是原子操作，不抵禦並行變動；腳本及依賴均須信任，這是目錄隔離而非 OS 安全沙盒。三個工具執行檔按原 run receipt 固定 hash，另固定實際選用的 llvm-readelf（本機 `.exe` SHA-256 `5bb69ac14e2e14d26516249f84ab94bf520812c156ae30618e0b094208d79a39`）。此為本機觀測的身分 pin，非外部簽章；Python、LLVM resource directory 等工具鏈環境仍須信任。

`tree-inventory.json` 是本次對既有 tree 全檔案（含 scripts、source、manifest 等）的觀測快照，`probe.py` 固定其 SHA-256；複製前後必須完全相同。它不是獨立的歷史信任根，也不證明這些 source 是當年產生 object 的實際輸入。tree 內原 manifest 的 179 source pins、131 native units 由原 scripts 檢查；本次沒有執行 generator guards，也沒有 source transformation。此前 aggregate probe 從原來源拆分六 leaf 並修改 manifest/scripts；本實驗從已拆分的 run-01 tree 重建，**沒有重跑該 transformation 或證明其歷史 provenance**。

`result.json` 是一次實測：C11/C++17 各連結 146 個 link inputs（不是 146 個獨立編譯的 objects；`transport-frame` 在 `--source-tx` 下由 TX composite 取代），72 aliases、14 undefined；四個 fresh 輸出與 `v4160-six-leaf-image-real/probe.py` 的 six object pins 對應的既有輸入，逐 byte 完全一致（差異 0）：

| object | SHA-256 |
|---|---|
| unplaced C | `23487ceb83acf8b34a9748d6731e55c332dc0de347e03849e2023d49b14f961e` |
| alias C | `9a5368213d2e66aa87b9d79de0915808d4c372925b5ed3691f341b36d888a19e` |
| unplaced C++ | `f082f6664f0bf544cb139f6a2aff2fdf741a305c5d542b1923e5005e680b705f` |
| alias C++ | `206ff24c6a2a6f85cb701391f7b6860cad70d3896cb3417f701864b8d0f50000` |

這是本地一次 fresh source→object 實驗及 object 身分的獨立比對，不是既有 object 歷史生成過程證明。未忽略任何 byte，不依賴 section normalization；若有差異程式列出實際兩側 hash、大小和不同 byte 數並失敗，不宣稱語義等價。image 階段的工具信任鏈不同，不能由這次工具 pins 推定；並未重跑 six image、證明執行行為或完整純 source image；無韌體／硬體執行，不可刷寫。

重播（stdout 是收據；不指定既有 run 為輸出）：

```sh
python -B experiments/v4160-six-leaf-fresh-rebuild/probe.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
```

測試：`python -B experiments/v4160-six-leaf-fresh-rebuild/test_probe.py`（也可加 `-O`）。測試用 mock 模擬 reparse point 和特殊檔，真 symlink 測試在無建立權限時明確 skip。

不覆寫既有收據；若要保存新收據，重導到全新檔案。hash pin 是身分檢查而非外部信任根。
