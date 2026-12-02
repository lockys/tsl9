# 原硬體 OTA BIN 完成條件：R82

**整體尚未完成。** 此表將原目標拆成必要證據；沒有把 C/C++ 編譯、預期的嚴格連結失敗、host／重播結果或新報告數量當成可燒錄證明。C/C++ 來源包含具原指令證據的 RV32 inline assembly 與高層模型，不宣稱已完整恢復原作者高層原始碼。

| 原目標必要項目 | 本機證據能支持的結論 | 判定與尚缺條件 |
|---|---|---|
| C/C++ 必要功能及原機執行層 | 指定目錄 R81 有 480 個受 manifest 保護的產品檔、292 個 model inputs；兩語 memory object SHA 相同。771 個 FUNC 包含共體／entry views，不能當 771 個獨立完整功能。 | 部分完成；尚未有 final executable，實機必要功能與整體時序未驗。 |
| 嚴格最終連結 | 實際 C／C++ producer 的 strict_exit 均為 1；原 log 恰有 `__tsl9_opaque_address_19d10`、`__tsl9_rom_entry` 兩個 undefined errors。 | 未完成；不得忽略 UND、以 numeric ROM PC 當 executable provider，或建立假資料／shim。 |
| 原硬體與版本身分 | 既有分析映像關聯版本為 V4.1.00，使用者截圖是 V4.1.60。CH32V208/D8W 是既有軟體特徵支持的候選。 | 未完成；缺本顆晶片完整料號、PCB／晶振及 installed BOOT／Runtime 的對照；候選 SDK 不能證明 resident ROM 相同。 |
| 啟動／ROOT／BOOT | R81 reset 證據記錄 BOOT 載體只對應模型 `[0x1000,0x4000)`；Runtime 為 `[0x8000,0x1AC00)`。 | 部分完成；未提供 ROOT `[0,0x1000)` 或 installed BOOT 的完整接受／驗證／fallback 契約，不能把保留 slot 當已有 bytes。 |
| resident ROM 與 RAM0/4/8 providers | 原 reset 的 0x18484 是 JAL x0→0x40000；numeric 目標已知，不建立 ra link。舊公開 ROM 片段不足以提供實體版本與下游實作。 | 未完成；需確切 code provider、RAM jump-table 初始化者與 ABI／memory effects；此項也影響資料表 ownership／值域。 |
| 資料完整性與 0x19D10 | 原 raw U8 read 域為4096B；目前來源只供3824B，模型 `[0x1AC00,0x1AD10)` 缺272B。R79只支持帶前提的 row0..5，不是 closed-world 證明。 | 未完成；需同映像原始缺失內容，或獨立閉合入口／ROM／alias effects；不能補零、借其他型號或移動 mask。R82另查 APK／更新器 body。 |
| 實體記憶體與 final VMA/LMA | 本輪 parent 直接解析兩份 memory ELF：RISC-V ELF32、ET_REL、0 program headers、668 個非空 allocated sections、所有 section VMA 為0。SP=0x20010000 是 zero-size ABS/NOTYPE；未配置 stack。 | 未完成；可重定位物件不是 executable／flash image；實體 RAM、copy source、stack／heap／reserved 範圍與 ROM 保留區未證。 |
| IRQ／clock／callback | 既有 source/report 包含 IRQ、CSR、MMIO、poll、callback 等局部契約。 | 部分完成；本顆核心／PFIC／vendor CSR、callback ABI、巢狀中斷、stack 與晶振時序仍缺實體證據。 |
| 原藍牙 OTA、持久寫入及重新啟動 | 先前局部分析包含 page1024、4×256 programming、readback／ACK；本輪沒有執行 updater、原始或重建韌體，沒有硬體操作。 | 未完成；需 Flash／保護／root/BOOT 接受、恢復條件、合法範圍下的實際寫入、掉電持久讀回、reset、BLE恢復與必要功能驗收。 |

本輪新增直接證據：[current-product-evidence.json](current-product-evidence.json) 與 [audit-current.py](audit-current.py) 可唯讀重算實際原目錄檔案／ELF／strict logs。`integrity_passed=true` 僅代表身分與上述未完成狀態吻合，`target_ready=false`／`goal_complete=false`。

原始範圍／限制依據為既有 R81 `independent-reset-address-contract`、R81 `independent-carrier-coverage`、R79 `independent-d10-invariant-contract`；實體條件參照 R69 `independent-hardware-gates/README.md`，其中歷史 UND／檔數不當作 current。當前計數只來自指定目錄 R81 manifest、verification 與實際 ELF。

取得硬體證據的 R69 使用者問題仍待回覆。若離線現有載體沒有提供缺少的同版內容，下一步必須依賴新的合法本機來源或實體資訊；不能靠再次產生相同 manifest、更多 mock 測試或放寬契約使目標成立。
