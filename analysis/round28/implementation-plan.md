# R28 原生BLE queue與consumer

上一輪已交付141檔與真正DA→RP C鏈，屬progress；本輪仍追求原硬體可接受OTA BIN，不能把部分連結當作完成。

- [x] 讀回R27交付、完整唯讀稽核及141檔精確staging。
- [x] fresh核對8CFA／87C4指令；獨立builder／consumer契約。
- [x] 編譯stub與RED，移植完整8CFA與87C4本體，包含8000／8／1／2／4事件優先及raw32回傳；ROM內部仍明示backend。
- [x] 接DA→RP→queue真正C呼叫鏈，同一RAM/backend；驗證actual buffer、alias、prefix、partial known與HALT／TRANSFER。
- [x] C11／C++17、RV32 freestanding部分連結、獨立反例及必要回歸。
- [ ] 覆寫前備份、更新指定re-tsl9、目的目錄實測及封存稽核。

只讀固定BIN，不執行／emulate原BIN；只執行自製host測試，不網路、不連BLE/CAN/Flash、不刷寫。原機MCU／PCB／ROM／啟動／IRQ／完整或混合策略及OTA接受仍未證明。REA step6要求獨立問題審查；已有兩名獨立worker，不以host舊模型當唯一oracle。

交付前封存快照；最後複製與目的目錄實測以根目錄verification-local.json及analysis/round28-delivery.json的實際收據為準。
