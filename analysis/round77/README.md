# R77：補齊有首次讀取界限的兩個資料依賴

已以C/C++的原生readonly backing加入 `[0x19B70,0x19D20)` 共432B、兩個精確OBJECT views。既有618個physical bodies／707個FUNC名字、4591個重定位與3023B RO保持；沒有新增函式或改寫原分支。平台UND51→49，經38個原有RAM bindings後memory UND13→11，嚴格最終link仍拒絕輸出韌體。**尚無可藍牙OTA燒錄BIN。**

原碼位於產品`experiments/tsl9-contract-model/src/target_dependency_closure.c`的R76完整前綴之後，只有資料追加。32個capture providers合計978B（R76 546B＋本輪432B）；整合RO為3455B。C/C++仍含RV32 inline assembly保留暫存器ABI，尚未完整還原原始C，也未執行或模擬target。

## 讀取範圍證據

| 指標 | 首次load前界限 | 捕捉view |
| --- | --- | --- |
| 19B70，HI/LO C992/C996 | `(byte4&0xC0)==0`；offset=`16*((byte5&15)+((byte4&48)!=0?10:0))+((byte4+1)&15)` | offsets0..415，416B |
| 19CB0，HI/LO CAB6/CABA | `(byte4&0xC0)!=0`；offset=`16*((byte4>>6)+((byte4&48)!=0?3:0))+((byte4+1)&15)` | 實讀16..111；numeric-base view112B |

二者在C99E共用byte load。分支、mask與shift都先於該load；中間無call。65536種兩位元組整數組合分為16384／49152個分支案例，得到連續432B原位址讀域聯集。CB0前16B的數值基底範圍已由B70讀域涵蓋，聯集沒有額外未觀察bytes。此為整數域界限，不聲稱每種狀態在原機均可達。[獨立proposal](independent-lookup-contract/proposal.json)／[封存](independent-lookup-contract/final-audit.json)／[父整數證明](local-lookup-bounds.json)。

B70 pointer在C99E被byte值覆蓋。CB0 base暫留a4並經C812→12864→1286E→8214，但821A先覆寫a4，該前綴沒有對舊a4的讀取或spill；沒有由殘留pointer增加另一個讀取範圍。這只追蹤兩個明示PC-relative來源，不分類任意數值alias或外部記憶體副作用。[callee存活界限](lookup-pointer-liveness.json)。

19D10恰好有前16B落入本輪聯集，但其已知row5路徑需要offsets80..95；仍保留UND，沒有用局部覆蓋偽造完整實作。其餘五個查表及四個descriptor仍有條件缺口。[剩餘原機條件](native-target-status.md)。

四份BLE descriptor在固定V1.30 excerpt及完整V1.40 header中均為三個callback欄位；RV32／4B-pointer模型是各12B，但caller只傳遞地址，未讀欄位。兩種header一致仍不能證明真實provider ABI或讀取extent，故不准入48B。三個call後的status覆寫／忽略也不能當作註冊成功。V1.30 excerpt未保存三個API macro，相關macro名稱對照只屬V1.40候選。[descriptor契約](independent-descriptor-contract/contract.json)／[封存](independent-descriptor-contract/final-audit.json)。

## 實際靜態驗證

兩語unit為147948B，SHA `87b9f9f4d437bd27df7398a210af9182a207d2a0e0753649245ba35e4059a22d`；平台314808B，SHA `a484f81cfda535ecf01b55e271da243b100f750be8ea28768db86fd3cf830f59`。新增資料本身0 relocation；全部舊重定位只允許上述兩個U→D轉換。36／37個component raw object SHA不變；舊174份C/H完整前綴保留，只有一份C追加資料。[stage ELF父審核](native-stage-audit.json)。

layout為659群組，memory661 allocated sections、38bindings、136B opaque initializer與35152B NOBITS保持；其11項UND均為strict link的真實fatal錯誤。每語言2540 host checks／0 failures，108 native／117 total source guards；41 frozen whole＋12 frozen prefixes，以及19個歷史完整前綴核對。這些不代表原機行為驗證。

交付封存前另核實目的地11個jobs及原始ELF，不把stage改名為destination：[目的地驗證](destination-verification.json)／[目的地ELF父審核](native-destination-audit.json)／[資料整合獨立審查](independent-data-integration-review/final-audit.json)／[保存性獨立審查](independent-preservation-review/final-audit.json)／[備份](baseline-stage.json)／[歷輪清冊](prior-sealed-inventory.json)。包外`round77-delivery.json`綁產品、分析包與驗證雜湊；保留R76完整426份preimages。

首次renderer輸出超過工具觀察上限，該preview未被當成JSON或重跑native producer；改用有界輸出後才apply。frontier只增加scope-prefix欄位的metadata變動，已保留[精確前像](prior-metadata/frontier-before-prefix-fields.json)與初始2241B SCOPE prefix。兩份獨立契約另保留各自失敗、修正、正式seal沿革，不改寫舊證據。

原始input仍固定V4.1.00，未證明與截圖V4.1.60相同。沒有網路、API、UID/VIN傳送、實體BLE/CAN/UART/SPI/Flash操作或target執行；MCU/PCB、完整BOOT/root、physical resident library／RAM／IRQ／stack、最終配置與OTA接受條件仍未證明。

本機驗證（產品根目錄）：

```powershell
pwsh -NoProfile -File ./verify.ps1 -Suite target-dependency-closure-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout
```
