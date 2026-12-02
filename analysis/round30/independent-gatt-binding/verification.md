# R30 獨立 GATT binding 驗證

本範圍獨立核對 ROM304 的 observed operands、19A94 carrier、8B2E 的 CCCD tail 與 typed C binding；未解碼13E6A body或13EFC／13F00。[靜態契約](contract.json)與[fresh證據](evidence.json)涵蓋完整8B2E及8E82共270條；這不等同完整startup。

[最終收據](receipts.json)包含精確來源、編譯器、exe及每個RV32物件的SHA。[凍結清單](red-baseline-manifest.json)保留主實作前18個精確檔案。[獨立fixture](test_binding.c)以自製RAM／provider驗證，不以主suite當oracle。

| 檢查 | C11 | C++17 |
|---|---:|---:|
| 相同最終fixture、凍結stub的compiled RED | 6組／33 checks／28 failures | 6組／33 checks／28 failures |
| 目前實作GREEN | 6組／177 checks／0 failures | 6組／177 checks／0 failures |
| 九物件RV32部分連結 | 34000 bytes | 36856 bytes |
| C ABI exports／defined relocations | 38／102 | 38／102 |
| named undefined／writable allocated section | 0／0 | 0／0 |

測試計數在實作後增加，是因為 provider 內部與 guarded retained callbacks 開始可達；stub不具備callback時，先記失敗並跳過解引用，沒有執行NULL指標。

## 已確認的合成測試行為

- flags拒絕只需bit20，type拒絕不讀UUID／value／clock；CCCD九byte attribute足以到provider，無attr+10或value全span預檢。
- CCCD保留raw32 handle、length、第五operand，明設第六operand1；borrowed pointer數值未知，mapped pointer數值保持logical address；原source views與底層alias保留。provider回傳部分known mask不會被假造為完整成功值。
- ROM304請求保持GP、4、16；第四數值operand為value0／known0。真正readonly C table與穩定machine context另透過typed binding提供；原19A94只作identity。
- provider在register返回後保留binding，仍可呼叫真正C write callback。register缺provider或HALT時沒有fallback。
- 一般parser length0仍透過共享core.context的DA_ROM124 clock，fresh讀provider更新後的last-clock；沒有把clock路由到generic GATT provider。
- GATT provider TRANSFER後，retained BR callback不再讀／寫或呼provider；反方向，retained BR callback TRANSFER後，下一次retained GATT callback亦先停止，兩個child皆保持TRANSFER。

## 原生物件證據

[verify_native.py](verify_native.py)實際編譯九個重建module，檢查RV32 ET_REL與每個call relocation的AUIPC／JALR pair，未執行任何target object。

C bundle SHA `f8748743a7c7cb9c39e828ca93ac44b0ffce877d38e373b15d9e7820e73e60c4`；C++ bundle SHA `746adf131526ca8d368bd5677ae57fb179bb9f47bf7aef2413fb97734fbb6b98`。

兩個table在同一.rodata，flags2（ALLOC且不可WRITE），兩個local同名`callbacks`以section／value區分，未被name字典覆蓋：BR offset340有defined R_RISCV_32函式指標位於+0／+8，+4為0；GR offset352只有+4的defined write函式指標，+0／+8為0。C++亦同，local名稱帶mangling，38個public C ABI exports仍不帶mangling。

## 審查結果與界線

無阻斷finding。診斷指標生命週期文字已修正：last_request可保留未擁有的pointer副本，但不延長caller buffer生命週期，過期後不可解引用；provider不可保留borrowed views。最後host／native已針對更新後header重新編譯並封存。

初始fixture在HALT stub後讀未初始化out，屬測試問題，已初始化並保存[初次RED](stub-red.json)與[初始化後RED](stub-red-initialized.json)；最終收據另含最終同一fixture RED。沒有以調整產品或放寬期待值讓測試通過。Windows PowerShell5腳本載入失敗後，使用工作階段既有PowerShell7正常載入，未修改政策。首次native JSON輸出超過工具上限，縮減收據重複欄位後重新執行。

typed callback/context table不是原resident-ROM ABI，也不可cast後交實體ROM。原ROM304／324 prototypes、table完整extent、retention／ownership、native無context thunk、IRQ與full startup、板級mapping及OTA相容性仍未確認。4與16是原始常數，沒有由兩者推造attribute array extent。零undefined只說明provider皆透過真正C function pointers，不能證明原ROM已被重建。以上結果都是離線模型／物件，未連線BLE／CAN／伺服器，未寫Flash，無可燒錄BIN。

最後稽核收據：[final-readonly-audit.json](final-readonly-audit.json)。
