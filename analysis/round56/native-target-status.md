# R56 原機與可燒錄條件

最終目標：以C/C++重建必要功能及原機執行層，證明原硬體、啟動/ROM/記憶體/中斷與原藍牙OTA相容後產生BIN。目前只有離線26物件ET_REL。

| 要求 | 本輪直接證據 | 未達成條件 |
| --- | --- | --- |
| 新回呼/支援 | 13156/13960/13CAC/13CC8，105指令258B；兩個HI綁定已閉合 | 平台仍118UND，不代表全部功能完成 |
| 已有本體保存 | 舊254實體/280名稱/26alias/441RO；24old component raw SHA一致 | 未證實原機功能行為 |
| 完整連結 | 26component、258實體/285名稱、55public27hidden118UND886reloc | 所有必要callee/data/linker contracts閉合、最終分支範圍、ET_EXEC |
| ROM/入口 | 保留原數值slot及入口呼叫指令 | ROM實際內容/語義/ABI、RAM callback provider與真實初始化 |
| 記憶體 | 原GP/SP與PC-relative引用保持，未猜配置 | initialized payload、最終VMA/LMA/GP/stack/RAM容量與物理RAM證據 |
| 中斷 | 原vector/IRQ/MEPC契約與靜態本體保持 | 實際MCU/IRQ數目/ABI與實機中斷行為 |
| 原硬體/版本 | 固定server V4.1.00 Runtime/BOOT | MCU/PCB/resident ROM與原硬體V4.1.60 dump/相容性 |
| BIN與OTA | 原離線更新通路的歷史證據保留 | BOOT接受layout/metadata/checksum、真正生成BIN、實體BLE寫入與重啟/功能驗證 |

現有資料不足以決定完整替代或混合下層方案；不自行以原位址綁定/dummy/provider假設取代證明。配置/複製/釋放標籤只是依使用推論，ROM語義未證。靜態比對、host metadata反例和ET_REL都不是實機啟動或OTA成功證據。未執行target/模擬/網路/硬體。
