# 原機可燒錄條件

**尚無可燒錄BIN，目標active。** rv32imac／ilp32是目前所用工具配置，不足以證明精確實體MCU。

| 項目 | 現有證據 | 未閉合 |
| --- | --- | --- |
| DA／RP／DR／BT／RTB | 同源C11／C++17、host及RV32部分連結、直接C calls | 所有必要事件／原機整體功能 |
| queue／consumer | 完整8CFA／87C4本體指令對應，合成82-byte分塊提交 | 實體ROM、allocation／descriptor ownership、radio／IRQ |
| callback | 保留ROM420/424 operands及19A78邏輯table身份 | 新linked callback table、resident-ROM prototype／retention |
| RAM／啟動 | provider widths／partial effects、固定來源地址 | 精確GP／data／BSS／stack、startup、linker、IRQ保存／dispatcher |
| 硬體／更新 | 固定BOOT與server V4.1.00唯讀研究、既有OTA主機模型 | MCU／PCB／BOM／Flash／CAN／watchdog、image metadata／接受／恢復／實體測試 |

沒有取得使用者V4.1.60原機dump。完整Runtime或保留原下層的混合策略尚待使用者決定；不得猜Flash位置、宣稱可完整還原原始碼或將ET_REL轉raw後冒稱可燒錄。

下一步可離線追查19A78回呼表、相關入口與ROM邊界及啟動/IRQ鏈；硬體與OTA相容仍需要對應證據，不能由主機綠燈替代。全程不連硬體、不刷寫。
