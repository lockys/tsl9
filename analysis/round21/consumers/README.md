# 第二十一輪：免打擾的 CAN consumer 與 transport 靜態鏈

本分工補齊 `B5BA..BB72`、`BC1A..C1F6` 的完整函式包絡、模式 2–6 的相關 consumer，以及本機 CAN／SPI transport。目標仍是固定的 server Runtime BIN，SHA-256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`，base `0x8000`。沒有執行／模擬原 BIN、連線 API、操作 BLE／CAN 或燒錄。沒有更動重建的 C/C++。

[完整 ASM](DISASSEMBLY.asm.txt)、[逐函式覆蓋索引](coverage-index.json)、[直接／間接呼叫帳](call-ledger.json) 與 [唯讀重查程式](audit.py) 保留原位址、bytes、opcode、函式包絡與限制。62 個包絡共 3,008 條記錄只是覆蓋數量；這個分工不把它當成免打擾整條功能已完成。`0x8518` 只覆蓋 transport 呼叫的 `length=11, fill=0` 路徑，GPIO／SPI 設定函式的語意亦以實際呼叫參數為界。

## BC1A：先處理共享狀態，再消費 BF0C

`BC1A` 取 `record.data0 & 3`。mux 1 走 `BE78`，其中先處理其他共享功能，再到程式位址 `BFB2`。**程式位址 `0xBFB2` 與 RAM pending 位元組 `0x2000BF0C` 是不同事物**。`BE80` 的 AUIPC／ADDI 算出 `s2=0x2000BEFC`，`BFB2` 讀 `16(s2)`，即 BF0C。

pending 1..18 透過 `VA19AA0` 的 signed-relative32 表進入第一層 mutator；class 7/8 的 pending 6..16 另查 `VA19AE8`，其他 class 5/6/9 的同範圍另查 `VA19B14`。三張原始表及完整 target 清單在 [evidence-tables.json](evidence-tables.json)。舊第六輪 `AP-shared-consumer` 原始 span 結束於 C1B2，漏掉 C1B4/C1C6/C1D4/C1E4 等表分支；本輪延伸到 **C1F6 exclusive**，這些分支皆有 fresh bytes，沒有拿先前截短範圍當完整 body。

由 A128 生產的六種 pending，在第一層有下列資料欄位變更。資料 byte 名稱以 12-byte record 的 data0 在 offset 3 為準。

| pending | 第一層 target | 原始 store 對應 |
|---|---|---|
| 1 | C016 | data2 的低 6 bits 寫 1 |
| 3 | C060 | data2 OR 63 |
| 9 | C08A | data3 的低 6 bits 寫 1 |
| 11 | C0A8 | data3 OR 63 |
| 10 | C09C | data1 bits 3..2 寫二進位 10 |
| 12 | C0B2 | data1 bits 1..0 寫二進位 10 |

這六項沒有在後續 class 表再加其他 mutator。`C1A4` 清 BF0C、設本地 changed=1，然後跳到 `C154`，呼叫 **A128(0)**。mux 1 的 pending 原本是 0，也直接到 C154 呼 A128(0)。因此清 pending 不是整個 counter／下一個請求已結束；必須接回另一分工的 A128 body。最後只有 changed 非零才 `12864(record)`；這個 body 沒有新增 checksum，也沒有 exact DLC 8 admission。其他共享功能先前亦可能設 changed，不能將輸出 frame 每個欄位都歸因於免打擾。

BC1A 全函式還呼 10280、EE26、B532、EED0、C684、CBAE、9102、BC00。這些屬於混合 consumer 中的速度／共享優先權／其他狀態分支；完整直接邊保留在帳中，沒有因本分工解出六種 pending 就稱這些子系統已語意閉合。

## B5BA：觀察原 frame 的狀態回授

模式 1 ID3C2 的 dispatcher 先呼 B5BA，再進 BC1A。B5BA mux 1 分支在 `B858` 讀 gp200；非零時跳到共同尾部，略過這批輸入辨識。gp200 為 0 時，依原欄位的優先順序辨識輸入。signed data2 低 6 bits 非零時，兩種符號分支都可經 **9F64→9F48** 續排 suppress，並 **9E94** 重算 gp180；signed data3 低 6 bits 為負的分支另呼 **9EE2** 清／重排 priority。後續依 class 及原欄位，`BA20` 可呼 **9ECC**，`BA66`／`BB10` 可呼 **9F48**。讀值發生在 BC1A 改寫 frame 之前，不是從已改寫輸出反推實體使用者操作。

[evidence-observer_helpers.json](evidence-observer_helpers.json) fresh 完整 bodies：

- 9E94：cfg8 bit4 clear 時 gp180=0；有設時 AB12 非零才令 gp180=`(gp354 XOR 1)&1`。
- 9EE2：先清 gp180；cfg8 bit4、AB12 非零且 gp354=0 才透過 9102 排 9E94，原 delay 引數 10000。
- 9F48：gp182=1，透過 9102 排 9ECC，原 delay 引數 5000。
- 9F64：僅 gp182 非零才 tail 9F48；9ECC：僅 gp182 非零才清它並 tail 17024。

原 delay 引數／wrapper 換算不是實測時間。B5BA 仍混有其他輸入事件、comfort、report 與 central action 呼叫，其全部直接邊都有記錄；不能以「observer」命名抹去共享副作用。

## 模式 2–6：更正 mode 5 與 BFB4 的關係

這裡的功能狀態是 RAM `0x2000BFB4`，由另一分工的 10692 設定、1049A 清除。consumer 不在每次 frame 後清它。

| mode／輸入 | consumer 與靜態結果 |
|---|---|
| 2／21C | 10754：106B8(103EC,record) admission 且 BFB4 非零後，data0=10，data6 加 16 截 8 bits；用新 high4 查 VA1A17C 寫 data7，tail 12864 |
| 3／21C | 107C0：106B8(10442,record) 及 BFB4 後，兩組 BE16 各加 200 截 16 bits、data5 加 25 截 8 bits，tail 12864 |
| 4／189 | 10840：106B8(1044E,record) 及 BFB4 後，data0=2，tail 12864 |
| 4／68C | 1087C：僅 BFB4 guard，data3=8，tail 12864；沒有 106B8 admission |
| 5／3A1 | 10892：106B8(1046A,record) 及 BFB4 後，data1=`(old+1)%15`、data2=0x30；依 BFC0／LE16(data3,data4) 選三張 lookup，重寫 data0 及選定其他欄位後 tail 12864 |
| 6／498 | 107B2：只 tail 106B8(1041A,record)，不改 frame、不在這條 RX 路徑呼 12864；模式 6 的 104AE 回呼另由 producer 分工涵蓋。保留排程槽及 ROM+556 路徑不足以證明週期性 |

**第六輪 AP 摘要的「mode0/5 本地 dispatch 不直接消費 flag」中，mode5 部分錯誤。** 第七輪 modes/findings.md 第 55–63 行已正確描述此路徑；本輪再次以 `108AA + 0x1FFFB000 + 1802 = 0x2000BFB4` 的原指令確認 mode5 使用 BFB4。沒有修改歷史原始 bytes 或先前文件。

mode5 lookup 分支：BFC0 非零使用 VA1A1B0 並寫 data3/4 的原 LE16 常數 0x2E2B、data5/6/7=0；BFC0=0 且原 LE16(data3,data4)=0 使用 VA1A1C0、保留那些欄位；其餘使用 VA1A1D0 並寫原 LE16 常數 0x595D、data5/6/7=0。這些是 bytes／欄位算式，沒有指定物理量或控制效果。10986 在處理 ID3EA 事件前先將 BFC0=1；10942／10986 共享 1053C 事件 helper。這些共用 helper 的 caller 邊保留供全功能整合。

## queue、filter reset 與實際 transport 邊界

129D8 在 base `0x2000C034` 的 32 個 12-byte slot 內尋找 ID=0，寫入 ID／DLC、透過 ROM+76 複製原 count，再寫 channel。沒有新增 count<=8 guard；沒有空槽便 return。12A68 drain 每個 slot 時先以 ROM+76 複製 12 bytes，**清 slot ID，再呼 82C8 prefilter**；一般 frame 另經 cfg4 bit3 guard 才進 14AF8。prefilter 有通往共享 BLE 8CFA 的邊，是這個全 queue 函式的另一條外層界面，並非本輪已證明 BLE 傳送成功。

1291C 是 mode/filter reset：先 10586，再 12820 清 native filter 設定、128EC(1)/(2) 路徑重設外部 filter，依 VA1A318 relative table 安排所選 mode filters。**1291C 本身沒有清 2000C034 queue 的指令。** 10586 的狀態 reset 及 callback cancel 由另一分工處理。本輪追加完整 12780、12820、128BA、128EC、188F6、19944 與 9A02，補上第十五輪保留的 native filter wrapper 前沿；未把 filter 寫入當作實體硬體接受。

12864 先 gate8214(0)。channel 0 建立 native CAN 訊息後呼 189F8；其他 channel 呼 168F0。片上 MMIO helper 依 live TSR bits 26/27/28 選 mailbox，寫 ID／DLC／八個 data，再設 TXRQ，沒有 CAN ACK wait。SPI sender 168F0 初始限定 channel1/2、DLC<=8、cfg4 bit3 clear，經 SPI READ/WRITE/BITMODIFY 操作所選 TX buffer；回傳的狀態條件不是車端 ACK。原始 live channel／DLC 重讀、部分未初始化 data 尾端與外部 ROM copy 都保留。SPI RX／IRQ／drain、task 與 setup 的完整包絡沿第十五輪重新解碼，所有當前的間接呼叫都對應明確 ROM slot、relative table 或參數限定 computed jump；ROM 本體不在這份 BIN。

`8518` 的 entry bytes 是 `3d43`（`li t1,15`）。canonical 全檔線性解碼先前將 8516 的 `00003d43` 視為 illegal，因此沒有獨立 8518 record。本輪唯一明示 canonical 例外為此 entry：fresh target-aligned r2 decode 與第十五輪 fresh-extra 都確認它；canonical 原檔未改。此呼叫只證明 16942 的 length11/fill0 路徑經 computed jump 8562，往下 SB10..0，再 return，不宣稱完整 memset ABI 已解出。

## 查核與剩餘範圍

`audit.py --verify` 只啟動固定本機 r2 的 bounded `pDj`，原 bytes、canonical size/opcode、獨立 immediate-control 解碼、完整包絡內 conditional targets、原 table words、56 個語意錨點與 9 組位址式均查核。執行前後 BIN／canonical／r2／Python／讀取的既有 helper 與契約身份一致；沒有 self-writing。保存 [verification.json](verification.json)。

完整 body 的直接呼叫帳仍有 34 個共享或開放前沿；其中 A128、106B8、AC72 相關鏈由 producer 分工、9102／17024 等由核心分工整合，其餘混合 body 的共享子系統須逐一對照主報告，不能在此偷算閉合。ROM 的實際實作、callback 是否成功、時序交錯、實車 CAN 接受、硬體確切 BOM／接線、物理單位與免打擾效果仍無證據。本分工不宣稱整個免打擾功能、完整韌體原始碼或實體行為已還原。
