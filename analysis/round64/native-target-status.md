# 原機與可燒錄BIN條件：R64

原SystemInit已從額外C模型／橋接改成完整234B原指令入口，保留16B frame與fresh MMIO，不再加入48B shim及C helper call chain。這縮小啟動行為差異，仍是ET_REL靜態證據。Reset元件本身未列入當前逐body原碼相同比對集合；其啟動保真仍須另外證明。

| 必要條件 | 目前證據 | 待完成 |
|---|---|---|
| 原機身分 | 先前CH32V208軟體線索；V4.1.00輸入固定 | MCU完整印字／PCB板號、V4.1.60原機映像仍無 |
| Reset/clock | 原clock234B／93ops逐byte相同，reset CALL_PLT已綁真入口 | 時鐘frequency、boot success、physical stack/IRQ timing未知 |
| ROM/ABI | reset數值handoff40000，保留公開ROM局部線索 | 實機ROM身分與後續未保存路徑、RAM0/4/8 population/callability未知 |
| 初始化 | runtime copy136B/BSS35016B；BOOT copy104B/BSS22840B | copy payload／GP84/88/92 pointers及外部provider未證；zero不等於ready |
| 全依賴 | 222真UND，495metadata relocsites皆已分類 | 不以stub或allocation猜測湊連結，不能稱full call graph |
| 最終映像 | C/C++ platform SHA相同，276非clock本體保存 | linker placement、flash/RAM容量、完整中斷/stack budget、BOOT/OTA完整相容性仍未證 |

下一步優先處理source-backed初始化來源與provider義務、真正啟動相依，避免任意追逐command-only函式。全部維持離線；沒有firmware執行／模擬、硬體連線或燒錄。[本輪完整證據](README.md)。
