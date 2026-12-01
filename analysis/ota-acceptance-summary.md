# OTA 接受條件彙整：還原路徑中未發現簽章

本文彙整「TSL9 模組的 OTA 映像接受是否受密碼學簽章鎖定」的靜態逆向結論，
用來判定路線 B（在逐位元組重現的原廠映像上 patch → 重算 wire 加總 → 走原 OTA）
是否可行。

> 範圍與免責：以下全部來自**離線靜態**重建與合成 host 測試，未操作硬體、未執行原
> APK/韌體、未模擬 MCU、未連 BLE/CAN/UART/Flash。被分析的 BOOT 為 catalog
> **ID2580 V1.0.00**、來源證據為 **V4.1.00**，**未證**等同使用者硬體實際的 V4.1.60。
> `native_BIN=false`、`OTA_ready=false`。本文不是刷機許可，也不證明任何改檔映像會被
> 真實裝置接受。

## 判定

在還原出的 OTA 接收 / 驗證 / 寫入 / BOOT 跳轉路徑中，**找不到任何 RSA/ECDSA/Ed25519
簽章或映像加密**。映像「完整性」僅靠三層可被重算的機制：

| 層 | 機制 | 位置/來源 | 可否改檔後重算 |
|---|---|---|---|
| 傳輸 wire | `55 7F \| cmd \| BE16 len \| payload \| sum8`（8-bit 加總） | `experiments/tsl9-apk-ota-contract`（APK 1.2.7 接收 parser/Verify/W 接受式） | 可。已證兩個互補 byte 改動仍通過加總 → 加總 ≠ digest |
| 寫入 W | 頁 program/erase 後**逐 word 回讀比對**（verify-after-write） | `analysis/boot2580-ota-page-conflicts`（PC `2282..229c`）、`boot2580-w-range/-w-erase` | 可。寫入=目標即通過 |
| BOOT 跳轉 | 一般啟動**只檢 APP 首 byte `0x6F`**；另有 metadata-selector 路徑可繞過此檢查或留在 BOOT，成功 E 後可直接跳數值 `0x8000` | `analysis/tsl9-ota-image-contract-2026-10-21/README.md` 第 4 點 | 可。入口維持合法跳轉（首 byte `0x6F`）即可 |

此外，repo 工具鏈裡的「SHA 封印 manifest」**不是裝置會驗的簽章**：
`analysis/ota-full-image-offline-contract.md` 明載「固定 digest 是本地回歸基準而不是簽章」，
且負例顯示相反兩 byte 修改仍通過加總，證明「加總不能取代 digest」——該 digest 只是本 repo
重現性基準。

## 證據來源（切片）

- `analysis/tsl9-ota-image-contract-2026-10-21/README.md`（第 4 點：BOOT 接受/跳轉不驗證完整映像，只檢首 byte `0x6F`；metadata-selector 可繞過）
- `experiments/tsl9-apk-ota-contract/`（wire 接收/`Verify`/W 接受式的可讀 C11/C++17；sum8；`Verify` 僅比對收到的非空前綴，非簽章）
- `analysis/boot2580-ota-page-conflicts/README.md`（W 頁 program/erase、逐 word 回讀比對、頁數值範圍與保留區衝突）
- `analysis/ota-full-image-offline-contract.md`（固定 digest = 本地回歸基準，非簽章）
- `analysis/v4160-ota-handler-2026-10-22/status.zh-TW.md`（狀態表：重建 BIN 的「實際接受、CRC／簽章規則、失敗與復原證據」仍列為尚缺）

## 對路線 B 的意義

路線 B 在**靜態證據上並未被簽章擋住**。一張「入口首 byte 仍 `0x6F`、各頁 sum8 正確」的
改檔映像，依還原的 BOOT 邏輯會被接受並跳入。先前列為成敗分叉的「簽章鎖」——目前證據
傾向**不存在**。成敗分叉因此從「密碼學」移到「版本符合 + 安全實證」。

## 必須標註的前提（未通關）

1. **版本不符**：分析對象為 ID2580 V1.0.00 / 來源 V4.1.00，未證等同使用者 V4.1.60 模組實跑
   的 BOOT；不同版本仍可能新增檢查。
2. **未經實機證實**：全程離線；沒有人實際燒過改檔映像觀察接受與復原。
3. **變磚/復原風險**：`boot2580-ota-page-conflicts` 顯示 W 數值可觸及 `[0x08008000,0x08020000)`，
   與保留/metadata 區（如 `0x08077b00` 一帶）可能有數值衝突；擦除粒度、alias、掉電復原均未證。

## 實機最小實驗計畫（路線 B 驗證）＋ 復原預案

目的：把「可能沒鎖」變成「確定沒鎖」，並證 patch→OTA 可被接受且可復原。**只在備用/工作台
模組上做，不要對車上模組實驗。**

### 前置（取證，不改任何東西）
1. 備妥**一顆專用備用 TSL9 模組**（非車上那顆）、穩定供電、與現有 App/OTA 工具。
2. 先用既有 App 完整**備份當前官方映像**：完成一次正常 OTA 讀回（R 路徑），保存原始
   76,800B 映像與其 sum8/SHA，作為 golden/復原映像。
3. 擷取該模組的 **A0 版本 / OTA 握手回應**，比對是否仍是「sum8 + 回讀 + 首 byte `0x6F`、無簽章」
   行為；若發現額外檢查，停止並回報（版本前提破裂）。

### 對照實驗（最小改動、可逆）
4. 取逐位元組重現的原廠映像，做**單一無害 byte patch**（選一個不影響啟動/控車、且在可讀
   切片中語義已知的位元組；入口區不動，確保首 byte 仍 `0x6F`），重算受影響頁的 **sum8** 與
   任何頁級加總。
5. 走 OTA 寫入改檔映像，觀察：W 是否逐頁被接受（回讀比對通過）、E 是否安排跳轉、重啟後
   A0/行為是否如預期。
6. **立即驗復原**：以步驟 2 的 golden 映像重新 OTA，確認模組回到原狀。

### 復原預案（任一步異常即執行）
- **軟復原**：重新 OTA golden 映像（首選）。
- **BOOT 殘留**：若 APP 首 byte 檢查失敗，BOOT 應停在 BOOT 等待下一次 OTA——保持供電、重試
  golden 映像的 OTA；不要斷電中斷寫入。
- **硬復原（備案）**：若模組有 SWD/UART 調試腳位，準備 WCH 燒錄工具（CH32V208 候選）直接
  回寫 golden 映像。**此法需拆機與接線，僅限備用模組。**
- **放棄線**：若 golden 重寫也無法恢復，該備用模組即視為實驗損耗；**絕不**用車上模組重試。

### 通過判準
- 改檔映像被逐頁接受、重啟後行為符合 patch 預期，且 golden 映像能完整復原 → 路線 B 全線
  可行，單一控車功能自製韌體落到數天級工作量。
- 任一檢查發現簽章/額外校驗或無法復原 → 回到路線 A（需實機 ROM/記憶體取證），或停止。

## 明確不主張

本文不證明：改檔映像一定被 V4.1.60 實機接受；OTA 無其他未還原的校驗；寫入不會觸及保留區；
失敗必可復原。以上皆需上節實機實驗取得證據後才能宣稱。
