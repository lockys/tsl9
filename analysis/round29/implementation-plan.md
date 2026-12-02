# R29 BLE生命週期與回呼綁定

目標仍是原硬體可接受的OTA BIN，沒有將portable callback合約或ET_REL當作原機完成。

- [x] R28唯讀稽核與153檔精確staging；前輪是progress。
- [x] 獨立核對19A78已讀12 bytes、8A3C／8778、85C0／13C22及初始化註冊鏈。
- [x] 編譯stub RED，移植完整state／parameter callback、advertise byte helper及auth registration helper。
- [x] 新C binder接RTB及lifecycle；ROM420改用實際C函式指標／context descriptor交給typed provider，禁止將原表VA當新函式位址。此portable介面不宣稱ROM ABI相容。
- [x] C/C++、RV32部分連結與獨立反例；核對實際function-pointer relocations及生命週期。
- [ ] 備份後交付re-tsl9，目的目錄實測、來源／產物／封存稽核。

只讀原BIN、不執行／模擬、不網路／硬體／刷寫。ROM prototype、完整table extent、精確MCU／PCB／startup／IRQ／linker／OTA仍待證據。8E82完整init及GATT table19A94有獨立未閉合義務，不能以角色表或三個task註冊片段代稱完整startup。

此為交付前封存快照；最後複製及目的目錄實測以verification-local.json與analysis/round29-delivery.json實際收據為準。
