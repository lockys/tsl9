# 原機可燒錄條件

**沒有可燒錄BIN；目標active。** 目前rv32imac／ilp32是工具配置，不是精確實體MCU證明。

| 層級 | 已有證據 | 未閉合 |
| --- | --- | --- |
| DA／RP／BLE／lifecycle | 七物件同源C/C++、host與ET_REL、真實C callback descriptor | 所有必要事件／原機整體功能 |
| role callback | 19A78已讀12bytes、兩完整callback本體、portable context binding | 原ROM prototype／完整extent、無context target thunk、retention／IRQ |
| 初始化 | 完整8E82靜態研究，3次87C4與GP165/156/160、85E2→GP152 | init本體移植與其native callees、實體ROM configuration |
| GATT | 確認19A94另一表的8B2E義務 | 8B2E native parser／dispatch／實體GATT binding |
| 平台 | 固定BOOT與server Runtime、memory/provider寬度研究 | 精確MCU／PCB／ROM／BOM、GP/data/BSS/stack、startup／linker／IRQ及外設 |
| 更新 | 既有OTA格式及主機模型 | 原機image metadata／完整性／接受／恢復／硬體測試 |

下一個可離線處理範圍是8B2E與GATT table、8E82完整初始化；不能把role table或三次task註冊片段代稱startup。ROM416/428/448、profile native calls等還有外部義務。

沒有使用者V4.1.60裝置dump，完整Runtime或保留原下層的混合策略仍待使用者決定。不猜Flash位置，也不把ET_REL轉raw冒稱可燒。全程不連實體BLE／CAN／Flash、不刷寫。
