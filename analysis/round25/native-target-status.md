# 原機 BIN 相容性狀態

| 必要項目 | R25目前證據 | 結論 |
| --- | --- | --- |
| 固定來源身份 | V4.1.00 Runtime／BOOT固定hash與靜態startup／ROM handoff | 已知固定檔；非使用者V4.1.60裝置dump |
| 核心與模式的C來源 | 同一模組24入口；獨立module與host橋接測試 | 已原生化功能來源，保留provider |
| RV32編譯 | C／C++ ET_REL；無undefined／writablealloc；1個defined內部relocation | 已驗工具與物件；不是linked firmware |
| 本地必要callee | 9432、13B5C在host有模型 | 目標原生版本與所需依賴待補 |
| ROM／RAM／排程backend | 函式指標介面明示；host／synthetic實作 | 原機綁定未完成 |
| MCU／PCB／resident ROM | 完整型號、版次與ROM身份仍未確認 | 缺必要資料 |
| startup／linker／IRQ／BSP | 原bytes部分證據；無本板target工程 | 未完成 |
| BLE／radio／Flash／CAN／watchdog | 部分host合約與分析 | 完整原生必要鏈未完成 |
| image接受／備份／恢復／OTA | 分頁格式已知；無target linked image或台架結果 | 不宣稱可燒錄 |

先前[原機審查](C:/Users/locky/Documents/projects/re-tsl9/analysis/round23/hardware-build/README.md)的133項是更新前R19來源身份的歷史核對；現行來源使用專案verify-integrity.ps1。原始啟動地址與ROM字串前綴不能證明實體晶片、ROM ABI或更新接受相容。

模組內的原始VA（例如ROM128註冊參數170E2與排程回呼）目前是邏輯身份，不會因編譯成RV32就自動變成新函式指標。目標backend必須映射到實際連結的wrapper，或證明所選策略具有原VA配置；不能直接把數字交給原機ROM當成可呼叫位址。[callback-bindings.json](callback-bindings.json)記錄此必要契約與未驗證的ABI／生命週期條件。

使用者的板身份與完整Runtime／混合映像選擇仍待回覆。沒有因此猜型號、pinmap、Flash空間或metadata尾端；尚未做任何原機刷寫或連線測試。
