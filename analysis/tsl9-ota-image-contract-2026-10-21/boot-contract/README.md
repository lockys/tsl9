# BOOT 映像接受與啟動的有限靜態契約

保存 API BOOT 為 **12288B，精確等於 catalog ID2580**，SHA256 `650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb`。其數值分析 base 是 `1000`；另三個同標籤 BOOT 的 hash 不同。本報告新增的啟動／metadata 結論只適用這份映像，不證 installed BOOT、產品對應或物理適用性。

最有影響的限制：一般啟動路徑只有 APP `8000` **首 byte 等於 `6F`** 的檢查。這不是完整 entry 指令、映像長度、SP、CRC、hash 或 signature 檢查。`E` 成功路徑排程後直接跳 `8000`，未經這項首 byte 檢查；沒有證明接收完整映像才允許 E。

| 原 PC／來源 | 已證機器條件 | 尚未證明 |
|---|---|---|
| `2568→2170`；`256A/256C` | metadata byte4 為1：略過 APP byte guard，請求 event2，nominal delay16000 | metadata 真值、timer單位／實際派送 |
| `25EC/25EE` | selector2：走 stay-BOOT 路徑 | 硬體或 root-loader 的其他政策 |
| `25F2/25F4/25F8/25FC` | 其他 selector：LBU APP[8000]，與111比較；通過才請求 event2，nominal320 | 完整 header／entry有效性 |
| `24EE..24F6→20E2/20E4` | event2 呼叫 `LUI t1,8; JR t1`，目標8000 | 跳入程式能否執行、resident／IRQ／硬體相容 |
| `231E..235A` | E只檢 active，先排 disconnect192C/200，再排 jump20E2/400；清 active | 排程、實際ACK、whole-image完整性；此case無selector1更新 |
| `22EC..22FA` | S成功：active=1、取消startup、請求selector2；**忽略2184返回值**，仍還原原payload作response | S response不等metadata寫入已持久化 |

`214E` 請求從 `08077B00` copy8B；`2170` 取 byte4。`2184` 最多5次讀／改／寫：已觀察相等回0，耗盡回1，最後一次寫後不再讀驗。`235C` 另以 metadata byte0=`10` 作 marker；不是 APP header。`2126` 建272B stack frame，只明示 copy8B，然後 `20E6→3044` 固定 program256B。其餘248B未見局部初始化，不能宣稱只改8B；opaque copy／Flash backend 與實際結果仍未知。`3044` 將目的向下對齊256，64個word寫入並有無界MMIO polling。

W 的明示數值目的為 `08008000 + BE16(page)*1024`，unsigned start limit `17F00`；對全部65536個頁碼作純整數檢核得到0..95，對應 `[08008000,08020000)`。ID2966 V4.1.60 的75頁在此數值範圍內，**不等於安全或可用映像**。GATT W要求active且n1026，四次program256後逐word readback。尚未見本case有總頁數、bitmap、順序、整體hash或板型檢查。

S／U的identity helper要求 `uint8(n-1)==14` 且14B相等；不是嚴格 n15。GATT S另檢mode1；U先清active、不開啟寫入session。沒有讀取或輸出任何UID值，也沒有產生測試封包。

R需分流：`2AD0` generic沒有把0x52路由至GATT OTA handler。secondary parser 的19-word relative table `3E18` 卻將 R導向`28D4`：ACK後請求event4/nominal48，`2506→1FF6` 清CSR800的0x88、寫BEEF0080至E000E048並自迴圈；這是候選reset語意，**不是read-page**。secondary E則經`248A`請求event2/nominal48。secondary W只有session2與frame ceiling1026，未見GATT那項命令專屬n1026檢查，卻固定處理1024B；短payload是否消費清過／殘留buffer依狀態而定，不產生或執行此類輸入。其symbolic key／XOR累積條件不等於整體映像雜湊。

四BOOT W/S response差異沿用已封存 `tsl9-v4160-ota-route-2026-10-21/boot-variants`，不重複宣稱新證據。**empty W helper request不能推導APK拒絕**：本輪APK worker已確認空payload可normalization為[0]。舊報告的empty-shape相容性推論不能單獨當失敗證據。

`review.json` 保存927個fresh r2原指令row，逐byte/寬度核對原BIN；另外逐byte核既有四份disassembly文字。9個實際raw operand變異（首byte比較、load寬度、跳轉、metadata位置、selector、W長度／unsigned界、retry、program量）均被同一operand gate拒絕，沒有以全檔hash代替。這是host欄位驗證，不是目標執行、模擬或完整函式重建。`runtime-ota-dispatch.txt`屬舊SHA32639d...，不是ID2966，未將其PC映射到V4.1.60。

捕獲BOOT數值範圍 `[1000,4000)`；root `[0000,1000)`、metadata實值及resident40000都不在該BOOT/API carrier內。Flash alias／容量、IRQ、ROM、timer、wire、安裝版本、斷電恢復與完整partition policy仍缺。此限定檢查不證全域不存在其他guard，不提供可刷包或OTA-ready結論。

唯讀重播（只執行host checker／r2靜態解碼；約數秒）：

```powershell
python -X utf8 -B apk-analysis/tsl9-ota-image-contract-2026-10-21/boot-contract/inspect-boot.py --check
```

`seal.json` 以 `passed` 與 `members[{path,bytes,sha256}]` 封存三個本scope文件；完成只讀重播後停止寫入。
