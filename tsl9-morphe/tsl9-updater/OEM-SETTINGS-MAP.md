# 原廠 TSL9 App BLE 設定對照表（權威）

來源：原廠 APK（SHA-256 `10d7d92f…`）內小程式 `app-service.js`（SHA-256 `c5eb7ae8…`）的 `pages/set/set.js` `tx()` 序列化器 + 選項表。離線解包比對，非實機。每項寫入 76-byte A3/A0 設定的一個欄位。

## 編碼
- **index**：儲存值 = 選項位置（0,1,2…）；**val**：儲存值 = 選項的原始 val（遮罩後）。
- hw 空白 = 全硬體；`tsl7` 項僅 hw7 顯示，其餘項非 hw7 顯示（與原廠一致）。

## 更正（重要）
前幾輪誤把韌體內部 PA1/timer 當「免打擾/DND」：實際上 **byte27.4=`led` LED燈開關（val 0=開/1=關）**、**byte27.0-3=`time` 滾輪操作時間**、**byte31.0-1=`BLEPWR` 藍牙信號強度**；無「DND」此物。已於 0.7.16 以本表的正確名稱/選項/編碼取代。

## 完整欄位表

| id | 名稱 | byte | shift | mask | enc | tsl7 | hw | 選項數 |
|---|---|---|---|---|---|---|---|---|
| autoSportMode | 自动运动模式 | 24 | 0 | 0x07 | index |  | 全部 | 8 |
| backHazardRearFogLight | 倒车后雾灯照明 | 24 | 3 | 0x01 | index |  | 全部 | 2 |
| autoParkBrake | 自动强驻车 | 24 | 4 | 0x01 | index |  | 全部 | 2 |
| KERS | 能量回收制动 | 24 | 5 | 0x07 | index |  | 全部 | 6 |
| pluseHighBeam | 远光爆闪速度 | 25 | 0 | 0x07 | index |  | 全部 | 6 |
| frontRightEasyAccess | 副驾便利进出 | 25 | 3 | 0x03 | index |  | 全部 | 3 |
| stoppingMode | 停止模式设置 | 25 | 5 | 0x03 | index |  | 全部 | 4 |
| OffAPAutoWiper | 关闭自动雨刮 | 25 | 7 | 0x01 | index |  | 全部 | 2 |
| beep | 提示音音量 | 26 | 0 | 0xff | val |  | 全部 | 21 |
| time | 滚轮操作时间 | 27 | 0 | 0x0f | val |  | 全部 | 9 |
| led | LED灯开关 | 27 | 4 | 0x01 | val |  | 全部 | 2 |
| pluseHorn | 脉冲喇叭速度 | 27 | 6 | 0x07 | index |  | 全部 | 6 |
| rand | 滚轮随机时间 | 28 | 0 | 0x01 | val |  | 全部 | 2 |
| apAutoOpenType | AP恢复 | 28 | 1 | 0x0f | index |  | 全部 | 12 |
| mianSwitch | 模块总开关 | 28 | 3 | 0x01 | index |  | 全部 | 2 |
| automdr | AP自动辅助 | 28 | 4 | 0x01 | val |  | 6,7,8,9,19 | 2 |
| fsd | EAP辅助 | 28 | 5 | 0x01 | index |  | 全部 | 2 |
| lr | 模块自动操作 | 28 | 6 | 0x03 | val |  | 5,6,7,8,9,19 | 4 |
| ModeMDR | AP辅助方式 | 29 | 0 | 0x03 | val |  | 19 | 3 |
| TimeOpenFrontBox | 门把手开关前备箱 | 29 | 2 | 0x07 | index |  | 全部 | 8 |
| TimeOpenChargeDoor | 门把手开关充电口 | 29 | 5 | 0x07 | index |  | 全部 | 8 |
| enable_save | 是否保存状态 | 30 | 0 | 0x01 | val |  | 3,5 | 2 |
| openDoorHazardLight | 开门双闪灯 | 30 | 4 | 0x01 | index |  | 全部 | 2 |
| pluseFrontFogLight | 前雾灯爆闪 | 30 | 5 | 0x01 | index |  | 全部 | 2 |
| blinkHighBeam | 远光闪3次 | 30 | 6 | 0x01 | index |  | 全部 | 2 |
| backHazardLight | 倒车双闪灯 | 30 | 7 | 0x01 | index |  | 全部 | 2 |
| BLEPWR | 蓝牙信号强度 | 31 | 0 | 0x03 | val |  | 3,6,8,9,19 | 3 |
| APSpeedExit | AP超速退出 | 31 | 2 | 0x01 | index |  | 全部 | 2 |
| oneClickOpenAP | 一键AP | 31 | 3 | 0x01 | index |  | 全部 | 2 |
| apHighBeam | 手动远光 | 31 | 4 | 0x03 | index |  | 全部 | 3 |
| pluseRearFogLight | 后雾灯爆闪 | 31 | 6 | 0x01 | index |  | 全部 | 2 |
| jg | 加减时间间隔 | 32 | 0 | 0x0f | val |  | 全部 | 10 |
| hornLinkedHighBeam | 喇叭联动远光 | 32 | 5 | 0x01 | index |  | 全部 | 2 |
| highBeamLinkedHorn | 远光联动喇叭 | 32 | 6 | 0x01 | index |  | 全部 | 2 |
| dblclickMDR | 双击开关辅助 | 32 | 7 | 0x01 | val |  | 3,5 | 2 |
| jj | 自动加减类型 | 33 | 0 | 0x03 | val |  | 全部 | 4 |
| turnLightPriority | 转向灯优先 | 33 | 2 | 0x03 | index |  | 全部 | 3 |
| dynamicBrakeLight | 动态刹车灯 | 33 | 6 | 0x03 | index |  | 全部 | 3 |
| gentryHorn | 低速轻鸣笛 | 34 | 4 | 0x07 | index |  | 全部 | 8 |

## APK 狀態
- 0.7.16 以 `OemSettings.java`（本表資料化）＋ `VehicleControls.setOem/oemValue/oemShown` ＋ 車控頁通用「原廠模組設定」清單實作，依模組 hw 型號過濾顯示，沿用「寫完整快照只改目標欄位＋A0 讀回確認」安全模式。
- 既有 access/lighting（便利進出/前備箱/充電口/遠光閃三次）保留原實作，與本表一致。
- 排除 hw9/10/20 的 rgb/wl5/btn 變體（byte24/25 與 Tesla tsl6list 重疊，屬其他模組型號）；`airAutoArid`（t+ 區塊，僅 76-byte 延伸）暫緩。
- 未經實機；選項語意（秒數/百分比等）為原廠標示，實際效果需當面驗證。
