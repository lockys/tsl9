# 八 leaf tree delta：離線觀察，FAIL-CLOSED

比較 `v4160-seven-leaf-aggregate/run-normal/tree` 與 `v4160-eight-leaf-aggregate/run-work-01/tree`。baseline 440 檔清單讀取 seven fresh rebuild 的 `tree-inventory.json`，以既有 SHA-256 固定；該 pin 是本機實驗 pin，不是獨立歷史信任根。比較 tree 內全部檔案，包含 scripts，沒有忽略任何 tree 內 output；tree 之外的 run output、aggregate、object 和其他產物完全不在本比較範圍。拒絕 symlink/reparse 和特殊檔；inventory 是檔案清單，不固定空目錄。掃描非原子，不防並行替換。

依既有 `build_attempt.py` 重建完整預期 bytes：asm block 實際替換為 `ENTRY int tsl9_state_leaf_entry_10408(void);`，**不是空白**，因此不滿足題目字面上的 block→空白要求，`tree_delta_passed` 保持 false。新增 leaf 使用既有 eight aggregate probe 的公開 SHA-256 pin `5ab82f...5ef92` 及完整 bytes；它與 pure-c 實驗是不同的 source 包裝，不聲稱 byte-identical。manifest 嚴格 JSON（重複 key 和 NaN 拒絕）、記錄唯一、順序與完整 bytes 比較；support、aggregate 按 build_attempt 精確逐項替換，其他檔案逐 byte 比較。固定 CRLF 是目前既有 build_attempt 產生的實際格式。`observed_build_attempt_delta_passed` 僅報告這個較寬的實際觀察，不能視為批准。

即使觀察符合，也未批准 modified build scripts、flags 或來源 provenance，亦未驗證 build 行為、object、韌體或硬體。頂層永遠 `passed: false`、exit 1。未改舊檔或 src。

```
python -B experiments/v4160-eight-leaf-tree-delta/audit.py
python -O -B experiments/v4160-eight-leaf-tree-delta/audit.py
python -B experiments/v4160-eight-leaf-tree-delta/test_audit.py
python -O -B experiments/v4160-eight-leaf-tree-delta/test_audit.py
```

測試在系統臨時副本修改兩側檔案並核對精確錯因；真 symlink 測試在無權限的 Windows 上 skip。Python 及本機檔案系統是信任依賴。
