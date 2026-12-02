# R74：66 個必要程式區塊的 C/C++ 重建

本輪新增 66 個原始 RV32 程式區塊，合計 3,400 位元組、1,124 條指令。它們包含 callback9E8E、27 個有45處已驗證直接呼叫的相鄰入口，及其必要直接依賴。原有 C/H 檔案保持完全相同；不新增 RAM storage、RO payload 或共體 alias。

## 來源與功能界線

- 新模組：[C 原始碼](../../experiments/tsl9-contract-model/src/target_settings_accessors.c)、[標頭](../../experiments/tsl9-contract-model/src/target_settings_accessors.h)。使用可由 C/C++ 編譯的 naked RV32 組譯入口保留原暫存器 ABI；不是原始 C 原型或完整原始碼還原。模組名稱僅便於整理。
- [最終程式碼範圍](callback-proven-closure-code.json)：66 bodies／3400B／1124ops，沒有 pending entry 或停止條件。先前32與48個區塊的有界結果均明載 passed=false 並完整保留；最後一次有限續查重用它們，未重跑原 capture。最終上限128 bodies／16384B。
- [入口證據](direct-accessor-seeds.json)：27個入口來自R73實際ELF的45處R17/R45未解析直接參照，並非依檔名猜測或填滿原映像缺口。9E8E的位址由A27A/A27E載入，交給9102；這只證明原程式登錄了該位址，不證明硬體曾執行 callback。
- 9E8E精確執行 SB zero,183(gp) 與 RET，保留a0。F332/F85A雖只把低8位存入欄位，分支仍判斷完整暫存器，不能把256當0。F714的GP280索引未見原始範圍檢查；重建保留這個行為。135D4的ROM呼叫參數33/4/5保留為原始運算元，未推定拷貝範圍或成功結果。
- 71個直接轉移＝70個4B JAL＋1個2B C.J；101組PC pairs＝88 I／13 S，新增273筆重定位。既有10個外部直接目標都有真實GLOBAL/HIDDEN定義可重用；沒有複製既有本體。
- SRAM參照使用15個既有零大小anchor及signed addend，最大位移絕對值68；僅證數值位址關係，不證原始結構或欄位邊界。

## 驗證結果

[目的地原生稽核](native-destination-audit.json) 及 [實際驗證收據](destination-verification.json) 記錄交付後的11項離線驗證。單獨unit、整體platform、code-only layout、memory layer與凍結host fixture皆覆蓋C/C++，另驗證產品完整性。

| 項目 | R73實際ELF | R74 |
|---|---:|---:|
| physical code bodies | 316 | 382 |
| FUNC名稱（含共體別名） | 367 | 433 |
| components | 35 | 36 |
| public exports（含vector OBJECT） | 102 | 168 |
| hidden aliases | 51 | 51 |
| relocations | 1949 | 2222 |
| platform UND | 202 | 175 |
| memory UND | 164 | 137 |

兩語主cohort共896次本體核對（每語unit66＋platform382），另驗證既有316本體與全部35個舊component的原始字節／SHA不變；原RO1441B與既有opaque initializer136B不變。Code-only layout的public/hidden數字改由實際ELF計算，並與layout contract及前後export集合比對。

Host仍使用原130-row凍結fixture，每語2540 checks／0 failures。100個native guards、總計109個host input hashes；53個凍結C/H維持43整檔＋10精確前綴，九項前次完整容器前綴檢查保留。Host整數／metadata測試沒有執行原始或重建RV32。

## 前輪收據的統計更正

R73 code-layout收據的public72／hidden44是過期的硬編碼欄位；當時實際ELF為public102（101FUNC＋1vector OBJECT）／hidden51。R73 source snapshot亦有11個bytes欄位未隨當時檔案更新，SHA仍對得上。本輪新profile以R73封存manifest核對該差異，重算全部當前bytes與SHA，host guard也同時檢查長度。保留R73封存原樣，沒有回頭改寫歷史收據。本輪計數由實際ELF及父級稽核共同驗證。

## 仍未完成

31個舊UND有了真實程式本體，新增4個尚未供應的位址需求：D69A、F384、F42C、1A7D0；EF80原先就未解析。這些address-only目標未被直接呼叫閉包自動納入，也沒有選讀其程式／資料內容。因此淨減少27個未解析符號，而非所有依賴都已解決。四個JALR provider仍未知。

137個memory UND均會使strict final link失敗，沒有忽略未解析符號、偽造provider或輸出final executable／BIN。RAM backing仍35152B NOBITS、38個既有binding。固定輸入仍為server V4.1.00，不是裝置V4.1.60 dump。實體MCU／PCB／晶振、resident ROM ABI與可呼叫性、RAM0/4/8、完整BOOT/root、IRQ/stack、最終VMA/LMA與原BLE OTA接受條件均未證實。

本輪未連線API、未下載或上傳、未執行原始／重建韌體或模擬器，未操作BLE/CAN/UART/SPI/Flash，未使用真實UID/VIN/key。

## 本機入口

```powershell
.\verify.ps1 -Suite target-settings-accessors-native
.\verify.ps1 -Suite target-settings-accessors-native -Cpp
.\verify.ps1 -Suite image-memory-relocatable
```

最後一項只驗證可重定位物件與未完成的最終連結，不產生可燒錄映像。
