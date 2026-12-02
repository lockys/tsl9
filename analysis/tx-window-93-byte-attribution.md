# 新鮮候選 TX 視窗：93 個 byte 的離線歸因

## 範圍與重現

只比較名目位址 `[0x8a56,0x8b6e)`，映像基底 `0x8000`，半開區間。候選是 `analysis/fresh-candidate-isolated-verification.md` 的 C/C++ 新鮮建置，並非原廠；原廠解碼檔是本機標示而非已認證簽章。每個視窗各讀 280 bytes；視窗 SHA-256 分別為原廠 `3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b`、候選 `8b129d84cbd65062315ec8197f7cbabb0eae7a4dfec4dca5bf39861851a525b9`。視窗雜湊不能認證整檔或來源。

先依上述新鮮建置文件建置至專案外全新目錄，再執行：

```powershell
$ref = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
python scripts/attribute-tx-window.py --reference $ref --candidate "$out/NOT-FLASH-VALIDATED-v4160-source-c.bin" > "$env:TEMP/tx-attribution.json"
python scripts/attribute-tx-window.py --reference $ref --candidate "$out/NOT-FLASH-VALIDATED-v4160-source-cpp.bin" > "$env:TEMP/tx-attribution-cpp.json"
python -m unittest discover -s tests -p test_tx_window_attribution.py
python scripts/compare-tx-reference.py --tool-dir $llvm --reference $ref --out "$out-tx"
```

`$out-tx` 須為專案外不存在的目錄；比較器獨立重新編譯並反組譯。JSON 逐一列出全部 93 個位址、原廠及候選 byte、所屬指令區域；固定雙方視窗雜湊、差異集合及唯一分類。負向測試涵蓋同一差異位置的 byte 變造、額外／遺失差異（即使更新雜湊）、缺少分類及截短。這些是靜態測試，不是目標執行。

## 區域歸因與證據強度

| 差異 byte 位址 | 數量 | 來源、位址及可確認事項 |
|---|---:|---|
| `[0x8a7f,0x8a81)` | 2 | 指令起點 `0x8a7e`：原廠 `beq a4,a5`，候選 `beq a5,a0`。`src/native/tx_candidate/valid_body.c` 以 `handle==context` 守住下一個 invalid 判斷。前序 `0x8a76` 正常落入時 `a4==a0`；直接進入內部時不成立。具體暫存器編碼是重編產物，沒有證據說每個 byte 是手工刻意修改。 |
| `[0x8ad3,0x8ad5)` | 2 | 指令起點 `0x8ad2`：`mul a5,a2,a5` 對 `mul a5,a5,a2`。來源 `TX_RECORD5(lane)` 在 `tx_io.h` 為 lane 乘以 1062；乘法操作數次序互換，局部結果相同，不代表整體等價。 |
| `0x8b11`、`0x8b13` | 2 | `0x8b10` 原廠 `bltu a0,s0,0x8b52`；候選 `bgeu a0,s0,0x8b2e`。條件互補，但落入／跳轉目的區塊重新排列；候選 `valid_body.c` 明寫 `if(TX_INDEX0(index)>=n) break`。僅能確認條件及分支配置，不能僅憑此證明迴圈行為相同。 |
| `[0x8b14,0x8b5c)`、`[0x8b5d,0x8b6c)` 的差異 | 87 | 原廠迴圈本體 `0x8b52..0x8b6c`、尾段 `0x8b14..0x8b52`；候選分別為 `0x8b14..0x8b2e`、`0x8b2e..0x8b6c`。位置不同使同位址比較混合不同指令；另有候選 `0x8b54`/`0x8b56` 的地址運算次序與原廠 `0x8b3a`/`0x8b3e` 不同。這些對應來源中的複製、checksum、描述符寫入及 tail call，完整資料流、非同步、內部入口與 ABI 未證實。不能把 87 bytes 全部稱為獨立功能變更或已證明等價。 |

集合 `[0x8b13,0x8b5c)` 的首 byte 屬上表 branch，其餘歸末列；`0x8b5c` 相同，不計入。加總 `2+2+2+87=93`，覆蓋每一差異且不重複。

## 刻意改動、填充與連結

有證據的**刻意工程改動**是用獨立入口、C 主體及返回葉取代原 TX 區段，並採用固定寄存器／frame postpass；不是已證實刻意改變特定功能。Git `b82b60c` 重建 transport framing，`2aaf7cc` 引入 typed TX/frame-order 實驗，`e198e22` 加入候選來源，`673e5c8` 驗證連結，`6befc37` 搬移 postpass。現有 `src/native/tx_candidate/postpass/policy.json` 明示排序與不主張原函式完整 ABI；它不是這 93 bytes 各自成因的證明。`analysis/v4160-tx-image-integration-2026-10-22/README.md` 記錄 TX 整合與已知來向的有限範圍。

已檢視的兩側反組譯顯示差異皆落在解碼出的指令中，**沒有證據可將任何差異歸為填充**。連結參與候選產生及分支位址配置，但單憑最終 bytes 不足以把差異分解為編譯器、postpass 或 relocation 的個別因果；尤其不能將移位的指令一概標為無害連結填充。固定 RAM 數值是條件見證，不證明實機所有權。

這份歸因是位置及來源層級的完整清冊，不是 93 個 byte 的完整語義因果證明。未證實的部分保留未證實；未比較排除區、未執行目標、未做 OTA 或硬體驗證，**不可宣稱整體等價、可開機或可刷寫**。
