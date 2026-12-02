# ID2966 版本 gate：候選 comparator 有限 replay 設計與去重紀錄

## 已有成果，不重複實作

- [版本 gate 檢查](../tsl9-original-APP-library-binding/check-version-gate.py)固定 ID2966 的 `0x199E2` 起 40 bytes、後續初始化窗口、V1.31 slot word 與 72-byte body 的 SHA-256。它是靜態窗口檢查，不是呼叫 replay。
- [候選語義 port](README.md)及 [既有測試](tests/test_memcmp_contract.c)已涵蓋相等、逐位置不等、null／零長度、MMIO prefix／restore、未知完成、Xwchc profile、地址回繞，以及 21-byte V1.31／V1.40 前綴。這些是合成 host model，非原指令或兩版 SDK 的各自執行。
- [原始 caller 分析](../../analysis/wch-resident-candidate-2026-10-21/app-version-contract/README.md)和 [source-map](source-map.json)已保存各自來源、body 位址及雜湊。以下是尚未宣稱執行的整合測試設計；不另造等價 comparator 或重複既有測試。

## 精確固定的輸入與邊界

使用原 ID2966 V4.1.60 decoded BIN，映射 base `0x8000`；固定原 caller `[0x199E2,0x19A0A)` 的既有 SHA-256 `bb6128747c5ea4994b05006f5043e89e857e396404649742e49760ae411fcba0`，並獨立固定 `[0x1AB1C,0x1AB31)` 為 21 bytes：

```
43 48 33 32 56 32 30 78 5f 42 4c 45 5f 4c 49 42 5f 56 31 2e 33
```

不將 `0x1AB31` 的 NUL 納入比較。caller 從 `0x40034` 讀 a0，a1=`0x1AB1C`，a2=21；從 `0x4003C` 取目標，`0x19A04` 呼叫，`0x19A06` 測完整 a0 非零，非零到 `0x19A0A`，零到 `0x19A08` 自迴圈。固定這些 bytes 與分支而非只固定解讀文字；如果任何輸入缺失或不符，停止而非靜默使用替代資料。

兩份已保存 carrier 必須各自按 [source-map](source-map.json) 的完整檔案雜湊驗證，然後分別讀取 slot `0x4003C` 的 LE32 `0x20000442`；V1.31 body `[0x406B2,0x406FA)`、V1.40 body `[0x406F2,0x4073A)` 均為 72 bytes，逐 byte 相等且 SHA-256 `a9dbd2b47ccefe55ab45f0b4e5a073d7aeb00f42dbe503191a75b6b66efff3aa`。不可拿同一 flash 位址比較兩版。分別從各自 `0x40034` 讀 LE32 pointer：V1.31 `0x6E6A0`，V1.40 `0x6E890`；各取精確 21 bytes，不以檔名或 header 字串替代資料。這不是 installed ROM 身分證明。

## 有限條件式 replay 矩陣（提案）

每份 carrier 分開建立情境，使用既有 `mc_compare` port 與可追蹤合成 backend，不呼叫實體地址。caller 後綴僅以固定原始 bytes 的已核對分支規則評估；不得稱為 RV32 執行。假設 Xwchc profile 適用、slot/body 對應、輸入可讀且穩定、非同步干擾與 alias 不影響、所有 MMIO／fence 操作正常完成；記錄每次輸入、回傳、讀取順序、restore 與 caller 下一 PC，兩版相同合成向量須逐項相同。

| 情境（兩版各跑） | a0 指向的資料／條件 | 候選結果 | caller 下一 PC |
|---|---|---:|---:|
| 各版自身 marker | V1.31 前 21 bytes 為 `CH32V20x_BLE_LIB_V1.3` | 1 | `0x19A0A` |
| 各版自身 marker | V1.40 前 21 bytes 為 `CH32V20x_BLE_LIB_V1.4` | 0 | `0x19A08` |
| 人造等值 | 精確複製 caller 21 bytes | 1 | `0x19A0A` |
| 人造不等 | 僅 index 20 從 `33` 改 `34` | 0 | `0x19A08` |
| 假設 null pointer | a0=0，a1／a2 保持 caller 值 | 1 | `0x19A0A` |

前兩列各版只使用各自 marker；其不同輸出不違反相同 body 的跨版一致性。null 是條件式反例，不是任一保存 table 的內容。對所有正常返回檢查 `READ32(0x4002420C)`、清零、`FENCE.I`、必要 byte reads、恢復原 word；未知 backend／profile／觀察預算中止時，只記已完成 prefix，不推導 return、restore 或下一 PC。零長度並非此 caller 可達輸入，僅作獨立 port 反例，不冒稱 caller replay。

## 要求的負控制

1. 替換結果為標準 `memcmp` 的零表示相等：等值與不等案例的 caller 分支均反轉，測試必須拒絕。不得把任意負數當成候選的 0／1。
2. 強制 null 必然失敗、零長度必然無 MMIO、或忽略 restore：既有 port 早退測試應拒絕；null caller 案例應走非零分支。
3. 將長度改 22、將分支反向、變更 slot 或 caller literal 的任一 byte：精確窗口／literal 檢查必須先失敗；特別注意 22 bytes 將讀取原 NUL，不能沿用 21-byte 預期。
4. 變更任一版 body 一 byte、交換來源 offset、或只用同版 body 跑兩次假裝跨版：來源驗證應拒絕；缺失 carrier 也應失敗，不降級為單版成功。
5. 對未知 MMIO 完成或未指定 Xwchc 的結果，強行給 0／1 或宣稱 restore／下一 PC，必須拒絕。

目前這是可實作的測試設計而非新 replay 收據；既有測試並未證明上述整合矩陣已跑。原始完整 ABI、實際 slot／ROM、記憶體可用性、實際硬體及啟動結果均未證；不修改硬體或產生韌體。
