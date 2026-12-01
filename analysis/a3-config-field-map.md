# A3 76-byte config — settable field map (firmware-enumerated)

> 離線靜態，從韌體自己對 config 的讀取點反推 = 模組「接受/使用」的設定欄位（權威，不猜碼）。
> 目的：列出原廠 App 透過 A3（`tx(163)`）可設定的模組欄位，供 `tsl9-updater` APK 補齊。
> 對象 V4.1.60；未執行、未碰硬體；行為/實體效果未證。

> ⚠️ 更正（重要）：先前版本把「A3/A0 的 BLE payload 位移」與「內部 `config_records` RAM 位移」
> 混為一談。兩者**不是 1:1**。證據：APK 以 `info[3] & 1` 當「app/boot 模式旗標」，而
> `config_records[3]` 的 bits0-3 是免打擾間隔——同一個 byte3 不可能兩者皆是，故 **BLE payload
> 版面 ≠ `config_records` RAM 版面**（至少低位 bytes 不同）。因此：
> - **A0/A3 payload 位移**只有 25/29/30 經 APK＋OEM 文件交叉確認（body 類，已可安全設定）。
> - **`config_records` RAM 位移**（免打擾 3-8 等）是模組內部結構，**其對應到 A3 payload 的位置
>   尚未解出**；在解出前，**不可**把 payload byte 3-8 當免打擾設定寫入（會是猜測，且可能覆蓋身分/模式 byte）。

## 兩種版面（務必分開）

`__tsl9_config_records` 位於 RAM（`RAM_origin+34704`），經 `*(GP+84)` 指標存取（GP=`0x20004000`）。
A3 收到的 76-byte payload 由 A3 handler「解析後」寫入內部狀態；A0 回應由 A0 handler「序列化」送出。
payload byte 與 `config_records` byte 的對應由這兩個 handler 決定，**非天然 1:1**。

## 欄位（依版面分類）

### A0/A3 BLE payload 位移（已確認、APK 可安全設定）

| payload byte | bit(s) | 遮罩 | 欄位 | 來源 | 已在 APK? |
|---|---|---|---|---|---|
| 0 | all | 0xFF | 硬體型號（gate 哪些設定適用；app 稱 `info[0]`）| APK＋OEM 文件 | 是（`accessLayout`）|
| 3 | 0 | 0x01 | app/boot 模式旗標（**非使用者設定**）| APK `eligibilityGate` | 讀取用 |
| 25 | 3-4 | 0x03 | 副駕便利進出（PASSENGER_EASY，max 2）| APK `AccessSetting` + OEM 文件 | 是 |
| 29 | 2-4 | 0x07 | 前備箱把手（FRONT_BOX_HANDLE，tsl7）| APK `AccessSetting` | 是 |
| 29 | 5-7 | 0x07 | 充電口把手（CHARGE_DOOR_HANDLE）| APK `AccessSetting` | 是 |
| 30 | 6 | 0x40 | 遠光閃三次（blinkHighBeam）| APK + OEM 文件 | 是 |
| 18-23 | — | — | 原廠接收設定時清零的狀態區（非使用者設定）| OEM-BODY-ALIGNMENT | 保留清零 |

### `config_records` RAM 位移（免打擾等；對應到 payload 的位置**未解**，先不要寫）

這些是韌體內部 RAM 結構的位移，**不是** A3 payload 位移。要加進 APK 必須先解出它們在 A3
payload 的對應位置（見下方 handler 解碼）。

| config byte | bit(s) | 遮罩 | 欄位（免打擾/notify）| 來源 |
|---|---|---|---|---|
| 3 | 0-3 | 0x0F | 間隔/計數 `n`（週期 2000/3000/5000-step）| `dnd_actions.cfg_value(3,15)` ×3 |
| 4 | 0 | 0x01 | 隨機抖動啟用 | `cfg_value(4,1)` |
| 4 | 3 | 0x08 | 旗標（task 分支）| `cfg_value(4,8)` ×2 |
| 4 | 4 | 0x10 | 旗標（observed gate）| `cfg_value(4,16)` |
| 5 | 0-1 | 0x03 | 子選項（2-bit）| `cfg_value(5,3)` |
| 6 | 0 | 0x01 | 啟用（init 時 enable）| `cfg_value(6,1)` |
| 7 | 0-2 | 0x07 | 等級（enable 時 cfg*960000）| `cfg_value(7,7)` |
| 8 | 4 | 0x10 | gate 旗標 | `cfg_value(8,16)` ×3 |

**重點更正**：免打擾欄位存在於**內部 `config_records`**，但它們**在 A3 payload 的位置尚未確認**，
所以目前**不能**安全地加進 APK（APK 只能透過 A3 payload 設定）。body 類（25/29/30）已實作。

## 更深更正：`config_records` 是「記錄表」，不是扁平設定區

`target_bridge_frame.c` 的 `0x82c8` handler 顯示 `__tsl9_config_records` 被當成**記錄表**遍歷：
以索引 `s2` 走訪，每筆讀 `id=lhu(+2)`、`type=lbu(+5)`、`flag=lbu(+4)`，依請求 id 查表命中後
呼叫表函式並以 **C0（192）** frame 回應。免打擾的 `cfg_value(offset)` 讀的 `p=*(GP+84)` 是**某一筆
記錄的指標**，offset 3-8 是**記錄內**位移，不是扁平 config 的位移。

