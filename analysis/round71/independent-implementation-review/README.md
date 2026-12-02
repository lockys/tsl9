# R71 實際 AEEC callback 整合審查

本包與先前六檔預期契約分開；只核對新 staged C/C++ source／retained ELF／receipts，沒有重新編譯、連結、執行 target 或 host測試，沒有原 BIN／canonical／initialized data／ROM讀取。來源與逐項結果見 [evidence.json](evidence.json)，可重現的只讀 checker 是 [audit.py](audit.py)。

callback `AEEC..AF18` 的44B編譯機器碼，分別在 unit／platform／code-only layout／memory layer 對 retained capture 逐byte相同；函式為單一 strong GLOBAL／FUNC／default visibility，沒有新 relocation。舊 source C 的完整27069B與header未改，只append1479B；原328 FUNC names／型別、visibility、original address relationships與code均保存。287個原code／RO groups保持，新增44B一組，沒有用padding或stub替代。

四層實際結果符合預期：feature unit28本體、790B、16UND、59relocs；platform285physical／329names／71public／44hidden、217UND；code-only RO1441B保持；memory layer37個storage bindings、35152B唯一WA/NOBITS、136B獨立A/PROGBITS、RO1577B、180UND。1830relocations只有既有AF44 HI23的target從AEEC UND改為實際定義，AF48 LO anchor及其他site／type／addend不變。37個memory labels／origin／offset／size／type完全保持，stack與ROM仍UND。

對C／C++實際strict-link log核對剩餘180個UND全部fatal，沒有executable。89個native source guards、45個原whole-file與8個prefix、3個完整上一版container prefix都由檔案重新核hash；host receipts的98個guards也重核非carrier部分，保留runtime／BOOT carrier的expected fingerprints但不開檔。各2540／0是父方既有host結果，本包沒有重跑或把它升格為native執行。

本範圍未發現阻斷。opaque initializer的保留只由父方原有equality／digest收據支持，本包不獨立讀其payload；memory ELF whole-file digest亦明確歸屬父方identity，獨立read-set guards只涵蓋tables與舊code／RO。其餘unit／platform／code-only layout artifact SHA有獨立核對。

phase如實記錄：檢查的是staged產物；在本包審核期間父方已完成product-copy，current manifest是R71／400files／264inputs／699cfc16…，R70／397／264／86435642…精確綁prior-product。這裡只核manifest metadata，不宣稱目的地11項jobs或analysis publication已完成。先前封存的設計／預期契約保持當時階段。

callback回傳仍是原raw寄存器契約，ROM是否調用、事件意義、provider與heap角色未知。storage／link進展不證實實體MCU、RAM、ROM、IRQ、final VMA／LMA、BOOT或OTA。封存見 [final-audit.json](final-audit.json)；封存後停止寫入，不改產品／parent來源或任何舊seal。
