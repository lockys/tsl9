# R82 updater content：離線 PE 與指紋查核

本目錄只分析既有360448B updater EXE、既有vendor-updater metadata與本輪允許的四份原始payload／transport pattern來源，不執行或載入目標、不連API／網路、不操作硬體，不修改產品或原始檔。`audit.py check`是純host檔案／整數處理。所有raw pattern只在記憶體比較，報告只留offset、長度、hash及計數，不印原payload、UID、VIN或憑證。

實際checker已exit0，parent已審閱方法與結果；evidence保留原draft-named producer schema，final-audit另外明確封存本次分析，不改寫原producer phase。224個明示exact patterns全部0命中，包含完整來源、head64、低熵tail64與distinctive64。兩個distinctive code窗口的unique-byte counts分別為Runtime53、BOOT40，transport中有同一連續窗口。證據分PE格式、全檔指紋、selected靜態內容及coverage／unknown四部分。

PE是i386／PE32，三sections raw ranges為`.text[1000,55000)`、`.data[55000,56000)`、`.rsrc[56000,58000)`；最高raw end等於檔案總長360448，故overlay為0。resource directory的RVA58000映射到raw56000，不能把RVA直接當file offset。CLR directory缺席、VB5! metadata／MSVBVM60 import／native entry及既有報告共同支持VB6 native-code路線；這不表示整份.text都是code，也未完整解析所有VB6物件資料。

遞迴resource directory只發現ICON、GROUP_ICON、VERSION三個leaf，完整記file range與SHA；VERSION tree另解析固定version及有限白名單欄位的長度／hash，只輸出數字版本，不輸出內部路徑。六個string leaf的type1 value length若按UTF16字元數會超出自身node，而同一宣告值按byte數則可容納；這是非標準／malformed長度候選解讀，並非完整標準VERSION樹驗證成功，也不證實際consumer長度語義。獨立52B fixed-version欄位為file/product1.7.0.0，與v3.0檔名不同；兩者都不能作firmware版本證明。這是resource範圍的陰性證據，不排除自訂內容藏在.text／.data。

四份source各比較complete／head64／tail64／有辨識度64B窗口；表示法為raw、連續hex大小寫與standard base64，各ASCII／UTF16LE（raw保持binary），另列既有vendor固定XOR模型的條件patterns。所有搜尋橫跨整個EXE並驗每個完整pattern。tail64只有一種byte，因此任何命中僅合併overlapping runs並計數，不能證明同版。distinctive窗口只從已准入Runtime11844..12388與BOOT2BD8..2C6C的code bytes選unique-byte count最高者（同分比entropy／最低offset）；transport採實際連續存在的同一code窗口，不當作另一獨立image。

exact base64／hex只涵蓋列出的表示法；不同包裝相位、換行、分頁、壓縮、加密或自訂blob仍可能避開這些literal patterns。即使complete與distinctive patterns都未命中，也不能宣稱全局無firmware／ROM。

必要code核對從native entry的PUSH metadata、E8 call及runtime thunk開始。GetFirmware／FirmwareID／XMLHTTP／server-base的PUSH與POST的MOV-to-stack-slot pointer operands對回實際UTF16LE literal；415AB1的E8 rel32獨立算得41A110。既有source-findings指出responseText／CRLF與hex頁處理，本輪核字串與相關固定運算sites，但不冒稱重新完成整個native函式的SSA／CFG。函式prologue只作候選位置，不當完整邊界證明。

靜態下載路徑支持「以XMLHTTP取得文字後處理頁面」的來源機制；沒有發出請求、沒有真實回應，也不證明server仍上線、FirmwareID對應TSL9、目前Runtime版本或硬體ROM。model／vendor字串只是字面線索，不能識別實體MCU／PCB。

完整360448B均已read／hash／pattern-search；這與semantic decoding不同。`coverage`另記PE／selected instruction欄位讀取union，並明列VB6物件、完整native flow與未知encoded/custom blob未解析。最終仍`target_ready=false`，沒有新增BIN或provider。

初次checker實際exit1：既有artifact.json把同一SHA256寫成大寫hex，checker誤作case-sensitive string比較。修正只正規化metadata digest字母大小寫，固定的EXE size及獨立binary digest assertion未改，未更動來源。

第二次checker實際exit1：VERSION leaf長度採字元數導致越過自身node。保留欄位原長度與兩種算式，僅在宣告byte數為偶數且確實容納於node時做有限UTF16解讀，所有非數字值只存hash／長度。這個format caveat沒有被當成已標準化的consumer ABI。

第三次checker實際exit1：既有metadata encoding標籤`utf16le`不是Python codec名稱。修正為`utf-16le`的明確對照，原offset與逐byte equality沒有改動。

封存後唯讀回讀只核member／current-input hashes：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B ./audit.py verify
```

完整唯讀重算會在記憶體重建PE、224個patterns與所有結果，逐byte比較現有evidence，最後執行verify，不寫任何檔案。package搬到D後可指定原workspace；原始prefix guard僅讀相同歷史scope前綴，其他inputs仍完整hash核對：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B ./audit.py replay --workspace 'C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea'
```

`check`只在未封存時可寫evidence，final-audit存在時拒絕覆寫。封存後只用verify／replay，不更動本包內容。完整360448B讀取／search不等於360448B語意解碼；PE／selected instruction欄位read union為7004B，沒有發現明示ZIP/gzip/7z/RAR/CAB literal signatures，未知自訂表示仍保留。
