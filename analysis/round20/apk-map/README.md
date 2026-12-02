# R20 APK 名稱、A1 與狀態映射

2026-10-18；只讀既有封裝 APK 解包文字、固定 Runtime 與 canonical listing。沒有執行 APK／JS／BIN／SO、模擬器、網路請求、裝置、CAN／BLE 或刷寫；沒有更動重建模型。所有引用片段均限選定函式／編譯 UI token，沒有保存整條 minified JS、UID／VIN、秘密值或驗證資料。

## 可確認的對應

| 路徑 | 封裝 APK 的靜態內容 | 結論範圍 |
|---|---|---|
| 更新前檢查 | `chunk_14`：hw 3、5、6、7、8、19 且 `on & 1` 為真，顯示「升级前必须先关闭免打扰」，確認 callback 發 `tx(161,[0])` | 廠商在這組硬體的更新提示中，把這個狀態稱作「免打扰」 |
| 相同命令、其他硬體 | hw 4、10 且 `on & 1` 為假，顯示先打開「SIM卡」，callback 發 `tx(161,[1])` | A1 命令號本身沒有跨硬體通用的「免打扰」語意 |
| 主頁開關 | 同組 hw 3、5、6、7、8、19 的 UI 有「AP辅助状态」；編譯 token 67=`enter`、68=`(on>>0)&1`；實際 renderer 把 label token59 放入 `tE4`，並把 `bindchange67/checked68` 的 switch 放入同一節點 | 更新提示「免打扰」與主頁「AP辅助状态」對應相同 `on` bit0／A1 路徑，兩個名稱不能當成兩套已獨立驗證的功能 |
| 主頁 A1 handler | `enter(e)` 發 `tx(161,[e.detail.value ? 1 : 0])` | UI 只送 bool；不是直接呼叫 Runtime native 函式 |
| 另兩個狀態 | 「车辆AP状态」取 `on` bit5、handler=`switchControl`；「AP恢复状态」取 `fxp` bit0、handler=`setApAutoState`，後者發 A6／166 | 不應把 A1 enable、車輛 AP observation 與 AP 恢復狀態混在一起 |
| 收到狀態 | A0／160、A1／161、A3／163 共用 `rxCallback` 分支；上述硬體組從 `r=18` 依次讀 `fxp=i[18]`、`on=i[19]` | 這是 UI 接收資料的格式；A1 callback 分支存在，不等於每次 A1 寫入都會同步收到 A1 ACK |

固定 Runtime 的 A1 caller `0x14704..0x14716` 重新以 r2 解碼：讀 payload0、`snez a0,a0`、`a1=1`、在 `0x1470E` 呼 `0x17048`，再跳 `0x13EAE`。因此不是將任意 payload byte 原樣傳給 helper，而是 `17048(payload0 != 0, 1)`。這只是 caller window，完整 `17048` 的 gate、scheduler、callback 與 consumer 由本輪 native 分工另列。

getter `0x843A` 是完整兩條指令：讀 `gp+364`（`gp=0x20004000` 時為 `0x2000416C`）、return。A0 builder 在 `0x132BE` 呼此 getter，把原值先放到 `39(sp)`，再 OR 其他 getter 的左移值。`0x133B6` 以 `20(sp)` 為 payload，`a1=160`、`a3=76` 呼 `0x8CFA`，所以此 byte 的 payload index 是 `39−20=19`，與 APK `on=i[19]` 一致。這不是實車 AP 完成／接受回覆。

## 保存設定與資料來源

`chunk_3` 的 `enable_save` 顯示名稱為「是否保存状态」，row 的 hw_ver 限定 `[3,5]`。寫入分支先將選值 bit0 OR 到 payload byte30，但 hw6、7、8、19 會把整個 `i[30]` 設為0；解析分支讀 `i[m+6]&1`，其 `m=24`，同樣是 byte30。這是設定 payload 與 UI 的靜態投影，不是 RAM enable 的持久化、Flash 寫入成功或重啟保留證據；不能因 APK 有這個 row 就宣稱 hw19 會保存 A1 狀態。

APK 接收時優先用已載入的 `deviceinfo.hw_ver`，否則用 payload byte0；`getinfo` 處理結果把 `e.hw_ver` 轉 Number、`e.name` 作名稱。此分工沒有請求／使用遠端服務，也沒有把既有私有 getinfo 內容納入報告。既有 TSL9 與 hw19 的關聯不能由這些抽象分支獨立證明為使用者裝置的確切硬體分類。

限定搜尋 `apk-analysis/miniapp` 直接子層34個 `*.js`：字面值 `TSL9` 與 `remoteFunctionList` 各0次；「免打扰」2次，是整合 app-service 與 chunk14 的重複封裝。`getFunListJs` 讀本機 `FunListJs` cache，並組 `fun=funlist.js` 從 `getjson` callback 取資料。這證明存在外部／cache 功能表資料入口，沒有取得當次返回的按鈕／功能名稱；零命中不代表遠端 label、變體韌體或其他資源不存在。未新增 live query。

## 目前模型與證據品質

現有 `general_ble.c` SHA-256 仍為 `d28de43706c43f5fdc9832858f983b490e3c2e280395f97813fecbc2282cba90`，A1 已重建 bool 化與 `a1=1` 的 native request 邊界。`src` 直接子層30個 C／H 檔，以不分大小寫 `0x17048\b` 搜尋只在此 caller 出現1次；本分工沒有發現此 helper 的原生語意實作。這個有明確 root／glob／query 的負面結果不涵蓋外部 backend 或測試 fixture，也不能宣稱功能完成。

[evidence.json](evidence.json) 保存8個完整檔案 SHA／大小、21段原文的 UTF-8 byte 與 UTF-16 codeunit 半開區間及片段 SHA、5組 native spans 的 VA／file offset／raw bytes／opcode。Runtime 76,800 bytes，SHA `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`，base `0x8000`；canonical SHA `82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8`。5組共26條指令逐條與新 r2、canonical 及原 BIN bytes 相符。

[audit.py](audit.py) 的 `verify` 重新讀取所選原文、重新搜尋同一限定 root、執行5個唯讀 r2 `pdj` scope，再與保存證據完整比較。`emit` 只輸出白名單摘錄，不寫原檔或證據檔；持久產物透過 native apply_patch 建立。驗證結果見 [verification.json](verification.json)。這些是本機靜態一致性檢查，沒有裝置已安裝版本、ROM ABI、實際排程／時間、CAN 接受、車端效果或道路驗證。
