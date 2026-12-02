# 目前已重建功能：第十九輪

核對日期：2026-10-18。程式目錄：`C:\Users\locky\Documents\projects\re-tsl9`。

**目前交付是可在電腦編譯／測試的 C11／C++17 離線行為模型，尚非可燒錄韌體，也沒有任何功能經實體車輛驗證。**「已建模」表示指定程式範圍及其外部合約已重建，不能直接視為整項產品功能完成。

## 已有程式的範圍

| 功能 | 已重建內容 | 尚缺／限制 | 程式證據 |
| --- | --- | --- | --- |
| 藍牙韌體更新流程（OTA） | BOOT／Runtime 的握手、更新狀態、分頁資料處理、讀回比對、重試、metadata及完成後的重啟／跳轉請求 | 以本機資料與provider驗證，沒有實際BLE更新或刷寫；不是完整晶片啟動鏈 | [model.c](experiments/tsl9-contract-model/src/model.c)、[tsl9_contract.h](experiments/tsl9-contract-model/src/tsl9_contract.h) |
| BLE／UART通訊解析 | 封包邊界、長度、checksum、逾時重置、保留buffer與session；BOOT UART更新流程 | 不是實際無線／串列埠驅動；Runtime不能直接套用BOOT UART流程 | [model.c](experiments/tsl9-contract-model/src/model.c)、[boot_ram.c](experiments/tsl9-contract-model/src/boot_ram.c) |
| App命令與狀態回報 | 28種一般BLE命令的入口／gate／分派；A0、B0、D0、D1、D2選定報告本體、欄位打包與回覆 | 部分命令只呼叫尚未移植的helper；有入口不等於該功能完成 | [general_ble.c](experiments/tsl9-contract-model/src/general_ble.c)、[general_deep.c](experiments/tsl9-contract-model/src/general_deep.c)、[general_reports.c](experiments/tsl9-contract-model/src/general_reports.c) |
| 車門相關邏輯（部分） | 請求狀態、部分速度gate、長按／延遲的底層計時邏輯、24種門控制frame欄位處理 | 尚未完成所有按鍵／App入口到車門動作的整條鏈；沒有門馬達或開關成功證據 | [feature.c](experiments/tsl9-contract-model/src/feature.c)、[feature.h](experiments/tsl9-contract-model/src/feature.h) |
| 霧燈相關邏輯（部分） | 指定持續／閃爍狀態、one-shot優先順序、callback重新排程／取消、CAN欄位改寫 | 非完整車燈功能；部分setter回饋／通知及外部依賴未閉合 | [feature.c](experiments/tsl9-contract-model/src/feature.c) |
| 檔位請求相關邏輯（部分） | 指定請求狀態、0x229／0x678 frame改寫、counter、checksum、次數預算及部分gate | 不是完整換檔功能，沒有實際檔位變化或車端ACK驗證 | [feature.c](experiments/tsl9-contract-model/src/feature.c) |
| CAN接收／快取／選定observer | queue、debug、19個cache索引；332／3B3／679處理，以及3E9的checksum／counter清零／排程前綴 | Mode1共57個selector leaf：13個移植至既定primitive邊界、5個只有前綴、39個只有選擇器。多數已移植leaf是快取處理，不能算成13項車輛功能 | [can_receive.c](experiments/tsl9-contract-model/src/can_receive.c)、[round19-summary.json](evidence/round19-summary.json) |
| SPI／內建CAN傳送路徑（選定範圍） | 指定route、queue、filter清理、SPI／MMIO欄位與控制流 | 缺少必要硬體provider時停止；不能宣稱實體已發送或收到ACK | [spi_can.c](experiments/tsl9-contract-model/src/spi_can.c) |
| Flash操作邏輯 | 選定BOOT／Runtime頁寫入wrapper與解鎖、erase、program、busy／lock、CSR順序 | 硬體I/O仍是合約／provider；未實際寫Flash，未證明掉電或持久性行為 | [flash_page.c](experiments/tsl9-contract-model/src/flash_page.c) |
| 共用RAM、排程與部分回呼 | 共用SRAM、15槽排程、替換／取消、部分啟動與OTA回呼；候選ROM的配置／訊息／計時器及部分kernel行為 | 候選ROM不等於實體resident ROM；未移植callback仍停止，完整任務系統尚未完成 | [ram_bridge.c](experiments/tsl9-contract-model/src/ram_bridge.c)、[feature.c](experiments/tsl9-contract-model/src/feature.c)、[rom_candidate.c](experiments/tsl9-contract-model/src/rom_candidate.c)、[rom_kernel.c](experiments/tsl9-contract-model/src/rom_kernel.c) |

## 仍不能算已完成的功能

- **免打擾：** 目前只有相關A1入口，會呼叫 `17048(bool,1)`；核心17048及其後續控制未接入重建模型。見 [general_ble.c第506行](experiments/tsl9-contract-model/src/general_ble.c:506) 與 [ram_bridge.c的外部helper邊界](experiments/tsl9-contract-model/src/ram_bridge.c:437)。
- **完整AP輔助／自動恢復、所有BB按鍵動作及其他車身功能：** 部分已有靜態分析或零散底層邏輯，尚不能當作整項功能可用；須逐項確認入口、核心、CAN輸出及依賴。
- **完整3E9處理：** checksum通過後的AD16／FA58，以及1063C排程callback尚未閉合。
- **完整可燒錄韌體與硬體適配：** rootloader、所有ROM／外設、實際MCU／BOM／PCB仍有缺口。

## 驗證到哪一層

第十九輪收據記錄在此目錄執行30次新host程式：每種語言14個parent／integration suite、108組12,476項檢查；另有CAN接收unit各25組2,674項，均0失敗。獨立reviewer各8組2,512項通過。這些數字不是原始BIN覆蓋率，也不是原韌體或硬體測試。

本次功能盤點重新核對交付manifest的109個檔案雜湊通過；沒有重新執行整套行為測試，也沒有修改模型程式。證據：[verification-local.json](verification-local.json)、[來源清單](evidence/source-identities.json)、[第十九輪範圍](evidence/round19-summary.json)。

全程維持離線，不呼叫第三方API、不執行或模擬原始BIN、不連接BLE／CAN硬體、不刷寫。
