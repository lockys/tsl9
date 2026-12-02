# R66：C/C++ 片段配置與嚴格連結關卡

已從指定目的目錄實際通過全部九項工作並完成讀回。產品 manifest SHA-256：`e3353091e572d32f8a0d13571cd3add5169e06dd465daae91c26b9299b2571c4`；實際驗證紀錄：`5328ea2a688cf3f7448a1cbc56b82810f553a7eabc4aa3e29383bd5728fbcf5d`。本輪交付374產品檔案，模型輸入253包含251個C/H/PS及兩個明確的linker LD/JSON輸入；沒有可燒錄BIN。

本輪以已封存 R65 為基準，沒有新增讀取原韌體、初始化資料、ROM 或其他函式內容。固定輸入仍為伺服器 V4.1.00 Runtime，不能視為截圖 V4.1.60 的硬體 dump。已編入片段不等於完整韌體。

發現原 C/C++ dispatch 的兩個函式共用單一 1888B `.text`：8294 的10B函式位於offset0，14AF8的1878B函式位於offset10；它們要求不同的 section base，無法同時放回原位址。新增 `target_dispatch_layout.c`，只增加兩個函式的 section attribute（及一個結尾 LF），原 `target_dispatch.c/.h` 完全保留。平台改編譯新來源。所有278 physical／321 FUNC names 的指令與metadata、43 hidden aliases、67公開匯出（66FUNC＋1OBJECT）、221UND、1818筆符號重定位均與R65相符，另外31個component物件雜湊不變。

新增 `layout/known-runtime-layout.json/.ld` 與 `verify-image-layout-relocatable.ps1`。新檢查先以R65的矛盾section得到RED，再以拆分後的C11/C++17平台得到GREEN，檢查程式與契約在RED至GREEN期間沒有改動。六個唯讀section共1441B的原位址來自保留的caller PC pair／table metadata，沒有單憑檔名推測。

重定位linker現在把reset四段放進同一個148B output section，offset依序0、138、142、146；每個輸入位元組保留，沒有合成填充。其餘code及RO分成各自區段，原始76個code holes與未觀察資料空隙維持未知，沒有產出覆蓋它們的平面BIN。

**這尚未證明最終Flash位址。** [小型合成測試](linker-format-probe.json)與實際layout物件都確認：目前LLD的 `-r` 即使通過 `ADDR` assertions，ET_REL的section header仍寫 `sh_addr=0`。因此原VA只作為配置計畫及重定位對照；已確認的是區段內相對offset與原始符號語意。最終VMA/LMA、被套用的relocation值及硬體啟動均未驗證。

C/C++平台皆139232B，SHA-256 `e6510317dfa7af26603a58f5cc51ac727a93b619d604f1bee0d3d98da477e586`；layout ET_REL皆134120B，SHA-256 `c1c8a78907c8e2edccf5f4d4170e231f8166928219efd32436687429c7774cb0`。284個非空輸入ALLOC sections變為281個output sections，只合併四個reset區段；所有278個實體函式及1441B RO原樣保留，全部1818relocations以原VA／型別／符號目的地正規化後相同。

[嚴格最終連結嘗試](strict-final-link-gate.json)未使用忽略未解符號、假provider或ROM絕對綁定；221個未解符號全部成為真正的致命錯誤，未輸出ELF executable或BIN。這是正確拒絕不完整韌體的證據，並非最終連結成功。

[原生稽核](native-readonly-audit.json)驗證主平台及reset unit共560項body checks（暫存階段unit證據重用未變R65；交付目的目錄會重新執行），另外556項layout實體函式保存檢查。主機memory模型仍為原fixture，各2540 checks／0 failures，76個native provenance／85個總輸入；53個frozen C/H維持47整檔＋6 exact prefix。它們不證明原機硬體行為。

獨立只讀研究：[code layout](independent-code-layout/README.md)、[readonly layout](independent-readonly-layout/README.md)。兩者封印各6檔，均只分析保留的R65，沒有編譯或認證本輪產物。本輪父稽核另外驗證實際R66物件。

實際目的目錄完整性、reset C/C++、平台 C/C++、layout C/C++、host C/C++共9項工作的結果見 [destination-verification.json](destination-verification.json)，交付後讀回見 [destination-readback-audit.json](destination-readback-audit.json)。43份舊包／4781舊成員、R64的三個導航檔及8份產品備份均保留。

目標仍為原機藍牙OTA BIN，狀態active，`native_bin=false`。尚缺MCU完整型號／PCB與實體ROM、初始化payload／低RAM provider、實體Flash/RAM與IRQ ABI、完整callee、最終linkerimage及OTA驗收。沒有第三方連線、藍牙、CAN、UART、SPI或Flash操作，沒有原韌體／重建target執行或模擬。

