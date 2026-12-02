# 105c4：實際拆分物件的兩個 caller

此隔離實驗以受控來源與標頭快照，分別新編譯 C11、C++17 的 original 和記憶體內 split 單元。它比較 `.text.tsl9_feature_external_10944` 與 `.text.tsl9_feature_state_records_block_10bde` 的完整 section bytes，以及這兩個 section 的六筆預期 relocation。目標 symbol 的定義轉為 undefined 是限定的預期差異；HI20、LO12 anchor 和其他兩筆 relocation 的欄位均依固定預期檢查。

```text
python -B experiments/v4160-105c4-real-split-callers-turn6/test_observe.py
python -O -B experiments/v4160-105c4-real-split-callers-turn6/test_observe.py
python -B experiments/v4160-105c4-real-split-callers-turn6/observe.py
python -O -B experiments/v4160-105c4-real-split-callers-turn6/observe.py
```

觀測程式在局部檢查成功時回報 `actual_split_caller_reloc_checks_passed: true`；全局 `passed` 仍為 `false`，並以 exit 1 結束。測試對實際編譯的物件做記憶體 mutation。這只涵蓋兩個 caller，**不證明**其他 section 的 relocation、完整 symbol 表、link、source-to-image 或 runtime 等價；ordinary guard 未變更，拆分尚未批准。PIN 為本地回歸錨點，不是外部來源認證；工具、宿主、非原子快照與 TOCTOU 仍是信任邊界。未執行目標韌體或操作硬體。
