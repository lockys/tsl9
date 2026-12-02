# 七 leaf / 六 leaf object delta（診斷，未接受）

離線比較六 leaf `run-01` 與七 leaf `run-normal` 的 C、C++ unplaced 和 aliases，各四對；`delta-v1.json` 為所選欄位的多重集差異及八個 object、既有 ELF parser 的 SHA-256 identity。pins 只是本次選定的身分，不是外部信任根。輸出只能是本目錄下不存在的 JSON 檔，不覆寫既有檔案。無韌體或硬體操作。

可比較：每個 section 的名稱、type、flags、address、size、alignment、link/info、entry size 和原始 bytes（NOBITS 無 bytes）；每個 symbol 的 value、size、type、binding、visibility、other、section index/name、symbol table；每個 RELA 的 section、owner、offset、type、addend 及目標 symbol 的所選欄位。不保留 symbol table entry index 或 relocation 的目標 symbol index；相同欄位的重複 symbol 無法區分。section 記錄不保留自身 index。保留重複項的數量；每側重名 section 名稱及數量另列。raw section 包含 symtab/strtab/relocations，section index 和 link/info 亦未正規化，所以大量差異可能僅是索引或編排變動，不能自行認定為程式語意改變。parser 只支援 ELF32 little-endian RISC-V 和 RELA；無法提供 source-level 個別記錄來源、最終 placement/relaxation、執行期行為或 delta 是否合理。section file offset、name offset 與 ELF header 其餘欄位不在多重集比較；完整檔案 identity 仍涵蓋它們。owner 是 ELF section 名稱，非 source object 的可證明 origin。

實測四對均不等；沒有重名 section。以 six-only / seven-only 多重集數量計：

| 對 | sections | symbols | relocations |
|---|---:|---:|---:|
| unplaced C | 4633 / 4634 | 15896 / 15900 | 4626 / 4630 |
| unplaced C++ | 4634 / 4635 | 15896 / 15900 | 4626 / 4630 |
| aliases C | 4633 / 4634 | 15920 / 15924 | 4643 / 4647 |
| aliases C++ | 4634 / 4635 | 15920 / 15924 | 4643 / 4647 |

大量記錄可能源於 ELF 索引連鎖變化；尚未逐項歸因，上表不是接受或歸因。完整內容見 JSON。沒有建立合理 delta 白名單。

```sh
python -B experiments/v4160-seven-leaf-object-delta/diagnose.py --output experiments/v4160-seven-leaf-object-delta/delta-NEW.json
python -B experiments/v4160-seven-leaf-object-delta/test_diagnose.py
python -O -B experiments/v4160-seven-leaf-object-delta/test_diagnose.py
```
測試在記憶體中篡改非 D754 text section 一個 byte，驗證 identity baseline 拒絕且 section 多重集偵測差異；不修改來源 object。
