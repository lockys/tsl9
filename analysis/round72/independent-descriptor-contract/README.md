# R72 descriptor ABI 與 callback 整合契約

結論分兩層：本機既有官方 V1.30／V1.40 宣告與 original caller高度相符，能支持有來源的 API／三個函式指標**參考候選**；仍不能無條件宣稱原 `19A94` 的物件大小、指標內容或實體 resident ROM ABI。**本輪沒有admit、讀取或重建19A94／19A78資料。** 候選與缺證見 [contract.json](contract.json)，可重現證據見 [evidence.json](evidence.json)。

`8E82` caller的 `s0=0x40000`，`8F90 LW304(s0)` 讀的是 **0x40130**。`8F94/98`將19A94地址放a3，a2=16、a1=4、a0=gp，8FA4間接call。原caller不讀descriptor欄位；ELF僅有size0／NOTYPE／UND的地址symbol，沒有長度。

公開header的function table base是40000+34，JT63落在40130。兩版本同樣宣告 `GATTServApp_RegisterService(pAttrs,numAttrs,encKeySize,pServiceCBs)`，service CB結構有read／write／authorize三個函式指標。在官方RV32／ILP32與自然對齊條件下，公開型別候選是12B、offset0/4/8；這不是憑名稱猜3words。**a2=16在該公開原型是encKeySize，a1=4是attribute數，都不是descriptor byte／word長度。** 也不能由a0=gp反推opaque initializer的attribute array內容或範圍。

參考來源完整區分：本機full V1.40 header243882B由固定commit `baef0054588f4826548429ff4e7a9257d752ef2f` 保留；V1.30則是既有selected宣告JSON，來源commit `64be9554615df522899579633530fd234d685682`，不是本機完整header或ROM。V1.3標記／兩版同ABI提高候選可信度，不能代替actual resident image匹配、consumer access footprint或原始資料證據。

另一個候選也可具體定位：admitted callback的8A26讀ROMbase+420＝401A4＝JT92；公開原型是 `GAPRole_PeripheralStartDevice(taskid,pCB,pAppCallbacks)`，a1=0、a2=19A78。通往8A22的branch由883A而來；entry→87E4→8836→883A→8A22→8A34這條路上無call或a0寫入，所以raw a0沿用callback入口值。不能加mask、補literal taskid或宣稱實際prototype已驗證。公開`gapRolesCBs_t`有state／RSSI／param-update三個函式指標；仍不由此admit原19A78範圍。

下一個有價值的離線證據問題是：以兩版明確header＋caller作為**條件假說**，另行明定一個至多12B候選data-only窗口／停止條件，才檢查原word值與既有function boundaries／NULL／unresolved address carriers的關係；不得從public default initializer填表或因a2=16擴讀16B。若要把候選型別升級成原資料的確定ABI／extent，還需匹配revision的consumer實作／對應資料或等價access-footprint證據。當前沒有此證據，也沒有完整local resident ROM可補它。此處是下一個bounded admission的設計，不是本輪讀取授權或資料成果。

callback整合計數已獨立從retained code operands推導：632B／217ops，15個間接call、無新directcall；5組AUIPC/ADDI分別指向B18C×2、BDF8×2、19A78×1。重用existing BLE-state symbol；新中性RAM point BDF8保留為size0 NOTYPE、同一NOBITS容器，offset32248，無新allocation或extent；19A78保持opaque UND。三個existing87C4 HI sites（8ED0／8F5A／8F6C）變U→D，新增5HI23＋5LO24。

| 層 | baseline R71 | 預期R72（兩descriptor仍UND） |
|---|---|---|
| BLE unit |5body／946B／8UND／32reloc／2public |6／1578B／9UND／42reloc／3public |
| platform |285physical／329names／71public／44hidden／217UND／1830reloc |286／330／72／44／218UND／1840reloc |
| code-only layout |288groups／RO1441B |289groups／RO1441B不變 |
| memory layer |37bindings／180UND／RO1577B／35152NOBITS |38bindings／180UND／RO與NOBITS不變 |

因此不能把本輪宣稱為「總UND減少」：platform增加一個，memory不變；有用進展是具體callback closure與新地址義務被正確揭露。相同known-direct init query應仍120body／159sites，address frontier7/9扣除87C4三site後為6/6；不將新callback當成ordered direct execution，亦不把其新data refs混入該有界query。

完整舊BLE source27660B與memory source6778B必須作prefix guard；37原bindings、136Bopaque initializer來源與全部old code／RO保持。新BDF8 alias不能繼承OBJECT type或擴充NOBITS。新native／host guard需保存舊frozen provenance；BLE已有append歷史，應另外核完整上一版27660B，而非只守早期16524B。memory container也需其6778B完整prefix證據。仍不證ROM成功、heap extent、provider、實體MCU／IRQ／BOOT／OTA。

有限metadata反例見 [validation.json](validation.json)。本包只建立契約，不審查R72新實作、不執行target或下載任何來源。封存見 [final-audit.json](final-audit.json)；封存後停止寫入。
