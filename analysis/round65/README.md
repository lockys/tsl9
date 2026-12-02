# R65：C/C++ 原始啟動指令相容性

交付後已從目的目錄實際通過完整性、reset unit C/C++、平台 C/C++ 與主機模型 C/C++ 共七項工作；[讀回稽核](destination-readback-audit.json) 再確認 367 個產品檔案、249 個模型輸入及舊封印。產品 manifest SHA-256 為 `5de9d7a75fd8d18293eaff79809d02842aa0cf3a669ba507a48a2937abc7bdba`，實際驗證紀錄為 `9dd6faf479d3182a7556d6f70fdf980425bd3856991ae6cc3c9f6dcb901ec72b`。

已將重建程式更新至 `C:\Users\locky\Documents\projects\re-tsl9` 的交付目標；本文件封存時的實際目錄測試見 [destination-verification.json](destination-verification.json)。目標仍為原硬體的藍牙 OTA BIN，目前只有可重定位 RV32 物件，沒有完整可啟動或可燒錄 BIN。

本輪只新增讀取固定伺服器 V4.1.00 Runtime 的 `0x183FE..0x18492`，共 148 bytes／40 指令；不代表截圖的實機 V4.1.60。四個不重疊區段為 reset 主體 138B、內部 MRET 4B、既有預設 MRET 4B、既有自迴圈 2B。這是重建的原生區段劃分，不能當成原廠符號或函式邊界的恢復。未讀取後續 12B 空隙、初始化資料、ROM 或其他新 callee 內容。

`target_reset_fidelity.c/.h` 以 C11／C++17 編譯，使用明確 RV32 inline assembly 保留 CSR、GP/SP、copy/clear 迴圈及原始指令。六組真實 AUIPC/ADDI relocation 分別指向 data start、stack top、data load、BSS end、vector、runtime。data end／BSS start 原本由 GP+136 計算，移除兩個多餘的未解原生符號，新增真實 stack top 義務；主機記憶體模型仍保留完整數值與邊界限制。

原位址 `0x18474` 保留 4B JAL 到 clock（原 RA=`0x18478`），不再使用 8B CALL_PLT；`0x18484` 的 ROM tail JAL 保留 t0／ra。ROM `0x40000` 的內容與呼叫契約仍未知。舊 `target_reset.c/.h` 原樣保留為歷史來源，平台改編譯 fidelity unit。Runtime 的 GP+136 不可套用到 BOOT 的 GP+104。

C/C++ unit 皆為 1996B、SHA-256 `3c476ab391666acae66435ec186718677f348edf4006dcb39d62fccdb1df708c`；平台皆為 138924B、SHA-256 `b5ab804efb533b697e884eb9cc121c2bb42a093f96e8997bd6b073c18cdf1a6d`。平台仍有 221 個未解依賴、1818 relocations，沒有最終連結或原位址配置證明。

[唯讀原生稽核](native-readonly-audit.json) 驗證兩種語言合計 560 項編入 body 檢查；[位址對照](original-code-atlas.json) 覆蓋目前編入的 278 個實體函式，原範圍無重疊。此數字只表示目前編入程式的可追溯性，不是整份韌體的完成比例。31 個其他 component、276 個非 reset 實體函式／319 個符號名、67 個公開匯出、43 個 hidden alias、1441B readonly 與 82 個 vector record 均保留。四個 reset 區段目前分屬 ET_REL section，尚未證明連結後連續 148B。

主機模型 C/C++ 各 2540 checks／0 failures；fixture 與 R64 相同，本輪沒有增加硬體或 reset 動態執行覆蓋。來源守衛為 72 個原生來源／81 個總輸入，包含保留的 clock/reset 舊來源及兩個 unit verifier；53 個 frozen C/H 仍為 47 全檔不變＋6 exact prefix。

RED 的兩個 RET 假實作先被同一 verifier 拒絕，GREEN 再通過。整合時 PowerShell typed scalar 與既有 hashtable 同名，已只改該 proof 的區域變數名稱；[修正紀錄](platform-proof-scope-correction.json) 保存失敗物件與前像，證明其物件 SHA 與最終平台一致，unit oracle 未改。

兩份獨立研究均保留原封印：[reset contract](independent-reset-contract/README.md)、[linkage](independent-reset-linkage/README.md)。linkage 封印內的 parent-supplied navigation digest 少了第一個 `e`，且其明確標示未自行重算；本輪父稽核使用實際 R64 sidecar 的完整 `e52fd2788f9d65c59a2f4cf60a046598efe050365d2fc0642428a90d6abb1977`，不修改獨立封印。42 份舊分析包、4727 個舊成員與 R64 三個導航檔均另外雜湊保留。

MCU 完整型號、PCB、實體 ROM、Flash/RAM 配置、初始化資料來源、低位址 provider、IRQ／特權 ABI、最終 linker 配置與 OTA 驗收均未確認。沒有網路、原機／BLE／CAN／UART／SPI／Flash 操作，沒有執行或模擬原韌體。下一步應釐清可驗證的記憶體配置與未解依賴，不能用 stub、原始 blob 或假資料補成可燒錄映像。

