# 第三十輪：GATT 接收流程 C/C++ 重建

本輪已實作 [gatt_parser.c](../../experiments/tsl9-contract-model/src/gatt_parser.c) 與 [gatt_runtime.c](../../experiments/tsl9-contract-model/src/gatt_runtime.c)。兩者接到既有 DA／RP／BT／BL／BR C 執行鏈，沒有執行原 BIN 或接觸硬體。尚無可藍牙燒錄的 BIN；固定 Runtime 為 server V4.1.00，非原機 V4.1.60 dump。

| 原程式證據 | 本輪實作 | 界線 |
| --- | --- | --- |
| 0x8B2E..0x8CF8，153 instructions | 接收入口、CCCD 尾呼叫、逾時、7 個 parser 狀態、checksum、1040-byte RX buffer | 僅指定回呼；原生 ABI 未證實 |
| 0x81B0..0x81CA，11 instructions | 直接呼叫既有 DA C 時鐘本體；共用 ROM124 provider | provider 仍須實作真實時鐘 |
| 0x19A94..0x19A9C words 0／8B2E／0 | readonly portable C table {NULL,write,NULL} 與 caller machine context | 非原 ROM 可直接消費的表 |
| 0x8F90..0x8FA4，ROM304 | GP／4／16／typed binding 註冊元件 | 數值意義、屬性表 extent、完整 8E82 初始化尚未重建 |
| 0x8CEC → 0x13E6A | 明確 native dispatch provider，保留返回／HALT／TRANSFER | 未解碼此分派本體，未略過授權驗證 |

接收時先讀 mode 再讀 payload，保留 alias；state4 以 OR 合併長度，超長歸零後仍累加 checksum；state5 先寫 cursor 再寫 RX；checksum 正確時才讀新 length／command，dispatch 返回後才清 state。下游 HALT／TRANSFER 保留實際前綴。raw32 length 與 low16 loop guard 分開保留；>65535 不會正常結束，合成測試以有限 view／provider 中止，沒有虛構原生拒絕。

先以 stub 驗證 [RED 基線](tdd-red/README.md)，再完成主實作與獨立 fixture。主 staging 的 7 suites 在 C／C++ 各 32 組、2,031 checks、0 失敗，詳見 [收據](verification-staging.json)。獨立 [parser 契約](independent-gatt/contract.md) 與 [binding 稽核](independent-gatt-binding/README.md) 另有完整 fresh decode、合成測試、來源及產物 hash；各自測試數字不等於原 BIN 覆蓋率。

DA+GP 的 RV32 C／C++ ET_REL 為 14,380／15,476 bytes、6 exports、5 defined relocations。九物件 bundle 為 34,000／36,856 bytes、38 exports、102 defined relocations，均 0 undefined／writable allocated sections。三個 R_RISCV_32 分別指向重建 C 的 BR state／parameter、GR write 函式。function-pointer providers 仍未閉合，不代表原 ROM ABI 或最終映像通過。

[回呼／生命週期界線](callback-binding.md)、[原機需求](native-target-status.md)、[執行範圍](PLAN.md)、[上一輪來源基線](source-baseline.json)。每項重要結論均限於指定靜態證據與自製程式測試；無網路、原程式執行／模擬、BLE／CAN／Flash、實機或 OTA 驗證。0x13EFC／0x13F00 指令常數排除於分析與輸出。
