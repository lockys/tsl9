# turn7：部分 relocation 原始觀測（未完成）

本目錄的 `observe.py` 不匯入或執行舊 helper。以同次 fresh C11/C++17 original/split 物件列出結構合法的 SHT_RELA entries，保留完整 ELF section header、relocation 和 symbol 原始欄位、索引及檔案偏移。`raw_equal` 僅比較原始紀錄，不代表語義等價；另有省略索引與佈局的摘要，也不構成語義等價證明。未知 type 保留原始值並標記 `width: null`、`width_validated: false`；只檢查 offset 在目標 section 內，不宣稱寬度或語義有效。caller 精確檢查失敗時仍保留完整 raw observation 和錯誤；解析或來源 posthash 失敗則清除所有 mode 資料。執行方式：

```text
python -B experiments/v4160-105c4-all-reloc-observe-turn7/observe.py
python -O -B experiments/v4160-105c4-all-reloc-observe-turn7/observe.py
```

全局 `passed` 和 `all_relocation_checks_passed` 永遠為 false，exit 1。既有 turn6 的局部 caller 檢查結果不代表全 relocation 檢查通過。

固定計數基線取自先前 C/C++ `build/native-v1/{c,cpp}/read.log` section 清單，分別固定 SHA-256 並交叉比較；86 個 relocation section 合計 115 entries。對 fresh original/split 比較每節及總數，不是逐筆固定預期向量，也不宣稱超出結構解析與數量的 inventory 完整性。`symbol_check` 要求 target guard 和 `non_target_equal` 均通過；目前因原始符號差異為 false。

**未解決**：尚未實作完整跨物件 section 配對、local anchor / alias 映射、兩筆獨立固定預期差異的唯一精確轉換，以及全套 ELF mutation 負例。不得據此推論 relocation 等價或批准拆分。未執行目標程式或操作硬體。
