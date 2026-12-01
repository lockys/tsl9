# A3 76-byte config — settable field map (firmware-enumerated)

> 離線靜態，從韌體自己對 config 的讀取點反推 = 模組「接受/使用」的設定欄位（權威，不猜碼）。
> 目的：列出原廠 App 透過 A3（`tx(163)`）可設定的模組欄位，供 `tsl9-updater` APK 補齊。
> 對象 V4.1.60；未執行、未碰硬體；行為/實體效果未證。

A3 設定與 A0 資訊共用同一個 **76-byte config block**（韌體符號 `__tsl9_config_records`，
透過 `*(GP+84)` 指標存取；GP=`0x20004000`）。下面是目前已反推的欄位。

## 已確認欄位

| byte | bit(s) | 遮罩 | 欄位 | 來源 | 已在 APK? |
|---|---|---|---|---|---|
| 0 | all | 0xFF | 硬體型號（gate 哪些設定適用；app 稱 `info[0]`）| `target_settings_accessors` 135d4 讀 config[0] 分支 | 是（`accessLayout`）|
| 3 | 0-3 | 0x0F | 免打擾間隔/計數選擇 `n`（interval 週期 2000/3000/5000-step）| `dnd_actions.cfg_value(3,15)` ×3 | **否** |
| 4 | 0 | 0x01 | 免打擾隨機抖動啟用 | `dnd_actions.cfg_value(4,1)` | **否** |
| 4 | 3 | 0x08 | 免打擾旗標（task 分支）| `dnd_actions.cfg_value(4,8)` ×2 | **否** |
| 4 | 4 | 0x10 | 免打擾旗標（observed gate）| `dnd_actions.cfg_value(4,16)` | **否** |
| 5 | 0-1 | 0x03 | 免打擾子選項（2-bit）| `dnd_actions.cfg_value(5,3)` | **否** |
| 6 | 0 | 0x01 | 免打擾啟用（init 時 enable）| `dnd_actions.cfg_value(6,1)` | **否** |
| 7 | 0-2 | 0x07 | 免打擾等級（enable 時 cfg*960000）| `dnd_actions.cfg_value(7,7)` | **否** |
| 8 | 4 | 0x10 | 免打擾 gate 旗標 | `dnd_actions.cfg_value(8,16)` ×3 | **否** |
| 25 | 3-4 | 0x03 | 副駕便利進出（PASSENGER_EASY，max 2）| APK `AccessSetting` + OEM 文件 | 是 |
| 29 | 2-4 | 0x07 | 前備箱把手（FRONT_BOX_HANDLE，tsl7）| APK `AccessSetting` | 是 |
| 29 | 5-7 | 0x07 | 充電口把手（CHARGE_DOOR_HANDLE）| APK `AccessSetting` | 是 |
| 30 | 6 | 0x40 | 遠光閃三次（blinkHighBeam）| APK + OEM 文件 | 是 |
| 18-23 | — | — | 原廠接收設定時清零的狀態區（非使用者設定）| OEM-BODY-ALIGNMENT | 保留清零 |

**重點**：**免打擾本身（config bytes 3-8）就是一組原廠 A3 設定，而我們的 APK 尚未曝露**；
這是「原 App 有、我們沒有」最明確的一批可設定項。body 類（25/29/30）已實作。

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

## 對 APK 的下一步
1. 把 **DND 設定（bytes 3-8）** 比照既有 `AccessSetting` enum 加進 `VehicleControls`（offset/shift/mask/max），
   以 A3 76-byte 快照只改目標 bit、A0 讀回確認的既有模式接線。
2. 逐一解 26 個讀取點，補齊任何還沒列出的欄位。
3. 每個新設定沿用既有 hw-type gate（`accessLayout`/tsl7）與 P 檔/零車速/新鮮度/密碼 guard。