**結論（重要）**：
- 扁平 **A3 payload 設定**（access 25/29/30、lighting 30.6）＝ APK 已實作的機制，對該機制而言完整。
- **免打擾等設定在記錄表內**，**不是**用 A3 扁平寫入設定的；要設定它們需要**記錄表的 BLE 讀/寫
  協定**（與 A3 扁平 config 不同的命令路徑，疑似走 C0/記錄查詢）。用 `setAccess`（A3 扁平）去寫
  免打擾會是錯的。

因此「把免打擾加進 APK」的前置從「解 payload↔config 位移」再細化為：**先解出記錄表的 BLE
讀/寫命令協定**（哪個命令、record id、記錄內欄位的 wire 格式）。或取得原廠 `app-service.js` 直接得知。

## ✅ 已解：A3 payload ↔ config_record 位移對應（`config_record[k] = payload[24+k]`）

反組譯 A3 handler（span `0x14290`+）確立：A3 收到 76-byte payload 後，`0x1432e`/`0x14340` 以 ROM
memcpy 把 **payload[24..39] → config_record[0..15]**（另一塊 payload[59..74] → record[0x60..]）。
因此 **`config_record[k] = A3/A0 payload byte (24 + k)`**。

交叉驗證（與 APK 既有設定一致）：access `payload[25]`=record[1]、`payload[29]`=record[5]、
`payload[30]`=record[6]。所以免打擾記錄位移換算成 payload：

| config_record | → payload byte | 欄位 |
|---|---|---|
| record[3] bits0-3 | **byte 27 bits0-3** | 免打擾間隔/計數 |
| record[3] bit4（→`0x9B02` PA1 latch）| **byte 27 bit 4** | **免打擾啟用**（`0x14302` 直接呼叫 `0x9B02`）|
| record[4] | byte 28 | 旗標 |
| record[5] bits0-1 | byte 29 bits0-1 | 子選項（byte29 bits2-7 = access，已在 APK）|
| record[6] bit0 | byte 30 bit0 | 啟用（init；byte30 bit6 = blinkHighBeam）|
| record[7] bits0-2 | byte 31 bits0-2 | 等級 |
| record[8] bit4 | byte 32 bit4 | gate |

**已實作**：`tsl9-updater` 的 `VehicleControls.setDnd()`／`dndEnabled()` 用 **byte27 bit4** 設定免打擾
啟用（經 A3 76-byte 快照只改該 bit、A0 讀回確認），JVM 測試通過。其餘免打擾子欄位（間隔/等級等）
可同法擴充。先前「記錄表協定不可達」的判斷至此更正：免打擾設定**就在 A3 扁平 config**，只是位移經
`+24` 偏移，APK 既有 A3 round-trip 即可安全設定。

## （舊節）A3 payload ↔ 扁平 config 的位移對應

要讓 APK 能設定免打擾（或任何 `config_records` 欄位），必須先解出：
- **A3 parse handler**：把收到的 76-byte payload 寫進內部狀態的哪些位置（payload[i] → config[j]）。
- **A0 serialize handler**：把內部狀態序列化成 A0 回應的哪些 payload 位置。

只有確立 payload↔config 的對應，才能把免打擾欄位的 payload 位移算出來並安全寫入。
在那之前寫 payload byte 3-8 = 猜測，且 payload byte3 已知是模式旗標，會覆蓋身分/模式。

## 待解碼的讀取點（roadmap，權威來源）

全韌體共 **26 個 `__tsl9_config_records` 讀取點**，分佈 9 檔；逐點解 asm 可補齊剩餘欄位與
精確 bit 語義：

```
target_ble_event_helpers.c:21,52        target_ble_queue_callbacks.c:11,27,199
target_ble_service_events.c:14,566(+2),573,633   target_bridge_frame.c:12,44
target_config_storage.c:13,97           target_dependency_closure.c:24026,24065
target_runtime_memory.c:64,65,66,67     target_startup_callbacks.c:920,1521(+2),1530
target_settings_accessors.c:2957,3011,3912(+2),3921   ← 主要 accessor 層
```
`+2` 的讀取點（`__tsl9_config_records+2`）顯示 byte 2 另有用途（待解）。`target_settings_accessors.c`
是主要設定存取層，優先從它解碼。

## 方法與限制
- 欄位由韌體「讀 config 的位置＋遮罩」反推，不是猜碼；body 類另有 APK/OEM 文件交叉佐證。
- DND 欄位語義來自 `dnd_actions.c` 的 `cfg_value(offset,mask)` 用法；部分 bit 的「使用者可見意義」
  仍需對照原 App 文案（原 App 源不在 repo）。
- contract-model（`dnd_actions.c` 等）為抽象 IO 介面；offset/mask 具體，但模型非原機執行。
- 全程離線靜態；未經實機；不可燒錄。

## 對 APK 的下一步（已依更正調整）
1. **先解 A3 parse / A0 serialize handler**，建立 payload↔config_records 位移對應表。這是能否安全
   加入免打擾等設定的前提；在此之前**不**新增 payload byte 3-8 設定。
2. 對應確立後，才把免打擾欄位換算成 payload 位移，比照既有 `AccessSetting`（offset/shift/mask/max）
   加進 `VehicleControls`，沿用「A3 76-byte 快照只改目標 bit、A0 讀回確認、hw-type gate、新鮮度/密碼
   guard」。免打擾屬通知行為（非車輛致動），gate 比照 lighting（不加 P 檔/零車速）。
3. 逐一解 26 個讀取點，補齊其餘欄位，並同樣先確立其 payload 對應。

> 另一條更快、更準的路：取得原廠 `app-service.js`（1.2.7 APK 內），直接得知原 App 曝露了哪些設定
> 及其 payload 編碼，免去逐一解 handler。目前該檔不在 repo。
