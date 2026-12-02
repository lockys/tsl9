# 0xd4e0 fresh split object 觀察

在隔離暫存目錄中，使用固定的原始單元、標頭、工具與 manifest 輸入，分別 fresh 編譯 C11／C++17 original 和記憶體內刪除目標函式的 split。比較要求目標 allocated section 僅從 split 消失，其餘 allocated sections 的名稱、type、flags、size、alignment 和完整 bytes 一致；測試包含實際 ELF byte、flags、缺少／新增及重複 section 負例。

原始單元**含 inline assembly**。此檢查不包含替代 leaf object、所有 symbol／relocation、完整 linking、RAM provenance 或整個映像；不是正式純 C 重建或整合批准。本地 pins 僅為回歸錨點，宿主、工具鏈及非原子快照仍是信任邊界。未執行目標韌體或操作硬體。

```text
python -B experiments/v4160-d4e0-split-object-turn14/test_probe.py
python -O -B experiments/v4160-d4e0-split-object-turn14/test_probe.py
```

局部條件成立時 `local_checks_passed` 可為 true；全域 `passed` 固定為 false，程式以 exit 1 結束。
