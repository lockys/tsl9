# 105c4 fresh symbol 分類（隔離）

`observe.py` 在同次 fresh original／split 建置後分類原始符號，保留每個 entry 的原始欄位和索引；section 結構或內容不一致時不將其符號視為已配對。`test_classify.py` 檢查逐側 inventory accounting 和實際 ELF 記憶體 mutation。mapping symbol 分類只適用於普通 section，target section 中仍有項目未分類。

`result.json` 是檢查器後續強化**之前**產生的歷史結果，不是現行版本的驗證收據；不應據此宣稱分類已核准。重新執行只作當次觀察，本地 pin 並非外部信任根，工具、宿主與非原子快照仍是信任邊界。此分類不證明完整 symbol／relocation 等價、正式整合或映像重建；全域 `passed` 保持 false、exit 1。

```text
python -B experiments/v4160-105c4-symbol-delta-classify-turn10/test_classify.py
python -O -B experiments/v4160-105c4-symbol-delta-classify-turn10/test_classify.py
```
