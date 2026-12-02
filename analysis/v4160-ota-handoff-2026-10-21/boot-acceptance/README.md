# Selected BOOT ID2580：Runtime 接收條件與相容性缺口

本輪 PASS 僅表示來源綁定的軟體 shape 查核通過，**不表示原機可更新、可啟動或 OTA-ready**。所選 BOOT 是12288B、catalog ID2580／server label V1.0.00，精確 SHA256：

```text
650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb
```

它逐 byte 等於先前保存的 API BOOT；沒有證明目前設備安裝此版。分析 base1000由原 header／reset jump等既存來源交叉支持，不是以檔案長度猜base。BOOT source只含 `[1000,4000)`，沒有root `[0000,1000)`、metadata實值或resident40000。

完整 Runtime76800B、SHA `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，及兩語言 source-identical offline BIN已重新比對。它是75個1024B頁：原分析位置 `[8000,1AC00)`；所選BOOT W的數值Flash目的為 `[08008000,0801AC00)`。不把Flash alias映射推成硬體事實。

## 寫APP的真BOOT路徑

| 來源PC | 所選BOOT的原始條件／順序 |
|---|---|
| 2202／2206 | `gp+139` active非零才繼續 |
| 2208／220C | GATT W精確n1026＝BE16 page2B＋資料1024B |
| 2210..2240 | `08008000 + page*1024`，unsigned offset guard `<=17F00`；窮舉所有u16 page得到0..95 |
| 2248..225E | source=payload+2；未對齊時向下移1..3B，nominal4004C copy1024，可能重疊；不假設memmove ABI |
| 2266..2274 | offset0/256/512/768各呼一次 **20E6**，每次必須返回才繼續 |
| 2282／2288／228A | 每4B先讀Flash，再讀live source；首個mismatch直接silent return21E2 |
| 2294／2296→2AA0→1848 | 成功請求empty W回覆；沒有完整頁echo |

四次20E6 wrapper依序clear CSR800 mask136、unlock、status49、erase、program256、lock、set同mask；不是儲存並恢復原CSR，也沒有獨立Flash-status成功回傳檢查。3044的真program量256B與已有FP_BOOT模型相符；busy／fault／nonreturn仍是backend條件。

75頁0..74全部通過上述數值guard；BOOT剩餘容量頁75..95不是本Runtime資料。這條case未見PageCount、已收bitmap、順序、整體hash或FirmwareID檢查；這是bounded source結論，不是所有root／resident全域不存在其他guard。

**不能使用 Runtime 9C4A 寫這份APP。** V4.1.60 Runtime的W方向是BOOT，mode0、目的08001000及page0..27。這份BOOT的APP方向是mode1、08008000及page0..95；兩者來源、命令guard、回覆及E/R條件分別保存。

## S／U／E／R、身份與版本

| 命令 | 所選BOOT source |
|---|---|
| S | `uint8(n-1)==14`，1C82返回 **0才match**，之後才22E2讀live mode；mode1成功。置active、cancel startup、呼2184 selector2但忽略其數值返回，再echo原payload/n。失敗清active、payload[0]=255再echo。不是strict n15 |
| U | 22A8先清active；再比較相同14B identity。成功請求一byte0回覆，不開啟W session |
| E | 只檢active；未重驗incoming payload／n／UID。clear active後排192C／200及20E2／400，請求empty E。排程不代表實際完成 |
| R | generic GATT2AD0及OTA21BE沒有page-read route。secondary的R是另一個reset事件，不能當成頁面讀回 |

UID helper只從 source核數值guard／14個byte比較；沒有取得或公開裝置UID。1C4A原碼請求nominal4004C從1FFFF7EC copy8、再從1FFFF7E8 copy6到out+8。這是未知ROM primitive的請求形狀，不證物理存取或外部ABI。

這些GATT case沒有已建立的Runtime版本／FirmwareID比對；catalog label、14B身份相等、additive checksums都不是vendor signature或原機相容證明。S回覆也不證metadata已持久化：2184最多5次嘗試，最後一次寫後不再讀驗；2126只明示copy8B，program256B的其餘248B未在該local frame初始化。已有模型正確保留這些未知，而非補零。

一般startup僅檢APP首byte6F；新Runtime通過這個弱shape條件。E排程的jump8000沒有經過該guard，也沒有證明完整75頁已收到才允許E。root policy、power loss／rollback及實體Flash layout仍缺。

## 已保存API／APK能證明多少

本輪只用本機5份JSON，不做新請求。每個hex page的BE16 index、1026長度及sum16 CheckCode全部重算：

| 保存的JSON | PageCount | BytesCount | PackSize | 組合payload |
|---|---:|---:|---:|---|
| BOOT | 12 | 12312 | 1026 | 同所選ID2580／650cbb… |
| Runtime | 75 | 76950 | 1026 | **舊32639d…**，不是ID2966／0ee641… |

這些JSON沒有PageSize欄位，不能只靠key名稱假設它與APK呼叫者的PageSize已完成綁定。所檢查ID2966 legacy回應不是上述page JSON；沒有在本輪 inspected carriers建立新ID2966的modern CheckCode capture。舊75頁checks不能不經核對就套到新BIN。

較早protocol報告把empty BOOT W推成「APK必拒絕」已不成立：新版sealed APK source/model證明declared length0保留buffer。乾淨buffer可成callback `[0]`，W的singlezero shortcut會接受；先前checksum失敗／timeout留下的stale buffer則有其他結果。這只是原接受式，**不證Flash完整echo或整頁Verify**。既有sealed reports保持原樣，本facts記錄這個修正。

## 適合C/C++重建的最小缺口

已有 `tsl9-contract-model` 的TC_BOOT命令／FP_BOOT program256／boot_startup／boot_ram，以及 `tsl9-apk-ota-contract` parser與W接受式，應直接沿用其正確局部契約。新 `tsl9-v4160-ota-contract-model` 是另一版本、反向寫BOOT，不能直接改常數冒充本BOOT。

實際可補的是選定ID2580的 **numeric/live command adapter**：保留UID原raw0match與primitive效果、UID返回後fresh mode、同一來源的重疊copy與2282→2288讀取次序、S忽略metadata數值返回但保留nonreturn/HALT/TRANSFER，以及empty W與clean/stale client buffer及外層retry/index/completion的組合。舊高階模型雖已有大體命令，沒有因此證明完整原numeric memory／callback／ROMABI；也不應重做已正確的BOOT Flash engine或虛構E的whole-image barrier。

無法由靜態本機資料跨越的條件包括：installed BOOT精確版本、root-loader、真MCU／resident、RAM／stack／IRQ、Flash alias／partition及容量、身份存取與匹配、BLE／TX／timer成功、metadata持久化、斷電恢復，以及APP source外1144B read-domain及後續runtime行為。這些都不能靠完整76800B source equality消除。

## 證據與唯讀重播

`source-map.json`保存所有輸入hash、bounded source spans及critical原始指令；927個已sealed raw rows重新與所選BOOT逐byte比對。新增三個靜態views覆蓋identity builder、response wrapper、Flash wrapper。8個raw operand突變通過同一非全檔hash gate而被拒絕；沒有CPU stepper、ISA仿真或變造封包。

原workspace cwd：

```powershell
python -B apk-analysis/tsl9-v4160-ota-handoff-2026-10-21/boot-acceptance/inspect-acceptance.py --check
```

此入口純host解析既有files，逐byte比對facts/source-map；不呼叫r2／compiler／網路，不寫舊scope或ROOT/D。`final-audit.json`封存本scope所有成員。沒有真UID packet、BLE／Flash I/O、provider或OTA-ready宣稱。
