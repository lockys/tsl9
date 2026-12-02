# R67：C/C++ 啟動識別來源讀取函式

已從指定目的目錄實際通過全部九項工作並完成讀回。產品 manifest SHA-256：`6ca340e97a1e0e6f15c56a46c5eb4a6d743178dfb0ce591c0688d24462691851`；實際驗證紀錄：`8c35dc843ed1f299f266c4ab512c7f673117ad30b7edd72301c6b539ab176919`。交付380產品檔案，模型輸入256包含254個C/H/PS及兩個linker LD/JSON，沒有可燒錄BIN。

已將原先未定義的 `tsl9_runtime_unported_18caa` 重建為 C11/C++17 原生函式，啟動鏈 `922E→8E82→19736→18CAA` 的這一個直接程式依賴已定義。未解符號由221降為220；不是原機啟動或藍牙OTA成功。

[本輪必要範圍](scope-admission.md)只開放18CAA..18CDC的50B可執行程式；[原始比對](identity-reader-code.json)含14指令、14個CFG nodes、13條順序edge與唯一RET，fresh r2、保留canonical及原始code bytes相符。沒有讀取實機UID、初始化資料、版本1A7A0、ROM內容或其他新函式；935C等其餘保留限制仍維持。固定來源仍是伺服器V4.1.00，並非實機V4.1.60。

原始指令先LW32@`1FFFF7E8`，依序SB到out+0/1/2/3，然後才LW32@`1FFFF7EC`並SB到out+4/5。新 `target_identity_reader.c/.h` 保留此順序、兩次完整32bit讀取及所有incidental register結果：a0保持pointer、a3=firstword>>16、a4=1FFFF000、a5=secondword>>8。不能把第二次讀取提前、縮成16bit或以memcpy替代。RV32-only naked basic assembly確保原50B，沒有新增邊界檢查、成功回值或identity替代值。程式沒有在硬體或主機上執行。

呼叫端19736原308B與來源均不變；19808的4B JAL原本指向未定義18CAA，現在指向已編入的50B本體。呼叫端保持96B frame，sp+8..13的六bytes依序複製到config+24..29（sp+40..45），保留所有原ROM／pointer／length檢查及三個失敗self-loop。既有公開WCH參考的6B預設路徑與此相符，但不能據此確認實體MCU、ROM或實際識別值；它也不是完整96bit UID讀取函式的證明。

[獨立指令契約](independent-identity-contract/README.md)與[獨立呼叫端研究](independent-identity-callers/README.md)各封存6檔。前者只fresh讀取原50B code，後者只讀保留caller及既有公開reference，兩者沒有編譯、執行或認證本輪原生產物。父稽核另驗證實際C/C++物件。

新unit先以2B RET得到RED，再以同一個未修改的verifier得到GREEN；兩語unit皆1072B，SHA-256 `5e4fcdb5970865aad1f1fe16bd488977f7f634470367fa90a7c85d24c88640cb`，0UND／0reloc。平台皆139476B、SHA `565541bd44b5e1f01c88e066f008c5769f6789226a9ca92b79ebde194372aa8b`；layout ET_REL皆134352B、SHA `688fb0e005be9c6417ed39544b8a6ee5d69f72f1944b85a70b6a75793d1489a4`。

目前33components／279physical／322FUNCnames／68public（67FUNC＋1OBJECT）／43hidden aliases／220UND／1818relocs／1441B RO。全部舊278個實體函式、321個名字及32個raw component SHA保留。只讓19808的同一筆JAL17從UND轉為定義在18CAA，其餘重定位語意不變。新50B與原有code／RO地址計畫沒有重疊；layout285個input ALLOC變282個output ALLOC，148B reset相對offset0/138/142/146與零合成填充仍成立。

[原生稽核](native-readonly-audit.json)的560項body checks是兩語各unit1＋platform279，與R66的unit2＋platform278屬不同cohort，不可將相同計數當完成率。另有558項layout實體保存檢查。host memory fixture未增加identity或provider模擬，各2540/0；來源守衛79／總輸入88，53個frozen C/H維持47whole＋6prefix。

[嚴格最終連結](strict-final-link-gate.json)仍因全部220UND正確拒絕，沒有executable或BIN。ET_REL的section addresses仍為0；linker ADDR assertions不證明最終Flash VMA/LMA。MCU／PCB、實體UID地址可讀性、ROM／IRQ ABI、初始化payload與低RAM providers、剩餘callee及OTA驗收仍缺。

目的目錄完整性、identity unit C/C++、平台 C/C++、layout C/C++、host C/C++共9項工作的實際紀錄見 [destination-verification.json](destination-verification.json)，讀回見 [destination-readback-audit.json](destination-readback-audit.json)。保留44份舊包／4831舊成員、R64三個導航檔及11份產品備份（含一份[補存的layout verifier](layout-verifier-extra-backup.json)）。沒有網路、硬體、BLE/CAN/UART/SPI/Flash或target執行／模擬。目標仍active，`native_bin=false`。

