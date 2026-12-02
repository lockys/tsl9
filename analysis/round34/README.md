# R34：C/C++ context／EXTI／RTC 原生入口

本輪將原向量的三種未移植處理器接成真正 RV32 C11／C++17 裸函式，原 RTC 依賴完整閉合。沒有最終 linked image 或可藍牙刷寫 BIN。

## 已確認的原碼與元件

| 原始範圍 | 重建 | 直接證據 |
| --- | --- | --- |
| 8440..848E，35 條／78B | CSR804 OR-set bit5；slot0 MEPC；29 暫存器從 4..116 恢復、SP+128、MRET | 逐 byte 相同；兩個原向量槽共用真實函式 |
| 16D22..16D6E，21 條／76B | pending40010414 bit6／bit7 各 fresh 讀，先 W32 ack 再 GP+360 U8 RMW OR1／OR2 | 逐 byte 相同，沒有合併兩次讀取 |
| 19928..19944，8 條／28B | GP+392 W32=1、EXTI bit17 ack、RTC bit1 clear、bit5 poll、MRET | 3 個符號 JAL ra，其他 byte 相同 |
| 18BDA..18BE4，3 條／10B | 將 a0 W32 寫入40010414，RET | 完整位元組相同 |
| 18FC6..18FD6，5 條／16B | U16 輪詢40002804 bit5，原始無逾時、RET | 完整位元組相同；未執行 |
| 18FD6..18FEA，6 條／20B | U16 讀／清／寫40002804，a0 保留清後值，RET | 完整位元組相同 |
| 18FEA..18FEE，1 條／4B | 真正 JAL x0 tail 到18FD6 | 符號重定位保留 rd 與目標 |

7 個本體共 232B。普通 C ABI 不能替代這些 IRQ／context 的原始暫存器效果，因此以 C/C++ naked 函式中的明確組語保存可觀察契約。3 個 call 與 1 個 tail 的原始 JAL 目標由 raw encoding 解出；對照新 ELF relocation 的 target section/value，僅排除尚未最終連結的 JAL immediate。

C／C++ 事件 ET_REL 各 2,332B，3 公開定義、0 UND、4 內部重定位；向量各10,528B，2 公開定義、8 UND、63 reloc；五物件 platform 為15,340／15,460B，11 公開定義、9 UND、88 reloc，無 writable allocated section。尚有 977C／12A34 真實 IRQ 與 7 個配置依賴，沒有補假處理器閉合。

## 驗證與證據

七個 MRET 反例在兩語言均出現 7 個本體失敗；實作後 6 次 staging 編譯全部通過。向量中的兩個原8440槽指向同一個已定義 context 函式，16D22／19928 指向真實函式，其他53預設處理器及既有函式另行保存核對。

[來源基線](source-baseline.json)、[staging收據](verification-staging.json)、[目的目錄收據](destination-verification.json)、[context／EXTI獨立審查](independent-context/contract.md)、[RTC獨立審查](independent-rtc/README.md)、[原機條件](native-target-status.md)、[C/C++](../../experiments/tsl9-contract-model/src/target_events.c)。

## 推論與未確認

cached SDK 支持 EXTI／RTC 候選命名，不能證明原板 MCU。8440 額外把 slot0 寫入 MEPC；LLE 沒寫該槽，不能混用 frame。原 frame producer、硬體上下文保存、IRQ 優先序／巢狀、gp／原 ROM、完整 stack／功能、最終配置與 OTA 相容性皆未證。固定 server V4.1.00 不等於使用者 V4.1.60。

全程離線、不執行原碼或新 IRQ、不接 BLE／CAN／UART／Flash；原有敏感指令與13E6A分派本體維持排除。

