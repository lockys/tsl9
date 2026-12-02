# 第二十二輪：event phase、設定路由與完整 BB dispatcher

這批證據把 R21 尚未展開的 `E0AA` 與 `1651A` 解到完整函式、間接表格與具體下游，保留對實際設定值與尚未解釋 helper 的界線。只讀既有 76,800-byte Runtime、base `0x8000`、SHA-256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`；沒有執行原 BIN、CPU 模擬、網路、BLE/CAN 或硬體操作。

[native-evidence.json](native-evidence.json) 是11個完整函式區間、2,803條 fresh r2 指令；[DISASSEMBLY.asm.txt](DISASSEMBLY.asm.txt) 提供 VA/file offset/raw bytes。全部指令逐條核對原 BIN 與 canonical listing 的 size/opcode，6個相對表的442項均重算目標並落在對應函式內。函式邊界來自相鄰入口、return/tail與局部CFG，沒有聲稱恢復原symbols。

[relevance-contracts.json](relevance-contracts.json) 保存重要結論的指令anchors與精確參數前提；[coverage-index.json](coverage-index.json) 列出10個間接位置、callback與未閉合邊。[action-leaf-ledger.json](action-leaf-ledger.json) 是完整253個BB table leaf的保守CFG call ledger，包含94個不同callee目標；它跟隨條件兩側，沒有計算CPU暫存器或執行目標程式。因此不能把其中每條路徑當成實際可達、每個callee當成已完成語意逆向。

## E0AA 的五種 phase 與免打擾事件

`E0AA..EA36` 的 ABI 是 `(event,count,phase)`，phase原全字 unsigned>4立即return。表 `19DD4` 的0..4項分別為 `E0D0/E9C4/E508/E7D6/E9D6`。其餘四個內部jump table也完整保存：phase0 event43..72、phase2 event5..87、phase3 count1..10、phase3 event14..74。來源：E0AA/E0AC/E0B0..E0CE與native-evidence.tables。

對**原event恰為82..87**這個有限前提，可證明以下分流：

| phase | 本函式內已確認的作用 |
|---|---|
| 0 | 呼AB12，低8位存gp262；B4EE非零時gp269設1；B532非零時gp270設1。這組event不進1651A、17048或16F4A分支 |
| 1 | tail `15378(255)`，仍受BB通用admission與pending flag支配 |
| 2 | B532為0、gp270為0、原count恰為2時才用event table；82..86直接到E5B8，87到E74A，呼 `17048(low8(843A() XOR1),1)`。其他count對這組event不選動作；最後清gp269/270 |
| 3 | 依B4EE、gp269及count table分流後，對這組event只清gp269/270並return；不進1651A/17048/16F4A |
| 4 | 先呼 `15378(255)`；82..87都略過event55/56/68的額外分支並return |

phase2的87→E74A是 `19E60` table index82，82..86對應index77..81，已對原相對word逐項驗證。toggle使用原enable byte的XOR1與低8位，沒有改成 `!enable`：例如非正常值2會變3。17048能否接受非零enable仍由其gp175 gate決定；本輪重用R20完整核心證據，不把呼叫發出當成enable已成功。

這張表的前提不能悄悄放大成「所有EA36事件」。R21的106EC會產生82..87，但EA36某些phase使用state record原有的last byte；未知初始RAM或其他writer下不能直接假設last也在82..87。BFB8初始化、所有writer與task交錯的證據須由整合報告接上。E0AA其他event的完整body雖已保存，這張有限參數表沒有將那些分支判為無關。

`B4EE..B504` 讀 `0x2000C22F`，回傳 `(byte&0x60)==0x40`；`B532..B546` 讀 `0x2000C230`，回傳 `(byte&0x30)==0x20`。它們是cached record bits，沒有在此取得新硬體狀態。phase0會將結果鎖存到gp269/270；phase2除讀當下B532外也檢查已鎖存的gp270，兩次讀取不能合成同一個不可變bool。證據：E0D0..E11C、E57E..E58C、E74A..E75C、E824..E844、EV02/EV03/EV11/EV12。

## 1651A 是設定驅動的 fanout

`1651A..165CC` 的event保留原32位。第一個迴圈每次重新讀 `U32(gp96)`，掃offset0、2、…、252的127個 `(event_u8,action_u8)` pair；每個相等項都呼 `15378(action_u8)`，沒有命中即break。因此event80/81從AC72送進此函式後，可能觸發零個、一個或多個設定動作。不能猜一組固定BB action，也不能把所有設定值當成沒有副作用。

第二個迴圈處理index1..35、offset=`7*index` 的兩組7-byte records。每次重新讀gp100與gp104 pointer：record前兩bytes的低9位要等event，byte1 bit1要設，才分別呼 `1775E(0,index)`、`1775E(1,index)`。兩組讀取是有序的；第一組呼叫可能改RAM，後續不能當成同一時點的設定快照。record0不在這個迴圈；它由其他task/default分支使用。

gp96/gp100/gp104是RAM pointer words `0x20004060/64/68`，不是這個函式內的固定ROM表。R22 config-report分工追查了初始化、預設內容與upload路徑，尚未提供裝置此刻的實際RAM內容。這裡完整還原的是路由與guard，並非證明使用者硬體目前設定了哪些動作。證據：1652E..1654E、16552..165B6、EV06/EV07。

## 1775E、record queue與task邊界

`1775E..177D0` 只先檢查原unsigned index<=35；kind原全字為0時重新讀gp100，請求ROM+76將所選7-byte record複製至stack。record control bits10..15中的bit0/1決定是否更新gp367/gp368，更新值都來自record byte6 bit7。然後呼17650。這個入口不重新檢查record內event/enable欄位；1651A的guard與其他直接呼叫者的admission要分別說明。

kind非零時將index低8位寫gp376，直接請求ROM+88 `(task=gp108,event=2,delay=2)`。它沒有在這個body複製gp104內容；實際event2 handler在174CC，R22 config-report分工提供其完整來源。ROM實作與實測時間單位仍未知，不能將delay2當成已測得毫秒或回覆成功。

`17650..176CC` 對 `0x2000C8A8` 起的ring queue請求插入7-byte record。入場先讀C8AA到s1，之後又重新讀同byte做capacity<=15判斷；copy後重新讀C8A9、C8AA更新write index與count。若入場s1為0，即使後面的fresh capacity/read不同，仍會tail1743A(255)。這些前後讀取和外部ROM copy不得合併成單一靜態snapshot。

copy前的raw write-index沒有先mask，只有寫回 `(old+1)&15`；queue初始化與其他writer需另外證明。`1743A..17474` 直接請求ROM+88 `(task=gp108,event=1,delay=2)`；原argument非零隨即return。argument為0的完整body另有gp378 gate與取消17474，但17650這個tail傳255，不進那條分支。task註冊/174CC/17474由同輪另一分工交叉綁定，沒有把ROM post當成callback已執行。證據：17762/1776A/17784/1779A/177A8/177B8/177CA、17656..176CA、17450..17468。

## 完整 BB dispatcher 與 BB255 的真實作用範圍

`15378..1651A` 已完整fresh反組譯，並非只有入口。table `1A378` 的253項對應action1..253，全部相對目標都重算；[action-leaf-ledger.json](action-leaf-ledger.json) 保存每個leaf的可達區間、call/tail與return，不遺漏共用跳轉後的callee。它也列出無動作的重複table項，沒有把253項視為253個已實作功能。

admission順序如下：cfg4 bit3設時，只允許 `low8(action+6)<=2` 的值先通過；其次gp357非零會清gp357並直接tail `17DFA(0,3,1)`，不進原action table；然後才以 `low8(action-1)<=252` 選table。1651A傳來的是U8 action，但其他caller傳原全字時仍保留這些截斷差異。

因此 `15378(255)` 並非直接呼免打擾stop。cfg4 bit3設時它在早期return；bit3 clear且gp357非零時才進上述共享request分支；否則255超出table範圍而return。這是E0AA phase1/4需保留的共享副作用。

`17DFA..17E26` 設request metadata、清counter，依第三參數決定replace或OR既有mask，再tail17D52(0)。BB255這條分支使用replace-zero。`17D52..17DFA` 可能因共享狀態延後自身，也可能呼 **in-BIN `17A22`**，之後按request/counter重排或遞迴。同輪[root consumer-deps evidence](../consumer-deps/evidence.json) 已補17A22的完整dense CFG：建立ID4F3、DLC3、channel0 record，從C924讀U32寫入data0..3後呼12864；此body沒有初始化data4..7。這是具體record/transport請求，不能改名成外部ROM或無副作用return。宣告DLC與實際拷貝/傳送路徑的關係由root整合，沒有在此宣稱實體stop已執行。

與DND直接相關的BB18/19/20 leaf已在full ledger對上17048；完整核心沿用R20，state/guard沿用本輪callsite anchors。其餘設定動作可能進94個不同helper；即使完整dispatcher組語已取得，這些helper的所有下游語意尚未全部閉合。本報告不以configured action未知為理由刪除這個需求。

## 查核、敏感資訊與剩餘義務

[audit.py](audit.py) 的 `--verify` 全程唯讀：fresh r2、原bytes/size/opcode、所有條件分支與442個相對項、11個AUIPC callback位址、重生253-leaf CFG ledger、12組語意anchor，以及保存ASM/coverage逐項比對。它沒有執行BIN或把CFG遍歷稱為模擬。BIN/listing/r2 hash前後相同。對共享BLE dispatcher已知含憑證的13EFC/13F00指令pair，只在RAM做匹配檢查，確認新scope沒有相同pair；沒有將秘密bytes、值、opcode或其digest輸出或另存。

尚未完成的實質義務：request-mask的record/transport結果整合；94個configured action helper的已存在/新增證據整合與尚缺語意；未知instance config table對實際動作選擇的限制；EA36 storedlast invariant與callback交錯；外部ROM scheduler/record copy實作與硬體結果。這些被區分為in-BIN可繼續分析、未知RAM輸入、以及BIN外實作三類，沒有把一般困難或共享依賴改名成外部限制。
