# R31：官方候選 ABI 與 no-context thunk 可行性

結論：可以針對**明確指定的官方候選 ABI**編寫 no-context C thunk，供完整或混合設計共用。這只確認候選 header 型別、RV32 layout 與 target caller/carrier 相容，不確認 TSL9 實體resident ROM、完整callee保存行為或能燒錄。

[最終精確證據](final-evidence.json)包含輸入SHA、header行號、三個候選ROM slot／16-byte prefix、fresh target disassembly及C11／C++17 compile-only物件。[audit.py](audit.py)全程離線。[candidate_probe.c](candidate_probe.c)只有編譯期型別／offset assertions與合成callback table，不能裝到原硬體，也不是功能重建或實體thunk。另保留[首次通過證據](evidence.json)；後續加上alignment assertions與17個input guard，最終收據以final-evidence為準。

## 固定來源與版本界線

- 完整raw header：hardware/wchble_rom.h，WCH V1.40／2024-01-02，快取SHA `fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e`，來源commit `baef0054588f4826548429ff4e7a9257d752ef2f`；header history顯示相同bytes首次位於commit `9596a13c17504c6a03d1e405b7448b658b2ea031`。
- R9 cached official-header.json：pin `64be9554615df522899579633530fd234d685682`，宣告V1.30／2023-07-01，VER_FILE V1.3，當時raw header SHA `647a185941fedeb6ba16d544d9bca91a6f53219bb649a5513b59abeb21a9a94c`。目前只保留選定逐行excerpts，沒有該版本完整raw header；不能說重新核對過當時全部bytes。
- 同pin的official-hex.json記錄raw HEX SHA `42766be9b9aea7a819b61ee6bdb6c49c47838b2177947a460364888c4b621c57`。目前可核對cached table與16-byte callee prefix，沒有找到完整raw HEX或304／324／420完整body；未執行R9–R11含fetch的舊script，也未發網路請求。

三個API aliases、三個selected callback typedefs與兩個callback structures在V1.3 cached excerpts及完整V1.4 header去除空白後相同。V1.4 raw header的底層scalar typedef與attribute/event layout已實際編譯；V1.3未快取的完整型別內容沒有被假稱重新驗證。官方header亦標示軟體／binary供WCH微控制器使用；未確認板級身份前，這些產物只作本地研究。

## 宣告 ABI 與 target caller 對照

所有以下型別都屬**官方候選**，非實體ROM身份證明。`bStatus_t`為uint8；RV32 pointer32位元；role state為uint32；arguments按C ABI由編譯器處理。

| ROM slot | 候選函式型別 | target觀察 |
|---|---|---|
| 304／JT63 | uint8 status(gattAttribute_t*, uint16 numAttrs, uint8 encKeySize, gattServiceCBs_t*) | 8FA4 operands：GP、4、16、19A94 |
| 324／JT68 | uint8 status(uint16 connHandle, gattAttribute_t*, uint8* value, uint16 len, uint16 offset, uint16 validCfg) | 8B6A tail保留a0..a4，明設a5=1 |
| 420／JT92 | uint8 status(uint8 taskID, gapBondCBs_t*, gapRolesCBs_t*) | 8A34 operands：保留task a0、a1=0、a2=19A78 |

304的4與16在此候選ABI下分別對應attribute數量與最小encryption-key size；16不是attribute stride這個operand。候選gattAttribute_t恰好也16 bytes，故**有條件**可計4筆array佔64B；這不能回寫成已證實的物理ROM extent／mapping。

324最後的1在候選ABI是uint16 validCfg，header `GATT_CLIENT_CFG_NOTIFY=1`；write callback最後的uint8 method則是另一個參數，原target tail有意將該register覆寫。不能混同兩種原型。R30可攜API保留raw32 operands是instruction-level合約；真正候選C ABI wrapper才使用uint16／uint8入口型別，不能偷偷縮窄可攜model後宣稱原流程等價。

## Callback types 與表範圍

GATT write型別：`uint8_t(uint16_t, gattAttribute_t*, uint8_t*, uint16_t len, uint16_t offset, uint8_t method)`，無context。其他兩欄是read與authorize callback，並非語意上的reserved slot；target只剛好放NULL。

Role state型別：`void(uint32_t state, gapRoleEvent_t*)`；parameter型別：`void(uint16_t handle, uint16_t interval, uint16_t latency, uint16_t timeout)`，均無context。中間欄是RSSI callback，target放NULL。

