# 距離原機可燒錄 BIN 的條件

本輪是可編譯的 C11／C++17 重建實作及 RV32IMAC／ILP32 ET_REL，沒有最終 linked ELF 或 BIN。收據中的 zero undefined 只證明指定九物件的直接符號閉合；function-pointer RAM／ROM／dispatch providers 尚未實作成原機執行層。

| 條件 | 已有證據 | 狀態 |
| --- | --- | --- |
| GATT RX 本體與 portable callback | 8B2E 完整 153 instructions、C/C++ 主測及獨立 fixture | 指定範圍已重建 |
| portable read-only function pointers | BR 兩個與 GR 一個已定義 C callback relocation | 本機／ET_REL 驗證 |
| 原機 MCU／PCB／RAM 與 ROM ABI | 固定 Runtime 的架構、地址與 call-site 證據 | 仍需實際型號、記憶體與 ROM 合約確認 |
| 原機 callback prototype／無 context thunk／IRQ | 原表 carrier 與註冊呼叫 | 未完成 |
| 命令分派 13E6A 與後續必要功能 | 介面及流向 | 仍為 provider，未略過授權 |
| startup／vector／linker layout／ROM 依賴 | 先前輪次的靜態證據 | 尚未整合為可啟動映像 |
| 版本與原機相符 | server V4.1.00 固定樣本 | 原機 V4.1.60 未取得 dump |
| OTA boot／分區／完整性及回復策略 | 既有離線分析 | 未產出可燒錄映像，無實機驗證 |

不可把 ET_REL 直接 objcopy 成 BIN 後稱為可燒錄韌體。後續仍須證明啟動、記憶體、ROM ABI／scheduler／IRQ、原板周邊與更新相容性。本輪無網路、外部 API、原程式執行或模擬、BLE／CAN／UART／Flash／實機操作。
