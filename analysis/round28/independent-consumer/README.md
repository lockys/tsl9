# R28：87C4 BLE 分塊 consumer 獨立契約

本次只讀固定 Runtime、canonical listing 與 R27 交付基線。fresh r2 重解 `87C4..8A3C` 的 **217 條／632 bytes**，逐條比對 raw BIN bytes、VA、size、opcode、直接分支目標；26個直接分支皆在函數內，15個 indirect call sites。五個來源／工具檔前後 SHA 相同。R27 基線 export manifest 為 round27／141 files，hash `c2bb51421441b0281e2f5f1feee55c486ff5438a6337aecc43865dc3ac55fb3d`，只是實作前的身份記錄。

[完整新解碼證據](evidence.json)、[逐次呼叫／live-load 契約](contract.json) 與 [唯讀查核程式](audit_static.py) 留在本目錄。原 BIN 未執行或 emulate，沒有網路、硬體、BLE／CAN／Flash，沒有更動 R27 或產品。Runtime SHA 為 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`，base8000；canonical SHA 為 `82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8`。

## 事件優先與返回值

原碼保存完整 entry a1 到 s0，只以低16bit的 bit15 做第一個 sign 判斷。正常分支以 XOR 回傳 remainder，其他 register bits 保留；scheduler 的 U16 prototype 仍需 ABI 證據，不能把 register-level 路徑默默截斷。

|順序|條件|行為|正常返回|
|---|---|---|---|
|1|low16(events) bit8000|ROM108 receive；非零 message 之 type176 才 ROM300(message+8,message[4])；所有非零 message 再 ROM104(original pointer)|events XOR8000|
|2|bit8|ROM420(entry task,0,19A78)|events XOR8|
|3|task不匹配兩個GP task byte|直接返回，沒有 handle／event1/2/4 處理|0|
|4|bit1|選chunk、設retry、post event2；或清total|events XOR1|
|5|bit2|allocate/copy/query/submit或清理／retry|events XOR2|
|6|bit4|ROM424(saved handle,12,24,0,200,saved task)|events XOR4|
|7|沒有已知bit|返回|0|

bit8000與bit8發生在 task 匹配之前。之後先比 GP+156，匹配就選slot0而不讀GP+160；否則才讀第二個task。duplicate task IDs永遠slot0。LBU task與完整 entry a0 比較；若新API只接受U8 task，需明示這是 scheduler contract。

選slot後只在 `885E` LHU一次handle，保存在s5跨ROM呼叫；entry task保存在s4。consumer **沒有 FFFE handle拒絕**，不能套用8CFA builder的額外gate。post／retry使用saved entry task，不重新讀GP task byte。一次 activation 只處理最高優先事件，沒有在函數內自動執行 remainder。

## SRAM 位置與 event1

slot=`2000B18C+1062*index`：retry byte@0、total U16@2、cursor U16@4、frame@6。descriptor=`2000BDF8+8*index`：attribute U16@0、chunk U16@2、allocated pointer U32@4。

event1 在 `8884/8888` 先讀total／cursor，保存後才 ROM316(handle,GP+136)。結果要**恰等1**；不等1則只清total。通過後 remaining=low16(saved total-saved cursor)，再依 signed16>0 判斷；非正也只清total，不清cursor／retry／descriptor／frame。

剩餘量為正才 ROM184(handle)，取 limit=low16(result-3)，把 min(positive remaining,zero-extended limit) 寫descriptor.chunk。然後slot.retry=10、ROM80(saved task,2)，忽略scalar並返回events XOR1。ROM316回呼中對total/cursor的變動不影響這次已保存remaining；ROM184後的descriptor.chunk被本地store覆寫。

|邊界輸入|原碼結果|
|---|---|
|total0,cursor1|remainingFFFF為signed -1，清total|
|total8000,cursor0|remaining8000為signed -32768，清total|
|total0,cursor8001|wrapped remaining32767為正，繼續取chunk|
|remaining6、MTU0或2|limit65533或65535，chunk6|
|remaining6、MTU3|limit0，chunk0；仍retry10並post event2|
|ROM316=3|event1拒絕；event2相同值卻通過bit0 gate|

ROM184的「MTU」名稱為用途推論；原碼沒有小於3／zero-chunk的額外拒絕，也沒有用已配置frame長度作下限保護。新實作不得把這些條件改成自行清理或成功送出。ROM88最後參數2的實體時間單位同樣未證明。

## event2 每個可觀察前綴與 fresh read

1. `892A` LBU retry。為零只清total並返回XOR2；不配置、不query，也不改cursor或descriptor pointer。
2. `8946` 讀descriptor.chunk，ROM296(handle,27,chunk,0,0)。`8954` **先無條件** SW回傳P至descriptor.pointer，之後才測P==0。
3. P==0時在 `89E4` fresh讀retry，mod256減一並store，再走ROM88(saved task,2,2)。沒有ROM300；即使provider把retry改成0，也照原碼減為255。
4. P!=0時 `8958/8960` 在allocator返回後fresh讀cursor與descriptor.chunk；ROM76(P,frame_base+cursor,chunk)。目的P沿用allocation回值，**不是**重新LW descriptor.pointer；copy scalar不使用。
5. ROM316(handle,GP+136)，這次只測**bit0**。bit0=0直接進ROM300清理。
6. bit0=1後才在 `89B0` fresh LHU GP+42，SH至descriptor.attribute；再ROM212(handle,&fixed_descriptor,0)。
7. ROM212非零與query拒絕共用ROM300(&descriptor,27)。ROM300返回後 `8994` 才fresh讀retry，mod256減一並store，再ROM88(saved task,2,2)。忽略兩個scalar並返回XOR2。
8. ROM212==0才在 `89C6/89CA` fresh讀cursor與descriptor.chunk，寫low16(cursor+chunk)，ROM80(saved task,1)，忽略scalar並返回XOR2。成功路徑沒有顯式free。

ROMtable function pointer本身也依原指令在各callsite重新load；provider版本若只以ROM offset代表identity，必須明示這是邊界模型，不能宣稱證明了實體table內容。全部明確準備的register operands、load/callsite與scalar用途見contract.json。

event2沒有重新核對remaining、builder max1039、source span或FFFE handle。外部若改變U16 chunk/cursor，原碼照當次fresh值呼copy／submit；未表示的來源應成為分析邊界，不能冒稱原機有早期拒絕。原機copy／allocator可能受這些參數影響，離線測試僅以合成provider驗證呼叫順序。

## 指標與 ownership 的證據界線

固定slot／descriptor是全域SRAM，非本地stack。P由ROM296提供、descriptor保存；ROM212拿固定descriptor位址，而非copy caller的stack。錯誤路徑交ROM300同一descriptor；query/copy/submit provider若修改descriptor或retry，後續fresh loads必須可觀察。成功沒有本地free，不足以證明ROM212接管哪份指標、是否立即複製、何時釋放或radio何時完成。

ROM296為packet allocator、ROM212為notification-submit、ROM300為其cleanup，是依用途作的**推論**。實體ROM prototype／result width／callee-saved規則、allocation來源與對齊、ROM300free深度、descriptor/data retention、IRQ／DMA交錯、實際scheduler與App接收均**未知**。這些界線不妨礙先做明示providers的freestanding C/C++ consumer；它們仍阻止宣稱實體BLE與可燒錄BIN已驗證。

## 下一步測試契約

API落地後，獨立fixture驗證混合events／unknown task／duplicate task、saved task/handle與ROM內RAM變更、signed16與MTU邊界、配置P==0時的先store、allocation後fresh cursor/chunk、query bit0與exact1差別、ROM300後fresh retry、ROM212後fresh progress、partial effect／HALT／TRANSFER與無fallback。[實測與五物件連結查核](verification.md) 記錄雙語host與RV32結果；native查核只證明新module的RV32 object／bundle，不能取代ROM／board ABI或原OTA接受證據。
