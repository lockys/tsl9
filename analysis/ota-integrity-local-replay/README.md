# 原廠 OTA 與 boot acceptance：本機有限重播

## 結論及邊界

**目前不能判定原硬體沒有最終整體完整性或 boot acceptance 檢查，也不能宣稱可燒錄。** 以下只針對本機保存的 BOOT ID2580（12288 bytes，SHA-256 `650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb`）與已分析的命令路徑；不知道實機裝的是哪版。原廠版本標籤來自伺服器，不能證明板型或相容性。

- 該 BOOT 的一般 startup，metadata selector 2 留在 BOOT；其他 selector 路徑在 `25F2..25FC` 讀 APP `8000` 首 byte，與 `6F` 比較。metadata byte4 為 1 的另一條路徑則略過此 guard。event 2 於 `20E2` 請求跳 `8000`。這是已分析局部路徑的條件，不是完整 APP 驗收證明。
- GATT W 要求 active、長度 1026、頁碼數值在 guard 範圍內，分四次 program 256 bytes，然後逐 word 與來源比較；任何 mismatch 靜默返回。這是**每頁寫後比對**，不是整體 image hash。E 在 `231E..235A` 僅檢 active，排定 disconnect 與跳轉，不證明所有頁已收或實際執行；其排程跳轉不經上述一般 startup 首 byte guard。
- 在這些已審核 case 中未找到頁數/bitmap/順序或整體 hash barrier；這只是有限靜態範圍，並非全裝置不存在其他檢查。未包含 root `[0000,1000)`、實際 metadata、可能的 resident/ROM、其他版本或實機執行。詳細原指令、source ranges 與其他條件見 `../tsl9-ota-image-contract-2026-10-21/boot-contract/README.md`、`review.json` 以及 `../v4160-ota-handoff-2026-10-21/boot-acceptance/README.md`。
- ID2966 V4.1.60 runtime 75 頁符合所選 BOOT 的頁數值範圍及首 byte 條件，**不等於**設備版本配對、整體完整性、Flash layout、可啟動或安全。ID2581 舊 runtime 的加總碰撞亦不能證明 ID2966 或實機接受。其他三份同標籤 BOOT 的 hash 不同，不能將 ID2580 控制流程外推。

## 可重現正負測試

在 repository 根目錄：

```text
python -B analysis/ota-integrity-local-replay/verify.py
python -B analysis/ota-checksum-collision-offline/verify.py
```

第一個唯讀腳本核實 ID2580 hash 和 API BOOT 相等，並核對既存 927 條保存指令的原始 bytes；呼叫既存 raw operand gate 作正例，並在記憶體中變更 startup 比較值、load 寬度、跳轉、selector、W 長度、W 界線 signedness、program 長度七項，確認每項被同一 gate 拒絕。這些是**分析事實的 mutation tests**，不是將壞映像交給 BOOT 的驗收測試；gate 不重解全部控制流程，指令語意依既存靜態反組譯。

第二個腳本對本機 ID2581 建立合成頁：原頁及 checksum 為正例，單 byte 改動被兩種加總偵測，兩個相反改動則保留兩種加總；另測 index 與長度模型。原 CheckCode 在測試中由同一合成頁計算，並非獨立伺服器真值。詳見其 README。加總碰撞不否定其他驗證，也不是認證或硬體繞過證據。

本機舊的 `boot-acceptance/inspect-acceptance.py --check` 仍引用不存在的歷史 `exports/TSL-firmware-options-22-BINs-2026-10-20` 路徑，無法在此工作區直接重播；本輪沒有修改它或其 sealed 證據，以上腳本只重播可用的原始 bytes/operand 子集，不冒稱完整重播。未使用 REA（本 session 無其工具且 CLI 不在 PATH）；靜態結論來自本機既存證據及普通 host Python。兩個新測試均不連網、不寫韌體、不操作硬體、不執行或模擬韌體。
