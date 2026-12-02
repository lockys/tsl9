# 原機啟動與最終映像仍缺的條件

本輪實作的是可供未來完整／混合設計共用的 native components，沒有自行選定最終策略、MCU宏、pinmap或實體ROM版本。物件中的指標轉換僅在RV32-only private volatile MMIO後端；host測試不會執行這條路徑。

Reset第一個指令設gp20004000，第二個設sp20010000，之後才操作記憶體或呼叫C。data word copy及bss zero按unsigned界線前進；最終linker必須保證4B對齊、順序及容量，不能對未對齊布局宣稱安全。BC0=31、804=3、mstatus1888、mtvec OR3及ROM handoff保留固定target操作；未賦予未證實的核心CSR語意。

| 未解析symbol | 最終所需證據 |
| --- | --- |
| __tsl9_data_load | 新編譯映像實際.data的flash LMA與初始化bytes；範圍在核准Runtime區 |
| __tsl9_data_start | 必須符合原共享gp契約20004000及新.data配置 |
| __tsl9_data_end | 新.data真實末端、4B對齊及RAM使用 |
| __tsl9_bss_start / __tsl9_bss_end | 新.bss真實範圍，不覆蓋ROM低16KB／heap／stack／保留區 |
| __tsl9_vector_table | 真正中斷表、對齊、原核心mode3／各IRQ實作與ROM合作證據 |
| __tsl9_runtime_entry | 新main／排程／必要初始化及應用功能閉合，不能用空函式取代 |
| __tsl9_rom_entry | 實際resident ROM身份與入口ABI，最終絕對值須為已觀察40000 |

8個未定義symbol是明確剩餘工作。reset+clock ET_REL不等於linked image，不能直接objcopy後稱為可燒錄BIN。之後仍須檢查sections、LMA/VMA、保留區、所有ROM與callback prototype、IRQ／stack worst-case、原板身份與完整ROM對應、OTA boot／metadata／校驗／回復路徑。原機V4.1.60尚未dump；serverV4.1.00不是其替代證據。

本輪SC原生IO確有volatile32-bit read/write，但未實際存取硬體。host bounded providers在PLL或switch永不ready時主動HALT；原C流程保留無timeout等待，不能把host中止當成原機自動恢復。原reset中的中斷啟用時序與新增C堆疊的相容性尚未通過。

九個既有freestanding模組的RV32小型state／backend／借用buffer sizeof另有獨立編譯證據，不再把131KB舊tf_model當作原生記憶體配置；這仍不證明整個應用、ROM heap及IRQ stack可容納。
