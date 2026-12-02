# A968 隔離 pin 與 linked-byte 續試

**未完成完整 original-TX 建置**。只操作本目錄副本，未執行韌體、模擬器或硬體；無刷寫結論。

`run-01/verified-diff.json` 在更新 pin 前重新比較本次 C/C++ aggregate 和前次保存的基線：各 6266 selected sections / 73672 bytes，layout 相同，基線 digest `dcd95ced1b18f7621ef0024aa83ba5b04074fc6056e7ae32b679143e33b88cba` 匹配原 pin；新 digest 均為 `e3df31f5172384730127d87cf6c613f511c3f534c27ddbbe83b7c781edf7e9b9`。非空 allocated section 僅 A968 有差異，兩個新 RELA 是 `state_byte` 的 HI20/LO12_I，addend 0。`advance.py` 嚴格核對兩模式、內容及 relocation 後，才在副本同步 selected prelink digest 和兩處 compact mapping SHA，沒有停用摘要守衛。

先前手動續試 `retry.json` 忘記同步 mapping SHA，故被 `Pinned compact mapping changed` 拒絕；`retry-2.json` 修正精確 pin 後在 strict link 拒絕。LLD 對 hidden extern 輸出 `undefined hidden symbol: state_byte`，原 parser 只辨認 `undefined symbol:`。副本改為**必須恰有一個 hidden `state_byte`**，仍以原 exact-set 檢查合計八個 witness；不接受額外或替換項目。`retry-3.json` 到達下一道 `Relocated section bytes differ`，保留原 linked digest guard。`linked-checks.json` 對 C、C++ 分別實測 strict stderr 清單及三種記憶體診斷突變；以相同 diagnostic layout 與 witness 連結，絕對符號和 LUI/LBU 指向 `0x2000bed1`。兩語言 A968 linked bytes 為 `37c50020034515ed3335a0008280`，原映像基址 0x8000 的 `[0xa968,0xa976)` 為 `17150020034595563335a0008280`，不相等。這直接解釋為何不能更新 linked pin；實際 builder 在 C 模式該處即停止，C++ 是獨立診斷 link，非 builder 已完成。

`witness-checks.json` 另有獨立 leaf 錯誤地址及指令變異負例。`guard-checks.json` 保留來源、manifest 和 inventory 負例。差異工具只比較非空 allocated section 的內容、大小、type、flags 及依名稱正規化的 RELA；不保證其他 section metadata、符號屬性、整個 ELF、PIC 或執行語義等價。基線物件來自先前實驗，未認證工具鏈、所有腳本或並行變動；診斷 witness 不證明 RAM ownership。後續 image、coverage、conditional link 與硬體均未驗證。

## 目前安全限制（取代下列歷史重播流程）

`continue-first-retry.py` 和 `retry-parser.py` 亦無條件停用，避免修改既有 run；其內容僅供歷史參考。`advance.py` 已停用：原先依賴 `assert` 且直接逐檔修改 pin，尚未完成完整 preflight、隔離 staging 和失敗回滾；不得用它更新 pin。歷史 `run-01` 是唯讀證據。`check-witness.py` 的第三個參數及 `verify-linked.py` 的第二個參數必須是本實驗下全新直接子目錄；它們不再寫入輸入 run。`verify-linked.py` 假定輸入含原本的 `retry-output-3`，並非任意新 probe 的通用流程。

執行離線安全測試：`python -B experiments/v4160-a968-pinned-build/test-safety.py`（也可加 `-O`）。測試涵蓋新輸出目錄 preflight，並非完整正向連結；不執行 linker 或韌體。每個 recognized undefined 符號必須恰出現一次。診斷檢查拒絕含 `error:`、`fatal:`、`fatal error:`、`failure:` 等已辨識標記的未分類錯誤，不能保證拒絕所有未知格式。輸出及輸入檢查不防範並行的惡意篡改（包含檢查與使用間的路徑替換）；只適用可信、隔離的工作目錄。下方為歷史流程，**目前不能完整重播**；尤其 advance 不會執行 builder，必須先完成安全的 pin 更新實作。strict linker 錯誤新增檢查仍需以真實工具鏈驗證。

## 歷史重播（目前不可完整執行）

在乾淨副本中使用相同目錄名稱 `run-01`（不可覆蓋現有結果），從 repo 根目錄：

```powershell
python -B experiments/v4160-a968-pinned-build/probe.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin' --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin --work experiments/v4160-a968-pinned-build/run-01
python -B experiments/v4160-a968-pinned-build/check-witness.py experiments/v4160-a968-pinned-build/run-01 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin' experiments/v4160-a968-pinned-build/witness-new
python -B experiments/v4160-a968-pinned-build/advance.py
python -B experiments/v4160-a968-pinned-build/verify-linked.py experiments/v4160-a968-pinned-build/run-01 experiments/v4160-a968-pinned-build/linked-new
```

更新版 probe 預期仍在舊 prelink pin 退出非零；歷史 advance 曾同步副本 pin 並記錄 linked digest 拒絕，但現已停用，故目前無法以這組命令重播至 linked guard。需要先前 `v4160-a968-prelink-diff/objects` 基線和原 repo 指定輸入；輸出均在實驗副本。
