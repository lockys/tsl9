# 原廠 APP 初始化資料的離線位址形狀稽核

執行：

```sh
python experiments/tsl9-memory-rom-contract/initializer-audit.py
python experiments/tsl9-memory-rom-contract/test-initializer-audit.py
```

第一個命令在 stdout 輸出 JSON，不產生韌體；第二個核對兩版本及經修改輸入會被拒絕。工具讀取 `verify-v1.py` 的既有啟動指令解碼器，先驗證完整原廠 BIN 的固定 SHA-256，再依解碼出的來源和長度讀取小端 word，列出數值落在 APP、候選 RAM 和 `0x40000..0x80000` 範圍的 word。輸出含各 word 的來源、條件式複製目的位址和值。

| 觀察 | ID2966 V4.1.60 | ID2581 V4.1.00 |
|---|---|---|
| 來源半開區間 | `[0x1AB60,0x1ABE0)` | `[0x1A7E0,0x1A868)` |
| 來源 bytes SHA-256 | `d2f2eac71b3c4f04686d1179aebb430b70088394c46552914bec908c98558e0c` | `318654de9e74b9b0796a17fadcf7b57b2f2c43f711639011831afac9da2c98bb` |
| GP+0x2c 的 word | `0x20004088` | `0x20004090` |
| GP+0x3c 的 word | `0x20004080` | `0x20004088` |
| GP+0x54 的 word | `0x2000C29C` | `0x2000C298` |

兩版本 GP+4、+0x14、+0x34 的 word 均為 `0x4000C`、`0x40012`、`0x40018`。這是原 APP 初始資料中的額外外部位址形狀，**不是已證實的 ROM 函式入口或執行路徑**。兩版本有不同的 RAM 形狀值，進一步限制跨版本替換初始化資料；它本身不證明這些 word 的用途。分類只是數值範圍篩選，例如 `0x10000` 也會被列出，不能據此認定任何 word 為指標。

只有在 reset 複製完成且沒有後續覆寫時，目的位址才有對應值；未讀實機 RAM，未證明 ROM 身分、載入內容、ABI、連結完成或可燒錄。本稽核不處理 `tsl9_boot_resident_40000` 的定義，也未新增重建韌體 bytes。候選 SDK 不因數值相似就成為原機 ROM 的證據。
