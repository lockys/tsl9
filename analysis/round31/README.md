# 第三十一輪：原生 reset 與時鐘初始化

已加入 [startup_clock.c](../../experiments/tsl9-contract-model/src/startup_clock.c)／[介面](../../experiments/tsl9-contract-model/src/startup_clock.h) 與 [target_reset.c](../../experiments/tsl9-contract-model/src/target_reset.c)／[介面](../../experiments/tsl9-contract-model/src/target_reset.h)。這次包含真正 RV32 volatile MMIO 路徑及 naked reset／register shim，並非呼叫原 BIN。**尚無最終 ELF 或可藍牙燒錄的 BIN**。

固定樣本仍為 server V4.1.00，非原機 V4.1.60 dump。上一輪交付已重新查核：177 程式檔、85 分析檔、5 備份與所有先前 sealed packages 保持完整；上輪是實際進度。

| 原始證據 | 本輪實作 | 實際限制 |
| --- | --- | --- |
| Runtime reset183FE..18492、BOOT2BD8..2C6C，各40 instructions | Runtime reset C 裸函式：gp/sp、word copy/zero、BC0/804/mstatus、mtvec、呼原生 C clock、mepc、JAL x0 ROM handoff及兩mret/self-loop尾部 | 新版配置以8個 linker symbols 留待證明，非硬塞原 data/vector/main 地址 |
| Runtime1849E..18588，93 instructions | 完整 SystemInit C：所有 fresh reads／ordered writes、兩組 no-op CFG read/write、4096次初始等待及fresh bit17重讀、後續兩個無timeout等待 | 不宣稱實測頻率、電晶體或時鐘硬體身份 |
| 原 clock leaf 的可見暫存器效果 | native48B shim保存a0/a1/a6/a7/t0..t6/ra；兩正常返回路徑恢復a2/a3與a4/a5 | 新增C呼叫、堆疊與中斷時序需額外gate，不宣稱逐byte相同 |
| fixed candidate ROM headers304/324/420 | [條件 ABI 核對](independent-abi/README.md) | 候選 C 型別／表布局通過，physical ROM identity、完整retention/ownership仍未知 |

主 host staging 的時鐘與 GATT 整合共2 suites，C／C++各8組458 checks、0失敗；[收據](verification-staging.json)。時鐘自身5組153 checks；獨立 fixture 含每次MMIO存取的寬度／mask檢查，數字不可當作原BIN覆蓋率。初次測試有空trace索引錯誤，已修正測試並保留 [RED 原始與有效基線](tdd-red/README.md)，沒有將崩潰當成有效RED。

時鐘 C／C++ 一物件部分連結2,736／2,856 bytes，3 exports、5 defined relocations、0 undefined／writable allocated section；reset+clock二物件部分連結3,816／3,936 bytes，4 defined exports、21 relocations及8個明確未定義 layout symbols。缺少者就是尚待完成的連結契約，沒有dummy main/vector／預設地址補洞。這些都是ET_REL。

[啟動與連結契約](native-target-status.md)、[暫存器修正](register-handoff.md)、[執行計畫](PLAN.md)、[R30來源基線](source-baseline.json)。原始指令由獨立 fresh r2／canonical／BIN核對，證據在independent-startup；新native物件另外交由獨立審查。從未執行或模擬原BIN、連網、操作BLE／CAN／UART／Flash或硬體；排除13E6A本體與13EFC/13F00秘密常數。
