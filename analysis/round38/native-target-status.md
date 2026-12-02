# R38 原機與 OTA 條件

| 條件 | 已有證據 | 尚缺 |
| --- | --- | --- |
| GPIO與排程相依鏈 | 2實際caller＋5依賴，共7完整本體；2B call/tail與callback-address pair分別驗證 | 實體腳位、狀態意義、ROM／callback execution ABI |
| 排程資料 | 原2000BE08..2000BEBC，15×12=180B；原BSS可涵蓋，與Timer state相鄰 | 新配置、alias、lifetime、task id／callback producer、完整初始化 |
| GPIO MMIO | fresh讀序、set/reset／config寬度與順序、完整RET後tails | PCB接線、極性、MCU register身份 |
| 原生連結 | 26UND=9layout/data＋17真實callee；93舊函式與向量保留 | 其餘callee、真正final link、compressed-jump placement/range |
| 原機／OTA | 未完成 | MCU／ROM／IRQ frame／stack、完整功能、V4.1.60差異、更新封裝與原機驗證 |

穩定歷史caller符號雖含unported，本輪9B14／9B2C已有真正本體；未以空函式、原碼跳轉或猜測配置解決缺口。固定server V4.1.00不等使用者原機dump，沒有可安全刷寫BIN；goal active。全程離線，沒有原碼執行／模擬／BLE／CAN／UART／Flash。
