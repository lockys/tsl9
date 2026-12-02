# R39 原機與 OTA 條件

| 條件 | 已有證據 | 尚缺 |
| --- | --- | --- |
| 設定／記錄初始化 | 9E2C／14A54實際body，8個依賴helper完整；9calls／1PCpair逐筆證 | 935C顯式未知，不展開身分資料鏈 |
| Flash控制 | 原5個poll相位、64word前向操作、CSR／寄存器及MMIO次序 | 實體MCU／Flash映射、busy/error語義、頁面與buffer契約 |
| ROM／stack | ROM4004C a2=8；persist frame272／RA268、load frame32；兩word返回 | copy／fill單位、ROM clobber／stack、256B來源初始化 |
| RAM記錄 | 原2000C790至C79A觀察窗口；原BSS覆蓋，本地writes只offset2..9 | 新配置／型別、alias／lifetime及0/1與ROM初始化 |
| 原生連結 | 26UND=10layout/data＋16directcallee；舊100函式／vector保留 | 其餘callee完整功能、final link／compressed-call range |
| 原機／OTA | 未完成 | V4.1.60差異、MCU／ROM／IRQ／stack、更新封裝與實機相容性 |

所有證據是server V4.1.00靜態資料及自行編譯ELF，不是原機dump或實際擦寫。沒有dummy／跳原碼／猜測資料配置。全程離線，不執行或模擬target，不做Flash／BLE／CAN／UART／網路／硬體操作。沒有可安全燒錄BIN，goal active。
