# R37 原機與 OTA 條件

| 條件 | 已有證據 | 尚缺 |
| --- | --- | --- |
| 三個初始化 callee | 9A20／19490／9E66 與四 helper 共7完整原生函式，6符號 JAL 實際連入 | 11個其他初始化／tail callee＋8個功能callee |
| IRQ／clock | 原 CSR clear/set、fresh MMIO、byte/word寬度與寫入次序逐指令保存 | 原 MCU／clock tree／PFIC 設定的實體相容性 |
| 延遲／watchdog | 原 DIVU/mask/MUL／SB/SH 與五筆 W32 寫入相同 | 當時 GP+112實值、oscillator、timeout、reset與硬體量測 |
| 新映像配置 | ET_REL 27 UND=8 layout/data＋19真實callee，無猜測 writable section | 最終 linker配置、initialized data、pointer relocation、alias與初始化 |
| 原機／ROM／OTA | 未完成 | PCB/MCU、ROM ABI、IRQ frame、完整功能、V4.1.60差異、更新封裝與實際原機驗證 |

所有位址及 bytes 證據來自固定 server V4.1.00；不等於已讀取使用者原機 V4.1.60。未執行／模擬 firmware，沒有 BLE／CAN／UART／Flash 或網路活動。仍非可燒錄 BIN，goal active。
