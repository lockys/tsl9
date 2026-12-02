# R34 原機／OTA 條件

已新增 context／EXTI／RTC 真實原生 C/C++，仍未達到可刷寫 BIN 的條件。

| 必要條件 | 現況 | 尚缺證據 |
| --- | --- | --- |
| Reset／clock／BB／LLE／觀察向量 | 原生 ET_REL 元件已有 | 最終地址、硬體入口 ABI、callback 有效性 |
| Context restore8440 | 真實78B本體、slot0 MEPC／29regs／CSR | 原始 frame producer、ECALL／核心上下文機制；不能套用 LLE frame |
| EXTI16D22 | 真實76B本體、兩次 fresh pending／ack／flag | 真實板級輸入、硬體 IRQ 上下文 |
| RTC19928及完整helpers | 真實5函式78B、4符號跳轉閉合 | 原板RTC／EXTI語意、無逾時輪詢終止條件 |
| CAN與計時器IRQ | 12A34／977C仍明確外部依賴 | 原生完整移植與相關初始化、排程、收發依賴 |
| 連結配置 | 7個外部符號仍未定義 | data／bss／ROM／Runtime地址與相容性證明 |
| MCU／PCB／ROM | 未確認 | 實體型號、可核對的資料與ABI |
| 最終映像、功能、OTA | 未完成 | 完整配置、完整功能、stack／IRQ、安全的板級及更新驗證 |

RTC polling保留原碼無逾時行為，沒有執行。只憑離線編譯／byte equality不能宣稱能啟動、可藍牙刷寫或原車功能安全。固定輸入是server V4.1.00而非原機V4.1.60 dump。

