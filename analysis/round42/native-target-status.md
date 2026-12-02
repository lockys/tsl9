# R42 原機／可燒錄條件

目標是可用原藍牙 OTA 燒入原硬體的 C／C++ BIN。目前交付達到十三物件 ET_REL 靜態重建，**沒有可燒錄 BIN**。135 個實體函式、原向量與 byte equality 不能證明可開機、可更新或完整功能。

| 必要條件 | 已確認 | 尚缺 |
| --- | --- | --- |
| 原硬體與版本 | server V4.1.00 Runtime／BOOT 固定 hash；使用者先前畫面為 V4.1.60 | 實際 MCU／PCB／外設、原機 V4.1.60 dump、版本差異 |
| 啟動／向量 | 原 gp/sp、data/BSS operand、82-word vector、62 refs 與原生完整 IRQ 本體 | 實體 IRQ/ROM ABI、CSR、stack bounds、真正 vector placement |
| RF 原生鏈 | 六本體 632B／213 指令；173BC 接到既有 8E82；兩 private callbacks address 正確 | 17496 上游、callback ABI/lifetime、ROM/table binding、liveness 與 RF 實際收發 |
| ROM 與 SDK | 留存官方 SDK descriptor／slot 宣告可條件性說明 caller bytes | 未綁定原板 ROM/version；不將 SDK 宣告或 fresh pointer load 視為實機效果 |
| 配置與連結 | 37 UND 已分類：16 data/layout、16 directcallee、5 callback refs | 原 RAM alias／生命週期、完整依賴、最終 linker map、短跳距離與 init |
| 建置與產物 | C11／C++17 unit 4336B；十三物件 40108／40228B，26public＋2hidden／309reloc | ELF 為 ET_REL、entry=0；無 ET_EXEC／可啟動 image／bin |
| 更新相容性 | 歷史 OTA 流程及離線模型仍保留；本輪沒有改更新協定 | 完整映像大小／layout、checksum／metadata、BOOT 相容性及原機藍牙 OTA |
| 功能證據 | Host 模型與靜態 native 核對有收據 | 無原硬體、實體車輛、無線或 Flash 執行證據 |

原 RF state 2000C79C 只引用為 UND；沒有填 dummy、假配置或 payload clamp 來促成連結。R23 的完整替代／保留原下層混合方式尚未選定；不擅自決定。後續可在同一離線範圍繼續具名 dependency 與啟動契約；若要改變原機／網路操作範圍，需有明確目標與授權。不可用本輪成果直接刷機。
