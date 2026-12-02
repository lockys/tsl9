# v4.1.60 三個 leaf：隔離整合嘗試

## 結論

**未完成正式整合，不應合併或燒錄。** 未降低或修改 aggregate gate。原版 gate 對 C、C++ 均成功；隔離候選版的兩種語言各編譯出 143 個 unit，但 gate 在處理 C 的 object 數量檢查時以 `Unexpected source unit count` 失敗，因而沒有進入 C 的 aggregate link，也沒有執行 C++ 的 aggregate link／alias gate。編譯成功不能算兩個候選 aggregate gate 成功。

另一個獨立的既有 fresh triple graph 診斷對 C/C++ 均觀察到所選 76,800 bytes 與 BIN 零差異，但它不是本次候選 manifest 的正式 gate，也不證明完整固件或 ABI。沒有接設備、提交、覆寫 BIN 或修改既有正式工作檔案。

## 重現

Windows，使用本機已安裝的 NDK 27.1.12297006 LLVM bin 目錄；設 `TOOL_DIR` 為該目錄，不要把私人絕對路徑寫進報告：

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
python -B experiments/v4160-two-leaf-offline/integration_attempt.py $env:TOOL_DIR
python -B experiments/v4160-two-leaf-offline/fresh_triple_graph_probe.py
```

第一個腳本建立非 git worktree 的系統暫存目錄，複製 `src/`、`scripts/`，其自身的預期寫入僅作用於副本與暫存輸出，結束即刪除。但它在核對雜湊前就匯入既有 helper，需信任這些 helper 及其傳遞匯入不產生額外副作用。它核對固定的主要輸入和輸出 SHA-256，再對原版與候選版分別執行：

```text
python -B scripts/verify-source-aggregate.py --tool-dir TOOL_DIR --out NEW_EXTERNAL_TEMP_DIR --compact-map
```

第二個既有 probe 不接受上面的 `TOOL_DIR`，而是使用其 helper 固定的本機工具路徑，因此該命令不保證在其他電腦重現。第一個腳本只在觀察到預期失敗時返回成功，這代表**重現失敗成功**，不是候選 gate 成功；原版詳細庫存數字來自該次 gate 輸出，而腳本本身僅斷言其退出碼與 `passed`，不逐項斷言這些數字。它固定了主要輸入、三個轉換後 leaf/owner 和 manifest/support 的雜湊；原 manifest 的完整 `files` 清單亦由原 build support 核驗。既有 helper 的部分匯入及編譯器 resource／依賴閉包並未完整固定或驗證可信來源，不能將這稱為完全可攜／供應鏈封閉重現。腳本固定為 Windows LLVM `.exe` 與 Windows 文字換行；不同平台產生的 manifest 雜湊可能不同，會 fail closed。

## 隔離副本的精確變更與固定來源

- `src/native/receive/state_leaf_reads.c`：使用固定的 `dual_owner_probe.split_source` 各刪除一次 AB72、B3DA 原 owner 定義，其他 bytes 不變。原 SHA-256 `28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487`；新 `e4d020e6060a35a8401928aa09d96007b3bb811003911efb1b5be4769c5b3ae6`。
- `src/native/receive/feature_state_records.c`：經既有固定的 105c4 helper 找到唯一 BLOCK 並刪除；原 `19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3`；新 `9078eb7416ee842691b8252179e080194cef32457f9db39527e8ec4a487c376a`。
- `src/native/receive/integration_ab72.c`：來自 `experiments/v4160-ab72-offline/candidate.c`，只改函數名稱為原 owner 導出名稱；新 `8801aebf32ce2db9f9b41d9e8ee834514fcaed936fde9ddca13b71181779052f`。
- `src/native/receive/integration_b3da.c`：來自 `experiments/v4160-b3da-offline/candidate.c`，只改函數名稱為原 owner 導出名稱；新 `ef55279df0269e40939f5f57057c54f060fa94879c68565cd59b160c91c138f4`。
- `src/native/receive/integration_105c4.c`：來自 `experiments/v4160-105c4-addrsig-remap-next/probe.py` 的固定 helper snapshot leaf；新 `e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff`。
- `src/source-build-manifest.json`：更新兩個 owner 雜湊，加入三個 leaf、三個 profile 與檔案雜湊；由 125 變為 128 個 native code units。原 `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739`；新 `5ef5ac97207bf6aef6357d0970905252462811b6c78333c5969567588d07fdaf`。
- `scripts/source-build-support.py`：只更新 manifest pin、檔案數 173→176 與 code unit 數 125→128；仍核對完整 inventory 和每個 source hash。原 `50d8e229a2f95128197a9dccd1a04c187ac98a192d911c74e20305d6e1d5fadd`；新 `033fbec0f500ad80d2a9744ea8e001b1b5ede4fb9526095bf903334f32e2e7ea`。
- 副本新增 `integration-layout.json`：僅記錄擬議位置與 witness，**沒有接到正式 layout 或 gate**：`.text.tsl9_ab72`→`0xab72`、`.text.tsl9_b3da`→`0xb3da`、`.leaf`→`0x105c4`；其 Windows 產物 SHA-256 `8dbac96976d071f4f4c0d3c16c9e4a34ce126c94be6e9e1cf76c3779922f3824`。正式 `src/compact-layout.json` 的 pin 和 gate 均未動。故這只是配置草案，不是正式 placement 支援。

精確轉換操作、其餘來源 hash 和 fail-closed 檢查見新檔 `integration_attempt.py`。工具 SHA-256：clang `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`；ld.lld `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`；llvm-objcopy `e5590a8f45e93f322f0829b91dbddb74e8c1eb91436d13161abc773aebf64469`。

## Profile 與 witness

沿用 manifest `queue-consumer-a0-a5` 的 C11／C++17、RV32IMAC+Zicsr、ILP32、`-Oz`、`-mno-relax`、固定暫存器及其他 flags；AB72/B3DA 增加 `-fpic -nostdinc`；105c4 增加 `-Dleaf=tsl9_feature_state_records_provider_105c4 -nostdinc`。這些是既有實驗的編譯假設，不代表已證明 ABI。

AB72 的 `tsl9_ab72_data=0x2000bee7`、B3DA 的 `tsl9_b3da_data=0x2000bef6` 只是數值 witness，非硬體 RAM 地址證明。未把它們設為正式符號供應者。105c4 leaf 無該兩筆 relocation。layout 與 ROM 座標亦尚未經本次正式候選 gate 連結驗證。

## 實際結果與 diff

| 執行 | C | C++ | 差異／限制 |
|---|---|---|---|
| 原版 compact aggregate gate | 成功：140 objects、72 aliases、7 undefined | 同左 | `passed=true`；`flashable=false`，不證明原座標或 relocation 語義 |
| 候選 compact aggregate gate | 143 個 unit 編譯；到數量 140 硬檢查失敗 | 143 個 unit 編譯；aggregate 未執行 | C 擋在 `Unexpected source unit count`；未產出候選 aggregate diff，不把它誤報成 0 |
| `fresh_triple_graph_probe.py` | isolated checks 成功 | 同左 | 6364 sections、76800 bytes、BIN byte diff 0；錯誤 105c4 predicate diff 1 byte；zero PT_LOAD，報告本身 `passed=false` |

Graph 所見三個目標 bytes 依 AB72、B3DA、105c4 順序為 `17150020034555378280`、`171500200355c5b18280`、`034535007115133515008280`。呼叫者位置分別觀察 `0x13af0→0xab72`、`0x13a2e→0xb3da`、`0x1094c→0x105c4`、`0x10be4→0x105c4`。該 graph 使用數值 witness、BIN 衍生預設 bytes，且非候選 manifest gate；未選取區段、完整依賴閉包、runtime、設備及可燒錄性均未證明。

要真正整合，需在不移除任何既有不變量下設計並審核 143-unit aggregate 的明確 inventory、兩個新 unresolved witness、三個 leaf 的 symbol/relocation/negative controls，以及正式 layout 的映射與獨立證據；然後重新執行兩種語言的完整正式 gate。單純把 `140` 改為 `143` 或將 witness 靜默加入允許清單不足以證明功能保留。
