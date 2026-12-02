# 下一步與未閉合條件

1. 依actual整合ELF的145個真UND及其source-PC ledger，先追新direct controls的必要body；以CFG而非連續span決定捕獲範圍，保留共享storage、NOTYPE原身份及已知fallthrough配置契約。不要以UND數量判斷完成率。
2. 對仍只有materialization的地址追caller／consumer資料流；D7A4等passed-to-9124地址不能因間距猜12B物件。1AAE8的首次索引生命週期、ROM／alias writers及缺744B保持未知；253項1A6F4表不解除這項缺口。
3. 追9506等callback來源與resident ROM40048／4004C／40050的真實契約。未捕獲ROM不可用stub、RET、猜prototype或數值ABS供應。原IRQ ABI與runtime pointers仍須各自證據。
4. 檢查現有BOOT／多版本檔案對image layout與OTA封裝的可證資訊，逐項對照實體MCU、記憶體、stack、IRQ、ROM及更新接受條件。使用者目前無法讀晶片印字，不重複要求；靜態候選不能當硬體定案。
5. 在全部必要provider／資料與原機契約閉合前，保持strict link fatal，`target_ready=false`、`native_bin=false`、`ota_verified=false`。本輪不刷寫、不連硬體、不執行或模擬RV32，不以其他版本補缺失內容。

完成本輪獨立審查、來源封存與fresh D編譯後，再繼續上述追查。最終目標仍是能由原藍牙OTA寫入原硬體的BIN，尚未達成。
