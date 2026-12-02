# R40 原機與 OTA 條件

| 條件 | 已有證據 | 尚缺 |
| --- | --- | --- |
| BLE入口 | 8E82完整本體與既有call綁定，9058／8FF8／85C0依賴已defined | 4directcallee、2候選callback位址維持opaque |
| 排程執行 | runner/init與既有register共用真symbol／原2000BE08，clear-before-call／mask／store次序相同 | ROM event ABI、task id來源、callback存續／重入、完整資料配置 |
| BLE資料 | 真13B const readonly＋無data relocation；19A94表不複製 | 實際廣播／ROM讀取契約、service表範圍與pointer relocation |
| RAM | 原BLEstate pointer2000B18C／length operand2124，shared slots有原BSS coverage | 參數單位、實際覆蓋、alias／lifetime／初始化 |
| 原生連結 | 33UND=12layout/data＋19directcallee＋2候選callbackrefs；舊110函式／vector保留 | 其餘功能、final link／shortjump range／initialized data |
| 原機／OTA | 未完成 | 實體MCU／ROM／IRQ／stack、V4.1.60差異、封裝及原機更新驗證 |

19736/身分資料、935C下游、保護dispatch不展開。全程offline只編譯／ELF核對，不執行模擬target、網路、BLE／CAN／UART／Flash／硬體。沒有可安全燒錄BIN，goal active。
