# R76：C/C++ 回呼與有限資料依賴

目標仍是可由原藍牙OTA寫入原硬體的BIN；本輪完成的是離線靜態重建，尚無符合該條件的BIN。原始依據固定為伺服器V4.1.00，不能代稱使用者截圖中的V4.1.60。

| 證據 | 本輪結果 |
| --- | --- |
| 新增原生程式 | 37個函式本體、2276B、738指令 |
| 新增原始控制流／位址配對 | 88個直接轉移、85組PC-relative pairs、258個重定位 |
| 新增資料 | 30個精確起點OBJECT views／27個readonly群組／546B；資料本身0重定位 |
| 整合 | 618個physical bodies、707個FUNC names、4591重定位、3023B RO |
| 符號 | 平台51 UND；38個原有RAM綁定後剩13 UND，全部嚴格拒絕最終連結 |
| 保持 | 原581個函式本體與metadata、2477B RO、174份C/H完整前綴；僅3份C/H追加 |
| Host fixture | 每種語言2540 checks／0 failures；130-row fixture未新增原機行為 |
| 來源守衛 | 108 native／117 total；41 whole＋12 frozen prefixes；18個歷史完整前綴核對 |

27個原opaque code地址已有實際consumer證據：四個103xx/104xx入口通往106B8的JALR，其餘經9102儲存scheduler callback並由8FF8／901E／9036讀取及呼叫。A9FE／AA0E經AA6C，AABA是`jal ra,0x9102`，不是tail jump。註冊與可達性不等於原硬體真的觸發或時序已驗證。[code consumer契約](independent-code-reference-contract/final-audit.json)／[限定程式擷取](callback-closure-code.json)。

30個資料視窗依實際lookup/copy/compare operand範圍選取，而非用相鄰地址猜物件大小。545B有觀察／請求範圍，另1B位於1A7D8，僅保留數值位址基底；不稱為第八個已讀取元素。ROM memcpy/BOOL比較ABI、三個U16表的完整安裝與有效狀態、19944 copy的對齊/不重疊/不回繞前提仍保留，不能視為完整物件型別或任意狀態安全的證明。[data extent契約](independent-data-extent-contract/final-audit.json)／[選取範圍](data-window-scope.json)／[有限資料雜湊](data-window-capture.json)。

C/C++來源在產品的`experiments/tsl9-contract-model/src/target_dependency_closure.c/.h`，並在既有`target_feature_init.c`末尾加入B060原始入口alias。既有37個component保留，35個component的object SHA保持不變。這是C/C++加RV32 inline assembly的寄存器ABI重建，尚未完全還原成可讀原始C；沒有執行或模擬目標程式。

兩語unit object SHA：`4255775174e9b5bdbc10eb710a1f925da1d45a0099535251acd1ab87da5d3c4f`；平台：`d7fb74f3b9208dbc746beb6d859af479c569fd669b461f5b79243fe5c56a97cb`。完整收據保存來源、編譯器、工具旗標、object、重定位與逐函式核對；父審核逐項比較原4333重定位，僅允許57個有實作證據的U→D，再增加本輪258個重定位。[stage審核](native-stage-audit.json)。實際目的地驗證會另產生`destination-*`收據，stage結果不重標為目的地或原機結果。

目的地交付證據入口（封存前逐項回驗）：[11項驗證](destination-verification.json)／[目的地ELF父審核](native-destination-audit.json)／[實作獨立審查](independent-implementation-review/final-audit.json)／[整合獨立審查](independent-final-integration-review/final-audit.json)／[舊封存包清冊](prior-sealed-inventory.json)／[本輪前綴與備份清單](baseline-stage.json)。包外的`round76-delivery.json`綁定交付manifest、驗證與分析封存包雜湊，避免封存包自我引用。

歷史code-only中間收據依精確C前綴及保留PS preimage綁定；final unit依目前整檔來源守衛綁定。資料proposal與較晚契約的三處條件文字補充按各自phase保留，不改寫已封存證據。[驗證腳本更正](VALIDATION-CORRECTION.md)另記錄首次layout檢查失敗與修正；B060 alias曾誤插入舊來源中間，已改為真正EOF append並重新核對完整前綴。

目前MCU/PCB、完整BOOT、0x40000 library入口的實際ABI/可呼叫性、實體RAM與IRQ/stack、最終VMA/LMA及OTA接受條件均未證明。[完整缺口](native-target-status.md)。維持離線，不連線第三方API、不送UID/VIN、不操作實體BLE/CAN/UART/SPI/Flash，也不填補假provider讓最終link假通過。

本機驗證（在產品根目錄；兩個native suite可加`-Cpp`）：

```powershell
pwsh -NoProfile -File ./verify.ps1 -Suite target-dependency-closure-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout
```
