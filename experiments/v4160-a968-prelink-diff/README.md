# A968 prelink 唯讀差異診斷

未修改或放寬守衛，未執行韌體、模擬器或硬體。`diagnose.py` 僅讀取現有 ELF、mapping 與 parser，輸出 JSON 到 stdout；`result.json` 是實測結果。以 `python -B experiments/v4160-a968-prelink-diff/diagnose.py` 從任意目錄重播，將輸出與 `result.json` 比較即可。依賴原 `run-01` 的 aggregate、mapping、ELF parser；輸入若變動結果亦可能改變。

## 結果

C/C++ 均選中 6266 sections、73672 bytes，layout 完全相同。基線選中 bytes SHA-256 為 `dcd95ced1b18f7621ef0024aa83ba5b04074fc6056e7ae32b679143e33b88cba`，恰與原 pin 相同；修改後均為 `e3df31f5172384730127d87cf6c613f511c3f534c27ddbbe83b7c781edf7e9b9`，故原 prelink SHA 守衛正確拒絕。

比較所有非空 allocated sections，包括不在 selected digest 的 sections、NOBITS 大小與 relocation，C 的 6312 個及 C++ 的 6313 個各只有一個差異：

| section | 大小（基線/實際） | 基線 prelink bytes | 實際 prelink bytes |
|---|---:|---|---|
| `.text.tsl9_state_leaf_entry_a968` | 14/14 | `17150020034595563335a0008280` | `37050000034505003335a0008280` |

基線無 relocation；實際有兩個 RELA，addend 皆 0、symbol 均為 undefined `state_byte`：offset 0 type 26 (`R_RISCV_HI20`)，offset 4 type 27 (`R_RISCV_LO12_I`)。兩種語言相同。完整逐項資料與 object SHA 在 `result.json`。基線為已編碼的 PC-relative 指令，候選使用待連結的絕對 LUI/load；prelink bytes 當然不同，這不證明其最終 linked bytes 或 PIC 等價。此結論僅限非空 allocated section 的內容、大小、type、flags 和以符號名稱及其 section 正規化的 RELA；零長度 section 不在比較範圍。此次四個物件的 RELA 均屬於所比較的非空 allocated sections，但腳本不保證其他輸入如此；亦未比較符號 value、size、binding、type、visibility 或所有 section metadata，不宣稱整個 ELF 或連結語義完全相同。

## 基線來源

`objects/` 的兩個基線物件由未修改的 repo `src`、`scripts` 與 `experiments/tsl9-tx-whole-inline` 複製到本目錄的暫時樹，以原本 `verify-source-aggregate.py --compact-map --source-tx` 和 run-01 同一 NDK 工具目錄建置，原始 metadata guard 與 aggregate guard 通過；建置產生的暫時樹及中間物已移除，只保留比較所需物件。重建時可將該三項複製到本目錄新建樹，對其 `scripts/verify-source-aggregate.py` 指定該樹以外的新輸出目錄；工具目錄記載於 `../v4160-a968-extern-witness/run-01/attempt.json`。基線 digest 符合既有 pin，並非工具鏈或全部輸入受該 pin 認證。

本結果不是完整連結或映像驗證，不建議更新 pin 或跳過守衛；最終重定位、PIC、原始位址及後續守衛仍需獨立證據。
