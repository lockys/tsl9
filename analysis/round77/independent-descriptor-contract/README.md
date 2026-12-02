# R77 四個 descriptor 的證據界線

結論：目前保留的呼叫者與兩版公開 header 足以建立條件 ABI 模型，仍不足以證明四個原物件的資料範圍。本研究不准入 48 bytes、不讀 payload、不配置替代物件，也不改產品。`target_ready=false`。

| 原位址／目前 UND | 位址形成 PC → 間接呼叫 | 原始 register／slot | 公開 header 候選型別 |
| --- | --- | --- | --- |
| `19A78`／`__tsl9_ble_const_19a78` | `8A2A/8A2E → 8A34` | `a2=19A78,a1=0,a0` 保持原輸入；`401A4` | `gapRolesCBs_t` |
| `19A94`／`__tsl9_ble_service_callbacks` | `8F94/8F98 → 8FA4` | `a3=19A94,a2=16,a1=4,a0=gp`；`40130` | `gattServiceCBs_t` |
| `1A300`／`__tsl9_ble_event_ro_1a300` | `121FC/12200 → 12204` | `a1=1A300,a2=1A30C,a0` 保持原輸入；`401B0` | `gapBondCBs_t` |
| `1A30C`／`__tsl9_ble_event_ro_1a30c` | `121F4/121F8 → 12204` | 同上，第二個 descriptor 在 `a2` | `gapCentralRoleCB_t` |

證據來自已保留的 R40/R60/R72 程式碼 JSON 與 R77 frontier，沒有新讀原 BIN、canonical、descriptor、initialized data、identity 或 ROM 內容。`contract.json` 每一列保留 exact PC、原 bytes/opcode、參數與限制；`evidence.json` 保留選定 CFG 路徑、完整公開 struct/typedef 摘錄、來源版本與雜湊。

cached V1.40 header 的 `BLE_LIB_JT(n)` 位址模型為 `40000+34+n*4`，三個 slot 分別對應 `GAPRole_PeripheralStartDevice(92)`、`GATTServApp_RegisterService(63)` 與 `GAPRole_CentralStartDevice(95)`。這是候選 API 對照，不能證明原機 provider 的版本、型別或可呼叫性。GATT 的 `a1=4` 與 `a2=16` 在候選宣告中是 `numAttrs` 與 `encKeySize`，並非 descriptor byte length。

V1.30 固定 revision `64be9554615df522899579633530fd234d685682` 的本機選定摘錄，以及 V1.40 固定 revision `baef0054588f4826548429ff4e7a9257d752ef2f` 的完整 cached header，都列出以下完整三欄位：

| 型別 | 欄位順序 |
| --- | --- |
| `gattServiceCBs_t` | `pfnReadAttrCB,pfnWriteAttrCB,pfnAuthorizeAttrCB` |
| `gapRolesCBs_t` | `pfnStateChange,pfnRssiRead,pfnParamUpdate` |
| `gapBondCBs_t` | `passcodeCB,pairStateCB,oobCB` |
| `gapCentralRoleCB_t` | `rssiCB,eventCB,ChangCB` |

這些欄位的 typedef 均為函式指標。採 4-byte function-pointer／4-byte alignment 的 RV32 模型時，offsets 為 `0/4/8`、候選 `sizeof=12`，四份合計 48 bytes。此計算不是已安裝 provider 的 ABI 證據；亦未將本機 host `sizeof` 當原機結果。V1.30 本機保存的是選定完整結構摘錄及原下載者記錄的整份 header digest，不冒稱整份 V1.30 原檔仍在本機。其選定 definitions 沒有上述三個 API macro 宣告，故 API slot 宣告對照只取完整 cached V1.40；初次 checker 對摘錄覆蓋率的錯誤假設及修正保留在 `validation.json`。

三個呼叫點的 descriptor address construction 到間接 call 間，沒有 descriptor field load。故可直接證明的「呼叫者讀取 descriptor bytes」是 0，這不表示物件長度為 0，也不表示 ROM 不讀它。兩個 StartDevice 選定前綴的 24／35 個 syntactic CFG nodes 均沒有較早 call 或 `a0` writer，故可證該路徑傳入 raw entry `a0`；公開宣告的 `uint8 taskid` 仍只是候選型別。GATT 使用 `s0` 作 ROM base 的已保留來源也經核對。

三處 provider status 都沒有用來確認成功：`8A36` 覆寫 `a0`；`8FA8` 在下一次呼叫前覆寫它；`12206` 形成 event result，common return 在 `122C6` 覆寫 `a0`。不能宣稱註冊成功。descriptor 的函式位址、null 欄位、provider 立即讀取或延遲借用、lifetime、packing 及真實最小 extent 仍未知；相鄰數字位址也不能證明原始物件邊界。

下一步需要能把實際 numeric slots 綁到特定 provider ABI 的保留來源，以及該 provider 的有限欄位讀取／copy length／後續 lifetime 證據。取得這些後才能提出精確資料准入範圍。不能用 header 相似、缺少 UND 的壓力或空 callback 代替證據。PCB／ROM provider／BOOT／OTA 實機完成條件仍獨立存在。

本包使用 R76 retained prior-product manifest `3e9365037a1bce2240dc6ea94ad0871386baf071900636f9c052d1ee80baa041`（424 files／273 inputs），不將它重標成後續 R77 產品。R77 `SCOPE.md` 僅綁最初 2241-byte exact prefix，後續新增 scope 不屬於本研究。沒有網路、native producer、編譯、target 執行／模擬或硬體操作。

`audit.py --verify` 是唯讀封存與輸入 hash 回讀。`validation.json` 是有限 host metadata 反例，包括漏掉第三欄位、錯誤 slot、把 4／16 或 adjacency 當 extent、以及破壞 raw `a0` 保持的前綴；不代表 firmware 或 ROM 的行為測試。封存後停止修改六個檔案。
