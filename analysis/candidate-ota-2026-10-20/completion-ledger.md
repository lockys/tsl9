# 完整目標稽核：候選 OTA 資料鏈之後

目標：以 C/C++ 重建 TSL9 必要功能與原機執行層，最終產出可由原藍牙 OTA 寫入原硬體的 BIN；逐項證明原硬體、啟動／ROM／記憶體／中斷與更新相容性，未通過前不得宣稱可燒錄。

| 要求 | 本輪可定位證據 | 判定與缺口 |
|---|---|---|
| 真實 C／C++ 編譯／連結來源產物 | 候選 manifest 雙路 producer／audit；本輪 transport audit 再核對 hash 與實際 BIN | 已有條件候選。98 來源守衛／路徑、既有 core 重用、353B carrier 本輪編譯；含內嵌組語，不是完整高層語意恢復 |
| RV32 final ELF／固定布局／無 UND | 候選獨立 artifact review；ET_EXEC entry8000、692 Flash sections、RAM NOBITS | 靜態數值配置已證；兩個 ABS 外部地址只是假設，不能代替 provider |
| 原硬體 MCU／PCB／晶振 | 既有 public-hardware 報告僅支持 CH32V208／D8W 候選 | 未完成，需本顆晶片與板號標示，未把原始 UID 當作型號證據 |
| 啟動／ROM／ROOT 相容性 | 原 reset 指令與 final bytes 一致、ROM tail40000；舊 strict2UND 保留 | ROM 內容／ABI、ROOT、低 RAM 初始化未證；不能由 byte identity 推定實機開機 |
| 記憶體／stack／IRQ／clock | 原 initializer1A7E0、RAM20004000..2000C950、SP20010000 與 CSR 數值 | 原指令數值已保留；實體範圍、所有權、ROM callback／中斷流程及晶振未證 |
| lookup 資料完整性 | 新候選仍只含來源8000..1AC00 | 19D10 raw-U8 全域仍缺272B；沒有以補零、FF或其他型號補齊 |
| 與既有官方下載頁面的資料相容 | `transport-audit-final.json` 全75頁、四份原回覆、CheckCode、完整transport逐byte核對 | 已證固定留存來源資料鏈；加總不是數位簽章或最新版本證明 |
| 原 APK W framing／分片格式 | `audit_transport.py` + `apk-review` 對照原tx() | 已證資料計算與來源公式；沒有真實 negotiated MTU／GATT 綁定／通知證據 |
| BOOT接收模式／數值寫入範圍 | `receiver-review` 原指令／保存模型：BOOT page0..95，候選0..74 | 數值契約相符；需要完整裝置上下文及正確模式，Flash helper成功／持久寫入未證 |
| 完整原 App 更新路徑 | `apk-review`；保存回覆缺PageSize，guard局部語意已釐清 | 僅靜態條件；未執行原App，未觀察整體頁面ACK、E、驗證或重連 |
| 原機 OTA 寫入／斷電恢復／重啟後必要功能 | 本輪沒有該層證據 | 未完成；不能以本機 frame／模型／校驗成功代替原機證據 |

上一個目標回合分類為 **progress**：實際新增雙語候選 BIN、ELF、map 與獨立核對。本輪也新增具體證據，將該產物接到保存的下載頁面與接收端模式／範圍，並釐清 `PageSize` 的局部條件。這不是完整目標完成；仍需硬體或對應來源改變才能證明剩餘必要條件。持續保持目標 active，不把候選交付縮作完整成功。

本輪僅新增離線分析檔；沒有改候選 BIN、舊核心、封存、安全規範或第三方服務狀態。無 BLE／CAN／UART／Flash 操作，無 API 或網路傳輸。
