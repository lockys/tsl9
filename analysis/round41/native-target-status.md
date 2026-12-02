# R41 原機與 OTA 條件

| 條件 | 本輪證據 | 尚缺 |
| --- | --- | --- |
| BLE服務入口 | 真12388／17freshROM calls／五pairs，原caller已defined | ROM ABI、112BE／11844 callback、三RAM layout |
| RTC啟動 | 真1986A、198AA及完整12helper，所有25directedges有本體或共享alias | 196B0 callback、task/event／ROM ABI與物理行為 |
| RTC校正 | 真18FEE1066B，signed DIV／freshMMIO／RET後tail保留 | MCU／振盪器與計時器映射、物理校正結果、無界wait前置條件 |
| 共用底層 | 兩strong hiddenalias與舊body同section/value/size，無重複碼 | final layout／ROM執行契約 |
| 連結與資料 | 十二物件ET_REL，24public＋2hidden／37UND；無新RAM/ROdata | 15layout/data、17directcallee、5callback-address refs；initialized data／stack／alias/lifetime |
| 原機／OTA | 尚未驗證 | 實體MCU/PCB、ROM/IRQ、V4.1.60 dump與差異、final linked image／短跳距離、更新封裝與原機驗證 |

完整runtime與保留原底層的hybrid策略尚未由使用者選定，不自行決定。全程offline不執行／模擬target、不處理UID/VIN、不操作BLE/CAN/UART/Flash/硬體。尚無可燒錄BIN，goal保持active。