| 候選struct | RV32 size／alignment | offsets |
|---|---|---|
| gattAttrType_t | 8／4 | UUID len0、UUID pointer4 |
| gattAttribute_t | 16／4 | type0、permissions8、handle10、pValue12 |
| gattServiceCBs_t | 12／4 | read0、write4、authorize8 |
| gapRolesCBs_t | 12／4 | state0、RSSI4、parameters8 |
| gattCharCfg_t | 4／2 | connection0、value2 |

target carriers經fresh raw核對：19A94的12B `{0,8B2E,0}`與候選GATT表吻合；19A78的12B `{8A3C,0,8778}`與候選role表吻合。它們只有數值identity，不能作新版image的可執行pointer。candidate-probe中真正C函式指標的readonly表也實際編譯：GATT+4一個R_RISCV_32 relocation，role+0／+8兩個；未將context插入ROM表。

候選permission bit20表示AUTHOR_WRITE，對應target先return8的gate；attribute UUID len2／pointer+4及handle+10也吻合。state event的link-established handle在+10，terminated在+4，與既有BL各branch讀取一致。這是額外相符證據，仍不足以唯一識別實體ROM。

## 候選 ROM consumption 的可見範圍

slot table在cached候選映像：304→4CDC4、324→4B346、420→6D38C。每個entry只快取16 bytes，重新以r2靜態decode，未執行：

- 304 prefix先判a0是否NULL，再走不同路徑；未到保存／複製callback table的程式。
- 324 prefix在a4非0時分支，及a3不等於2時分支；這支持候選offset／length入口檢查，但未知分支全貌、完整status與後續value／CCCD存取。
- 420 prefix明見將task a0以byte存於候選地址20003261，並判a1是否NULL；尚未看到a2 role table的消費或保存。

沒有完整callee，故**不知道**callback table是copy或retain、保存在哪、何時再次呼叫、IRQ／task環境、是否同步、CCCD payload是否留存、完整ownership／allocation／free。header說table在register/start時由application提供，但未形成確切retention保證。GATT write header另說blePending有回覆與free payload責任；本輪沒有走pending或free，也不把這段規則推廣成所有路徑ownership。

## 可共用的 native thunk 邊界

完整與混合設計都可以用同一組**原型精確的普通C函式**作candidate tables入口，從已初始化且穩定的單一binding找到可攜machine，再建立live borrowed views。不能把R30帶context／da_flow*的函式cast成官方型別，也不能原樣把portable descriptor交ROM。

真正實作前還需：

1. 決定no-context thunk如何取得穩定machine、初始化先後、唯一實例、非重入／IRQ與錯誤處理。
2. write只有在DA_RETURNED且status低8bit已知時才能回對應uint8 status。HALT／TRANSFER不是uint8錯誤碼；必須有明確且可證明的非返回或fail-stop政策，不能捏造SUCCESS或隨意status。
3. void role callbacks不回傳model scalar，但也不能吞掉HALT／TRANSFER；同樣需要上層控制轉移政策。
4. 用真正linked C table地址傳register，重建完整attribute storage及pValue lifetime；ROM可能retain的table／state應持續有效，直到有反證。
5. 用獨立板級證據pin physical ROM、GP／RAM／startup／clock／IRQ。混合設計還需證明保留原碼與新碼共用RAM／global pointer／stack時不衝突；完整設計仍須實作所有providers與startup。

因此，本輪只交付條件化ABI與compile-only可行性，不新增實體adapter、OTA封裝、dummy linked image或Flash操作。

## 驗證與修正記錄

fresh Runtime核對3段共278 instructions，raw/canonical/r2一致；兩carrier各12B。C11／C++17 probe皆完成RV32 ET_REL，0 undefined；layout array為8、16、8、10、12、12、12、4、32（最後是V1.4 gapRoleEvent_t union size）。精確object／compiler SHA及command在evidence。

查核過程有兩個本地工具／probe修正：raw header不是UTF-8，讀取改成逐byte Latin-1映射以保留ASCII宣告，未改原檔；初始probe誤假定link-established handle+4，編譯器明確指出+10，已依header及既有BL分支修正，沒有改產品期待值。所有來源與R30產品177files／manifest身份在查核前後不變，沒有網路、原BIN執行／模擬或硬體。
