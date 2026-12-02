# V4.1.60 候選映像：clock與vector/IRQ的原生整合

上一輪屬進度：POST下載腳本及本機驗證已交付。本輪回到原目標，已把固定ID2966的真clock、vector有限捕獲視窗與中斷本體接入C/C++原生啟動元件；沒有把native物件或數值layout當成可原機OTA的BIN。

## 原始與原生證據

`clock-review/`獨立核對234B／93指令、七個內部分支與33筆MMIO數值存取，並直接確認舊2581相應234B相同；兩個後段等待迴圈沒有已見軟體次數界限。`clock-integration-review/`只綁clock-only的372B程式與21引用，當時三UND收據保持為獨立快照。

`vector-review/`從原始bits及r2逐指令核對328B captured view、57個不同self-loop、六個完整handler與四個stub；包括第一MRET後仍有原branch到達的區段，及RAM4 C.JALR返回18746再MRET。真實表長與IRQABI沒有因此獲證。

`vector-native-stage/`產生C/C+++RV32 assembly並通過獨立standalone audit：1278B／13sections、190semantic relocs；15個外部code/data名字保持UND。原bytes對回fixed source，沒有填資料或虛構provider。

父整合`verify-vector-platform.py`已核對1322B code、456B RO、211relocs與35160B單一NOBITS carrier；以section-relative linker views把七個RAM地址綁至既有storage，NOTYPE/size0不是ABS假數值，也沒有新storage或假值。實際ELF ABS-alias反例被拒絕。Clock及vector-base由真實code／captured storage支持，數值witness未覆蓋它們。

目前原生入口在`../../experiments/tsl9-v4160-startup/`。最後整合的九個UND是main、ROM與七個directcallee；嚴格link逐一失敗，不產ELF或BIN。各allocated source byte與fixed original offset一致，C/C++結果逐byte相同。numeric witness是尚缺入口的數字置換測試，未供應那些本體或證明硬體執行。

## 原機剩餘條件

使用者本輪回覆目前無法讀取板上晶片印字，精確硬體仍未知。328B view不等於完整IRQ表；RAM0/4/8、ROM／callback ABI、stack／ISR契約、initializer raw pointers、root／BOOT、必要程式依賴、最終配置與BLE OTA都未驗收。舊R81與V4.1.00的272B缺口保持，沒有混用版號或借其他版資料。

下一步：沿七個明示directcallee與main追實際原生本體及資料引用；只對有原始證據的依賴增加C/C++表示。原goal未完成，target_ready／ota_verified維持false。全程離線，未執行／模擬原始或重建RV32，未操作硬體或額外API。
