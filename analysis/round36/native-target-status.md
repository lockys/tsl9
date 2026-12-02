# R36 原機與OTA條件

| 條件 | 本輪證據 | 尚缺 |
| --- | --- | --- |
| Runtime入口／loop | 真正6個原生本體，reset MEPC可連到defined入口 | 所有callee初始化／功能、opaque scheduler callback有效性 |
| 初始化次序 | 原14calls＋tail，首clock leaf已實作 | 14個實際初始化／tail callee未移植 |
| EXTI／CAN消費 | 全尾段／fresh reads／CSR時序原樣 | 8個不同功能callee未移植、ROM及共享queue語義 |
| 核心clock | 完整174B leaf、fresh MMIO／GP lookup／clock效果 | data table內容、新alias、實體clock/MCU測量 |
| 原data／BSS | 136B copy／35016B zero覆蓋原slots／Timer | 新版資料型別、pointer relocation、完整配置與初始化 |
| 最終link | Runtime入口符號已定義 | 8個layout/data＋22個實際callee；compressedcall placement／range |
| 原機／OTA | 未完成 | ROM／IRQ／stack、完整功能、V4.1.60對照與實際更新相容性 |

UND數字只描述這個partial-link邊界，不是剩餘工作量或實機就緒百分比。沒有dummy callee、虛構callback／ROM或猜測配置；目前不是可燒錄BIN。

