# V4.1.60 純 C 阻礙：局部量化清單

這是 formal `src` **實際基線**的靜態量測，不是候選 experiment 替換後的結果：本實驗替換數為 **0**。以 reviewed `v4160-formal-pure-c-blockers-turn/snapshot.json` 的固定 SHA-256 作本機 pin，只讀經核驗 bytes，自行分析，不 import/exec 舊 helper。結果 `result.json` 包含逐個 gap 與逐個 asm 命中。`passed` 恆為 false，exit 1：不是純 C 完整性、構建成功、映像等價或可燒錄證明。

* 251 個 `src/native` C/C++/header/fragment 檔案，包括 86 個 `.inc`；212 檔有 4,689 個 asm 詞法命中（不是展開後指令數或 unit 數）。
* `opaque_allowed_gaps.c` 有 31 個陣列、共 121 bytes；陣列不代表還原原始型別或行為。範圍由 symbol 地址及陣列長度得出，半開區間。
* `full-image-payload.json` 的兩個半開區間：`[0x14056,0x14c8a)` 3,124 bytes，SHA-256 `7f08b85b4d53b734bcb01054f2c6b5e109994e21c6fe695debf57333d9be9983`；`[0x1a69c,0x1a6a0)` 4 bytes，SHA-256 `03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4`。各自檢查 JSON 宣稱 hash、長度以及與 pin 的 decoded BIN 相應 bytes 相等；BIN 映像基址 `0x8000`。這不是語意實作。
* 構建支持 witness：`scripts/verify-source-aggregate.py:42`、`scripts/verify-source-layout.py:27` 使用歷史 object 做 mapping；`scripts/verify-conditional-full-payload-link.py:150-174` 生成 assembly byte provider；`scripts/verify-source-layout.py:54-57,102-110` 有七個數值 link witness（strict undefined）。`scripts/source-ota-epilogue.py:176` 直接引用 fragment。這些路徑作靜態證據，非執行或完整依賴圖；更詳細分類見 reviewed inventory。

詞法掃描刪除反斜線換行並遮蔽註解、字串與字元常值，再找 asm token 接可選 volatile 及 `(`；行號為拼接後邏輯行。包括 inactive branches，沒有 macro 展開、條件求值、include 歸屬或完整 C/C++ preprocessor/parser；不涵蓋 raw strings、間接宏、其他編譯器特性。清單只覆蓋指定檔案類型和 witness，**不聲稱完整**。manifest、native path set、參考 BIN 及所選 scripts 用 reviewed pin 核驗，讀兩次但非原子快照，假設無並行修改、信任本機 OS/Python；pin 不是外部 provenance 證明。不讀取、不修改舊 experiment 執行產物或硬體。

重播（probe 預期 exit 1，測試 exit 0）：

```
python -B experiments/v4160-pure-c-blockers-scope-turn3/probe.py
python -O -B experiments/v4160-pure-c-blockers-scope-turn3/probe.py
python -B experiments/v4160-pure-c-blockers-scope-turn3/test_probe.py
python -O -B experiments/v4160-pure-c-blockers-scope-turn3/test_probe.py
```

測試對已驗證真實 bytes 在記憶體變更 gap 長度及地址、payload 邊界和 bytes（含重算 hash），也測試真實 `.inc` 的 asm 插入和註解/字串排除；不依靠外層 hash guard 才偵測 semantic drift。
