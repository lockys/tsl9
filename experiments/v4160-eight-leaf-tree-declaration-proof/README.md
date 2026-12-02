# Eight-leaf tree declaration proof（離線，fail-closed）

此 guard 聯合先前 `v4160-eight-leaf-tree-delta` 與 `v4160-eight-leaf-declaration-delta` 的觀察；不改變它們的判定。比較 `v4160-seven-leaf-aggregate/run-normal/tree` 與 `v4160-eight-leaf-aggregate/run-work-01/tree`。baseline 440 檔以既有 `v4160-seven-leaf-fresh-rebuild/tree-inventory.json` 的固定 SHA-256 驗證，再逐 path 檢查完整 hash、檔案類型；目錄由該清單推導，另固定既有空目錄 `src/reference/v4160`。兩樹各 path 均拒絕 symlink/reparse/特殊檔，並固定 Windows 檔案 mode 0666 / attributes 32、目錄 mode 0777 / attributes 16。此 metadata 政策不包含時間戳、ACL、owner、hard-link 身分或 alternate streams；不同平台不保證通過。掃描非原子，不防並行替換，Python、檔案系統與此程式是信任依賴。pin 是本地實驗 pin，不是 source history 的信任根。

只允許既有 asm 定義唯一精確替換成 `ENTRY int tsl9_state_leaf_entry_10408(void);`，並以獨立 split proof 固定 hash 的既有政策確認；新增 leaf 的完整 bytes 和 hash 固定，另驗證獨立 pure-C source pin。leaf 讀取 hidden volatile unsigned byte witness；等價於原 `lbu a0, 82(gp)` 需要連結時 witness 地址等於實際 gp + 82，這是未驗證的條件，不是本 guard 的結論。兩種 pure-C 包裝並非相同 bytes。

manifest 嚴格拒絕 duplicate keys 和 nonfinite，精確檢查 source hash 變更、唯一新增 file 和 native unit、其他欄位及完整序列化 bytes；support / aggregate 僅允許既有 build attempt 的唯一精確替換，所有其他檔案完整 bytes 一致。這些 script 變更是觀察而非正式核准，不能證明其 guard 或 build 行為安全。

比較完整兩個 `tree`，不排除任何 tree 內 paths；tree 以外的 run 產物、build outputs、objects、receipts 及其他所有路徑不在範圍，不能把它們視為已審核來源。若 outputs 出現在 tree 內會按完整 inventory 拒絕，不以 output 目錄為理由豁免。

```
python -B experiments/v4160-eight-leaf-tree-declaration-proof/audit.py
python -O -B experiments/v4160-eight-leaf-tree-declaration-proof/audit.py
python -B experiments/v4160-eight-leaf-tree-declaration-proof/test_audit.py
python -O -B experiments/v4160-eight-leaf-tree-declaration-proof/test_audit.py
```

測試僅改系統臨時副本；無 Windows symlink 建立權限時該測試跳過。成功僅表示 `tree_delta_checks_passed: true`；仍 `passed: false`、exit 1：source history、ET_REL、flags、受改建置 guard、整圖與硬體均未通過審核。本實驗不建置或執行韌體。
