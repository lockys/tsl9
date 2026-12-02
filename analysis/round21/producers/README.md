# 第二十一輪：免打擾 producer、模式分派與 callback

本分工只對既有 Runtime 做離線 RV32+C 反組譯。輸入是 76,800 bytes、base `0x8000`、SHA-256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc` 的 BIN。沒有執行原程式、模擬 CPU、連線、讀寫硬體或新增車輛控制程式。

[native-evidence.json](native-evidence.json) 保存 47 個完整函式區間的 1,934 條 fresh r2 指令，逐條對原 BIN bytes 與既有 canonical listing 的 size/opcode；[DISASSEMBLY.asm.txt](DISASSEMBLY.asm.txt) 是同一批可讀組語。[coverage-index.json](coverage-index.json) 明列直接呼叫、間接入口與尚待整合的下游；不能用函式數量代表整個功能已完成。原先29函式/1,235條指令完整保留，延伸18函式/699條指令，原29個scope逐項與延伸前內容相同。函式邊界來自局部 return/tail、相鄰入口與所有條件分支的對齊核對，並非恢復原作者 symbols。

## 模式分流與模式 1 producer

`A212..A2A0` 先以 `8294` 讀 `0x2000BFB1` 的 mode。mode 1 使用 `81DE=(cfg[5]&3)+1`：bit 0 呼 `A128(original_argument)`；bit 1 另要求 `8214(2)` 非零、原 argument 非零、`cfg[3]&15 != 15`，才把 gp184 寫為 `(old+1)&3`、gp183 寫 1，並請求 `9102(9E8E,0,low32(argument*1000),0)`。`9E8E..9E94` 只清 gp183。其他 mode 一律 tail `10692`；這個 producer 本身沒有檢查各 mode 是否存在對應 consumer，也沒有獨立的 enable check。證據：`A21C/A222/A226/A234/A23C/A252/A268/A272/A27A/A284/A292`。

`A128..A20E` 的優先順序不能交換：

- gp180 非零時，只有原 argument 非零且 `AB12()` 非零才 tail `CEBA(3,1,0)`。argument 0 在這個分支直接離開，沒有遞減 gp187。
- 否則，原 argument 非零且 gp187 已非零時直接離開；gp187 為 0 才把原 argument 的低 8 位存入 gp187，建立 gp188/gp186 狀態。`cfg[4]>>6` 為 0/1/2/3 分別選 gp188=0/1/`old==0`/3。`cfg[9]&3` 為 0/1/2/3 分別選 gp186=0/1/保留/`ROM+56` 回傳值 bit 0。
- 原 argument 為 0 且 gp187 非零時，先將 gp187 減 1 並保留低 8 位；未歸零就離開，歸零才將 gp186 寫為 `old==0` 並選下一個 request。
- gp188=0 的路徑另受 gp182 非零抑制，否則 gp186 為零/非零選 request 1/3；gp188=3 選 12/10；其餘非零 gp188 選 9/11。最後 `B574` 把 request 低 8 位寫到 `0x2000BF0C`，沒有在本函式發送 CAN。

證據是 `A12C..A148`、`A14C..A1CA`、`A1CC..A206` 與 `B574..B57E`。這裡分支測原 32 位 argument，`SB` 才截斷：例如 raw `0x100` 在 admission 視為非零但 gp187 會存 0；不能把所有呼叫者任意改成 bool。正常 task 的 cfg 低 4 位參數範圍和此一般 ABI 是兩件事。

`CEBA..CEDA` 是另一條直接 request producer：在 `0x2000BF34` 起寫 active=1、value=argument0 的低 8 位、phase=`-argument2` 的低 8 位、count=argument1 的低 8 位。它不代表實體車端已完成動作。CAN consumer 由同輪 consumers 分工追查。

`B57E..B5BA` 也是 BF0C writer，但多了共享副作用：`low8(argument-1)<=17` 才進入；先呼 `16F4A`，原 unsigned argument<=11 或恰為18時呼 `9EE2`，再寫 BF0C 低 8 位。範圍檢查與後續比較的寬度不同；raw `0x101` 會通過低位範圍檢查，但不符合原值<=11/==18。不能把它與沒有副作用的 B574 合併。

## 非 mode 1 的 pending flag 與 mode 6 callback

`10692..106B8` 將原 argument 0 規整為 1，設 `0x2000BFB4=1`，並請求 `9102(1049A,0,low32(argument*1000),0)`。`1049A..104AE` 清 BFB4，再 tail `908E(1049A)` 取消同 callback。這個 flag 是 RAM pending window，不是輸出已接受旗標。

`104AE..1051C` 每次建立 12-byte record：ID `0x21C`、DLC 8、channel byte 0。BFB4 的零/非零選 `1A18C` 的兩個 17-byte row；各 row 的第一 byte 是 data0（9/10），其後 16 bytes 依 gp328 選 data7。data1..5 為 0；data6 寫 gp328 左移 4 的低 8 位；gp328 最後寫 `(old+1)&15`。然後呼 `12864`。此 callback 本身沒有再排下一次。依本輪 root 的 scheduler 證據，9102 的原 a1 是 mode：全字非零會選另一個 ROM+556 path，低8位存 slot+0；dispatcher 在 mode byte 非零時保留 slot。這與固定週期或實測 cadence 不同，ROM端如何後續觸發尚未確認，所以本輪使用中性的 template callback 名稱。

需要保留一個邊界：該次 table 讀取前沒有先 `gp328&15`；若原 RAM byte 不在 0..15，這個函式會越過所列 row 索引，只有寫回時規整。因此兩個 17-byte row 不是任意初始 RAM 都安全的證明。這個狀態的初始化/其他 writer 要由整合報告交代。

`105C8..1063C` 不是單純改 mode：先呼 D0CC、AF18、`8202(0)`、FEE4，清 BFB0、將原 argument 低 8 位寫 BFB1，再呼1291C。原 argument 全字非零會請求 `9102(9B14,1,500,0)`，之後 `13B5C(0)`；原全字恰為6才另外請求 `9102(104AE,1,20,0)`。本報告的9102參數順序始終是 `(callback,mode,raw_delay,opaque)`，opaque才是傳給 callback 的值；不能把 a1=1 稱為 callback argument=1。`1063C..10642` 是 `105C8(0)` wrapper。以上各 helper 的共享清除/transport 效果仍需其他分工證據，不能只因 BFB1 已寫入就宣稱 mode 切換的所有作用已查完。

## predicate callback 與模式分派表

`106B8..106EC` 的實際 ABI 是 predicate pointer 在 entry a0，record 在 entry a1。它以 record 呼 predicate；原回傳值非零時呼 `8202(0)`，再請求 `9102(1063C,0,2000,0)`；最後回傳原 predicate 結果，沒有先讀 enable。呼叫點的 pointer 必須逐點解析，不能因鄰近 `1051C` 就推定所有 caller 都使用 checksum。

本批包含所有已知這組 consumer 使用的 predicate 完整 body：

| 函式 | 已確認條件（record data 從 byte 3 起） |
|---|---|
| `103EC` | data0 為9/10，data1..5 為0；沒有檢查 data6/7 |
| `1041A` | data0..7 全為0 |
| `10442` | 只要求 data0=4 |
| `1044E` | data4..7 為0，沒有約束 data0..3 |
| `1046A` | data1<=14，data2 為 `0x10/0x30/0x20/0xF4` 之一 |
| `1051C` | 比較固定 record byte10 與 EBBC 結果；不是前五項的共同前置條件 |

這些函式沒有各自的 DLC/record length guard。`EBBC..EBF0` 取 ID 低/高 bytes 的和，再累加依 DLC byte 決定的前 DLC−1 個 data bytes，總和保留低 8 位；DLC0/1 不累加 data。它不把任意輸入 record 自動限制為 12 bytes；`1051C` 卻固定比較 byte10。不要把這個靜態算法描述成任意 DLC 的安全解析器。

完整 `14AF8..1524E` receive dispatcher 與兩個相對表都已 fresh 核對。`14B1A` 使用表 `1A33C` 的7項，mode 0..6 分別到 `14B1C/14B28/15162/15182/151A2/151E2/15222`。mode 超過6會 tail `105C8(0)`。第二個間接分派在 `15112`，依 `data2>>2 &7` 使用表 `1A358` 的8項，目標為 `15114/1511C/15120/1513C/1515C/1515C/1515C/15158`；它寫 gp356 的 class，影響共享路徑，沒有遺留未列舉的這兩處 jump table。

mode1 ID3C2 先 `B5BA` 再 tail `BC1A`（`14FB0/14FBC`），因此 observer 看原 record；ID370 先 `9F6E` 再 `106B8(1051C,record)`（`15092/1509C..150A6`）。其他 mode 的 leaf 和 consumer 由 consumers 分工交叉核對。本函式也分派許多無關 CAN IDs；目前196個區間外直接edge中的shared-dispatcher edge不能全部算成免打擾下游已閉合。

## ID370 observation 與第二條 mutation

`9F6E..A128` 先 `1051C`，失敗直接 return；通過才 `8202(2)`。它觀察 `data6&0xE0==0x40` 並與 gp185 比較，變更時寫 gp185/gp183 並呼 AC72。`81DE` bit1 未選時另把 record channel==2 視為不進 mutation；bit1 被選則不套此 channel 限制。AP observation 與後續 mutation admission 不同：呼 AC72 的位置在 enable 檢查之前。

observed=true、channel條件成立的變更會請求 `9102(9E8E,0,6000,0)`；observed=false 的變更會清 gp178、取消9E8E與A20E。mutation 另要求 enable 非零。原 record 用 `ROM+76(dest=sp+4,source=input,size=12)` 複製；`81F8` 讀 `0x2000BEE9`，變更時寫 gp178、gp184=`(old+1)&3`；新值非零時排 `9102(A20E,1,3000,0)`，新值為零時取消 A20E。`A20E` 尾呼 `A128(1)`。gp178為零且 gp183為零時不進後續修改。

只有組合值 `((data2&15)<<8)|data3` 在1961..2139才修改。`81EE` 讀 `0x2000BED5`：1選1960、2選2140，其餘選 `(2050+LE16(1A7C8+2*gp184))&65535`。表內容4個word為150、180、65386、65356，正常索引0..3得到2200/2230/1900/1870。函式沒有在這次 table load 前單獨 mask gp184，不能把任意 RAM 當已正規化。它重建 data2低4/data3、data4高2=1、data6低4 counter+1，再用EBBC寫data7並呼12864。這些是 raw fields，沒有宣稱物理單位、實際控制結果或告警抑制效果。

`AC72..ACE2` 的 BEE0 observation 真有共享副作用：只在值改變時寫 BEE0，central action為80/81；重新讀BEE0後依非零/零走9F3E、A58A/AB9E、A97C或A9BC，再13B5C/13A62。callback A9F4 的 cancel也已解析。這些下游是本分工的明確 frontier，其他同輪證據必須把它們接上；本報告不把跨子系統的所有 central action 宣稱完成。

## 查核與未確認部分

執行 `python -B producers/audit.py --verify`（路徑依工作目錄調整）會唯讀 fresh r2、比對所有 raw bytes/size/opcode、檢查條件分支落在各函式內、重算表格與12個AUIPC callback位址、比對保存的ASM與coverage索引，並確認 BIN/listing/r2 hash 前後一致。所有持久檔案均由 native apply_patch 產生；auditor 不寫檔。

目前仍需整合 shared scheduler、AC72剩餘子鏈、105C8 reset剩餘子鏈、所有state writer與下游CAN transport 的來源證據。EA36與下方列出的具體frontier已增加完整body；EA36所呼E0AA仍是明確的in-BIN frontier。ROM+56/+72/+76/+124 指向 BIN 外的 ROM table，只有 ABI 使用點，沒有取得裝置 ROM 實作。Scheduler成功、實體時間、硬體型號、物理輸出、併發交錯與裝置上實際韌體內容沒有在此驗證；上述 static 區間完整不等於完整免打擾功能已完成或已可安全上車。

## 本輪延伸：event debounce、reset、觀察副作用與 B0 report

`106EC..10754` 依原 record data0 的 bit4→bit2→bit6→bit0 優先順序選 event83/84/85/86；都未設時再依data1 bit0選87或82。83..87先請求 `9102(1055C,0,600,0)`，之後送所選event到1053C；82直接送1053C。`1055C..10564` 只送event82到1053C。1053C在cfg8 bit7 clear時才tail `EA36(event,82,&BFB8)`；所以event82是這組呼叫的idle/comparison值，名稱僅指native比較角色。

`EA36..EB32` 對8-byte state record使用byte0=state、byte1=count、byte2=last、word4=timestamp；各分支的E0AA參數順序是 `(event,count,phase)`：

| 原state | 條件與已確認作用 |
|---|---|
| 0，event不等idle | event58..61可直接接受；其餘要求count不等255且count為0或last等event。接受時count=`low8(old+1)`、last存event低8、state=1、E0AA phase0，然後更新timestamp；不接受時只把count設255並更新timestamp |
| 0，event等idle | count非零且 unsigned `clock-timestamp>499` 才處理；count不等255時E0AA(last,count,2)，然後清count |
| 1 | last等原event且delta>499時state=2、E0AA(last,count,3)；last不等event時state=0、E0AA(oldlast,count,1)。delta未達門檻直接return |
| 2 | 只有event等idle時E0AA(last,count,4)，再SH zero清state和count；保留last/timestamp |
| 其他state | 直接return |

證據：EA44/EA4C、EA60..EA92、EA98、EAD0、EADA..EB08、EB1A..EB30。比較last byte與原event全字仍有截斷差異；表格沒有把它改寫成純byte API。`81B0..81CA` 透過ROM+124讀rawclock，回傳 `low32(raw*10)>>4`；原ROM時間單位、實際經過時間與E0AA對其他子系統的效果都未由這個body證明。E0AA仍要下一輪閉合，不能把event發出當成無副作用的log。

`10586..105C8` 是共享reset而非只有BFB1 mode store：先FEE4、1049A，請求ROM+72清 `BFB4..BFBF` 12 bytes，呼9ACE，再依次取消9B14與1063C。它沒有在此清BFC0，也沒有改BFB1。`9ACE..9AE0` 在gp176為0時寫MMIO `0x40010810=2`，否則return；只能證明store，不可從地址和數值推論實體LED、聲音或腳位接線。

`9F3E..9F48` 將gp181寫25後tail9E94；`A57E..A58A` 將BED0寫1；`A58A..A5D0` 需要cfg4 bits1..2非零、bit5 clear、BED1為0才將BED1寫1、取消A2F2並tail13B5C(0)。cfg pointer與cfg4都是原body的fresh讀取，不是不可變設定快照。`A9F4..A9FE` 只清BEE1。

`AB9E..AC72` 完整body要求cfg4 recovery bits非零且bit5 clear、rawgear getterCEB0=4，再依trigger1/2/3要求cfg4 bits1..2分別為1/2/3。BEE0非零直接tailA58A；否則先設BEE1、請求A9F4延後清除。只有trigger1與gp354=0的這條分支額外呼AB2A(1)，再於class1/2且rawspeed非零時呼ACE2(1)。`CEB0..CEBA` 是讀BF40 byte；`10280..10286` 是讀gp80 halfword。`ACE2..AD16` 只在class1/2且8214(1)=0時tailAC72，沒有直接請求CAN。

`AB2A..AB9E`、`AA66..AA6C` 已一併fresh核對：gp354=0時off呼CEBA(1,1,0)，on呼CEBA(3,C264.bit8?2:1,0)。gp354非零時，BEE0等原argument直接return，否則B57E(13)；on且C264.bit8設時另請求AA66延遲300，AA66又呼B57E(13)。C264是RAM cache，這些body沒有證明其freshness。這些完整body接上BF0C/BF34 producer，仍不代表車端接受結果。

`13A62..13AF0` 的兩個連線slot檢查 valid handle、mode1、auth非零；有任一符合才讀81B0 clock。unsigned delta>34時先更新gp340再tail135D4(0)，否則請求 `9102(135D4,0,35,0)`；callback目標是135D4，並非13A62自排程。`13AF0` 開始是另一個函式，本批沒有把它混入13A62。

`135D4..13960` 的完整B0 builder重新fresh綁定：C790 byte非零在135D8/135DC直接return；否則先ROM+72清33-byte frame，再執行所有packed getter與兩次ROM+76 copy，最後才對各slot檢查handle、mode1、auth，並在13944呼8CFA(handle,0xB0,frame,33)。多數packed getter與輸出wrapper的細部來源已在第十四輪general-deep契約整理，本輪完整body重核不等於其所有下游都重新fresh閉合。[prior-source-bindings.json](prior-source-bindings.json) 固定所引用契約和原raw證據身份；[coverage-index.json](coverage-index.json) 列出這組尚待整合的getter/output邊。B0是狀態組裝/上報請求，並非CAN接受回覆。
