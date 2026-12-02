# V4.1.60 平台相依與可讀 clock C/C++ 移植

前一輪已交付的完整原指令整合維持640配置／8107 RELA／31真UND。本輪不替換那些配置、不關閉未證實契約，也不以新模型的編譯成功宣稱原機可開機。

本輪實作是 `experiments/tsl9-v4160-clock-contract/` 的六份來源，對應原ID2966 `1874A..18834` 的234B／93條指令。`vc_clock`用C保留每次原MMIO與堆疊存取、AND／OR、fresh狀態分支、cold tail及無原逾時的後段poll。C11與C++17主機合成測試各7組／36602項通過；先前stub在相同測試的正常返回條件上失敗，記錄在 `clock-red-result.json`。

同一production source亦已編成freestanding RV32IMAC relocatable object，提供自己的 `vc_init`／`vc_clock` API。兩種語言的整個object hash不同，不能稱為byte-equal；也沒有稱為原234B指令的相同機器碼或原clock ABI替代。沒有libc／runtime namedUND，但仍需顯式記憶體後端。原工程的31UND不會因這個獨立物件而減少。`VC_RETURNED`是分析控制流，並非原函式成功碼；原clock body未設定a0。

來源與結論：

- `canonical-obligations.json`：從實際640整合物件及8107重定位重算31個真UND。10個地址已有原本地code私人storage，但callback契約仍開放；20個為opaque取址／資料參數契約；1個是外部resident入口。因此31不是31個完全缺失的函式本體。相同VA已有storage也不能自動關閉ABI、生命週期或讀域義務。
- `provider-carriers/`：22份原BIN以原header／vector／startup交叉核base，4 BOOT位於1000..4000，18 Runtime最遠至1B000；全22份reset最後都外跳40000，未識別到涵蓋40000／40034的provider。這是指定輸入及已識別載入區間的有界結論，不是全機沒有library，也不是immutable ROM證明。
- `rom-abi/`：區分原40000 handoff、候選40034 function-table base，以及候選SDK的BLE_LibInit slot400A4。候選tmos_memcmp的BOOL式契約不可直接換成libc memcmp三值比較；實際slot值／callee語義／寄存器保存仍未知。
- `irq-memory/`：獨立原clock／IRQ／向量與RAM地址證據。初始SP／GP及BSS extent不證實體容量；有限vector capture不證全表長度，特殊entry frame不能用普通C ISR signature取代。
- `clock-model-review/`：綁六source、兩actual receipts／host EXE、原234B及兩RV32 ET_REL物件。主機測試不等同實體時鐘或IRQ／resident驗證。
- `delivery-review/`：交付只新增新model與report，全部舊檔案保持原hash；目的地fresh host／cross compile及readback結果以新 `destination-verification.json` 為準。

來源映像SHA-256為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。候選WCH header為V1.40；應用中的V1.3 label不能證真正resident版本。要將最終Runtime BIN的外部resident相依閉合，仍需有provenance且版本適用的resident artifact或另外明確授權的readback，核實實slot／target／ABI與memory mapping；不能補假provider或把witness ABS當實作。

所有檢查維持離線，只執行合成host測試及本機compiler／靜態工具；未執行或模擬RV32、未操作MMIO／BLE／CAN／Flash硬體、未下載library。可燒錄BIN仍未達成，原晶片／PCB、IRQ／ROM／BOOT與OTA適用性仍待證明，`OTA_ready=false`。
