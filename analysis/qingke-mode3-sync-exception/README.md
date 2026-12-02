# QingKe V4 mode 3 同步例外：來源與未解歧義

## 固定來源

* WCH《QingKeV4 微处理器手册》V1.00，[官方 PDF](https://www.wch.cn/uploads/file/20220411/1649641123177990.pdf)，本目錄 `qingke-v4-V1.00.pdf`，SHA-256 `5828bfdb58b608d5a31c94e53b95d8a6a27eda5a23d7ce299cbaecfca57a44e6`。頁碼為 PDF 印刷頁碼。
* WCH CH32V208 SDK startup V1.0.2（2025-10-21），[固定 commit 原始檔](https://raw.githubusercontent.com/openwch/ch32v20x/baef0054588f4826548429ff4e7a9257d752ef2f/EVT/EXAM/SRC/Startup/startup_ch32v20x_D8W.S)，本目錄 `wch-startup-D8W.S`，SHA-256 `99b297528dde15c6e368b6014400d0419ee6d6bfffcfbaa920c0f8037d8ce56b`。SDK 為範例，不是原機映像。

## 手冊精確條文與限制

第 5 頁 §2.1、表 2-1：`mcause[31]=0` 是異常，機器模式環境調用的異常編碼是 **11**，用戶模式環境調用是 **8**，斷點是 **3**；其中同步意指可精確定位至指令。

第 6 頁 §2.2 原文：「当 mtvec[0]=1，异常和中断使用向量表模式，即对每个异常和中断进行编号，根据中断编号*4 进行地址偏移」；同段：「mtvec[1]=1 时，向量表处存放的是异常处理函数的绝对地址。」這明確包含異常，但以「中断编号」描述偏移，**未在該句定義同步異常如何由 mcause 編碼映射到向量編號**。第 6 頁還寫「发生异常时，异常原因寄存器 mcause[31]=0 时，mepc 的值更新为当前异常的指令 PC 值」，並以 ecall/ebreak 加 4、c.ebreak 加 2 為跳過指令的例子；這是手冊的條件式處理建議，不表示任意 handler 必然如此處理。

SDK 第 20–34 行列出表項，機器 ECALL 是第 5 個 word（從 0 起算）、用戶 ECALL 第 8 個、斷點第 9 個；第 265–268 行以 `_vector_base | 3` 寫入 mtvec。特別是機器 ECALL 的表項 5 **不是**手冊 mcause 編碼 11；斷點表項 9 也不是 mcause 編碼 3。因此不能將一般 IRQ 的 `BASE + 4 × IRQ 編號` 直接套為 `BASE + 4 × mcause`，也不能僅憑這份例表證明實際硬體的例外編碼到 slot 映射。手冊 §2.2 文句、表 2-1 與 SDK 之間尚需更明確的官方映射條文或實測來消除歧義；此處不猜測目標地址或宣稱已證明 slot dispatch。SDK 表項本身也不等於原 APP 的表項。

原 APP 的指令靜態構造 `0x803b` 是寫入意圖，而非已讀回 CSR：見 [既有檢查](../../experiments/tsl9-qingke-v4-vectors/README.md)。它不證明寫入被接受、當時 CSR 值、重映射、例外發生、handler 或實機狀態。本研究沒有連接或刷寫硬體。

## SDK handler 追蹤（固定同一 commit）

以下均為 [baef0054588f4826548429ff4e7a9257d752ef2f](https://github.com/openwch/ch32v20x/tree/baef0054588f4826548429ff4e7a9257d752ef2f) 的官方原始碼，另存本目錄，逐檔 SHA-256 由 `trace_sdk.py` 固定：

* [裝置標頭](https://raw.githubusercontent.com/openwch/ch32v20x/baef0054588f4826548429ff4e7a9257d752ef2f/EVT/EXAM/SRC/Peripheral/inc/ch32v20x.h) `wch-ch32v20x.h`：`EXC_IRQn=3`、`Ecall_M_Mode_IRQn=5`，`HardFault_IRQn` 別名為 `EXC_IRQn`。這是向量編號命名，不是 mcause 值。
* startup 第 23–34、98–104、160–164、220–221、265–268 行：slot 3 為 `HardFault_Handler`，slot 5 為 `Ecall_M_Mode_Handler`；兩者 weak，預設標籤連續且落入共同無窮迴圈。強符號可覆寫，因此不能把預設實作當所有 SDK 映像的實作。startup 設定 `_vector_base | 3`。
* [BLE Peripheral 範例](https://raw.githubusercontent.com/openwch/ch32v20x/baef0054588f4826548429ff4e7a9257d752ef2f/EVT/EXAM/BLE/Peripheral/APP/ch32v20x_it.c) `wch-ble-interrupt.c` 第 22–24、38–50 行提供強 `HardFault_Handler`，呼叫 `NVIC_SystemReset()` 然後迴圈；[核心標頭](https://raw.githubusercontent.com/openwch/ch32v20x/baef0054588f4826548429ff4e7a9257d752ef2f/EVT/EXAM/SRC/Core/core_riscv.h) `wch-core_riscv.h` 第 371–380 行將 `NVIC_KEY3 | (1<<7)` 寫入 `NVIC->CFGR`，註解稱 reset request。這是範例的靜態意圖，不是 reset 實際發生的證據。

**同步 load fault 仍未定案**：手冊表 2-1 中 load address misaligned 的 mcause code 為 4、load access fault 為 5；code 5 恰與 SDK slot 5 數字相同，但後者明確命名 machine ECALL。slot 3 的 EXC/HardFault 命名是可能的共同例外入口線索，並非負載錯誤一定路由到該 slot 的證據。所查 startup、標頭及 BLE 範例未展示觸發 load fault 或從 mcause 到 slot 的映射；不能因數字相等選 slot 5，也不能僅憑名稱斷言 slot 3。需要明確的官方映射或獨立實測才能確定；本次沒有模擬或連接硬體。

## 可重現檢查

額外執行 `python analysis/qingke-mode3-sync-exception/trace_sdk.py` 及 `python -m unittest discover -s analysis/qingke-mode3-sync-exception -p test_trace_sdk.py -v`。前者固定五個來源 hash 並檢查向量、弱符號、預設共用迴圈及範例覆寫到 reset request 的文字鏈；後者在記憶體中測試篡改 hash、slot 5、預設 alias 與覆寫內容會被拒絕。測試不覆寫來源、不驗證 PDF 語意、連結器最終產物或 CPU dispatch。

## 原有檢查

在專案根目錄執行 `python analysis/qingke-mode3-sync-exception/check.py`；此程式固定兩個本地來源 SHA-256，解析 SDK 的四個表項及 mode 設定。再以 PDF 檢視器直接核對第 5–6 頁：PDF 的中文使用特殊字型，`pdftotext` 在部分環境會漏字，不能以漏字的自動抽取替代原頁。檢查只驗證來源身份與 SDK 文字配置，不驗證手冊語意、實機 dispatch 或硬體相容性。
