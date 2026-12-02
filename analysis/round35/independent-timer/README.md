# R35：Timer候選IRQ的完整靜態契約

Timer本體977C..9936為138條／442B；clock81B0..81CA為11條／26B；stop93CC..93EE為12條／34B。[fresh證據](static-evidence.json)共161條／502B，全部raw Runtime／canonical／r2一致。直接native closure只有clock與stop，新增依賴已先回報；外部仍有ROM104、ROM124與nullable RAM callback，未讀它們的body或執行原碼。

[18組PC references](pc-references.json)逐項列hi／lo VA、I／S、registers、計算後RAM identity與新symbol addend；[完整契約](contract.json)分開記錄指令事實、候選命名與未知項目。[auditor](audit_static.py)只讀本機固定資料，沒有模型執行或網路。

## PC位址必須重新連結

原9798 AUIPC＋979C ADDI計算出s2=0x2000BEBC，s1隨後取同值。其他17組PC-relative pairs指向同base的+0／4／5／6／8／12／16欄位；不能把原AUIPC／low立即數原封不動放在新版flash位置。

移植應用`__tsl9_timer_state`加原field offset作PCREL_HI20，配對原register及I或S格式的PCREL_LO12到對應hi label。這只是symbolic RAM義務，尚未證明新版RAM layout可把它綁定於某個有效storage。

六個direct calls：97B0、9846、9874、98EA到clock，皆4B JAL ra；990A、9918到stop，皆2B C.JAL（implicit ra）。前者應為R_RISCV_JAL，後者R_RISCV_RVC_JUMP且保留C.JAL opcode，不能錯換C.J x0。內部分支保持在977C..9936，early MRET97E0不是整個body的結束。

| RAM base offset | 寬度 | 指令觀察 |
|---:|---:|---|
| 0 | U32 | deadline，clock後fresh讀；各phase寫新值 |
| 4 | U8 | 選擇output來源，state3末尾清0 |
| 5 | U8 | state0／1／2／3，增量以byte store wrap |
| 6 | U8 | record index，state2先增量wrap再讀record |
| 8 | U16 | 結束gap，一次判斷、clock後再次fresh讀，再清0 |
| 12 | pointer32 | nullable callback，先清slot後invoke |
| 16 | pointer32 | 六byte record table，沒有完整span或NULL前檢 |

## Entry／frame／branch順序

Timer配置16B，先保存s0於+12，設定s0=0x40000400並讀pending U16，再保存s1於+8／s2於+4；+0不用。pending bit0為0時直接恢復／mret，沒有clock或state讀取。

bit0非0才fresh再讀pending，清bit0後write16，然後呼clock。deadline在clock返回後才fresh讀；以unsigned `now<deadline`決定返回。只有到期後才讀state byte。其他state值直接恢復／mret，不能自行加入deactivate或錯誤回覆。

本IRQ不保存ra或一般a／t registers，會經多次call改ra；需要原core／PFIC自動context契約。clock另配置16B保存ra於+12並ret，stop無frame。已見軟體frame相加仍不代表整機stack／IRQ nesting或ROM call stack已安全。

## 四個state的已確認存取

state0：fresh讀index與table pointer，取record+0 U16，以原signed DIV計`1000000/divisor`後減1、取低16寫0x4000042C。沒有除零檢查；若改寫成普通C除法，必須另處理ISA corner case，不能引入語言未定義行為。再依flag+4選常數200或GP+84的pointer之+2 U8。寫0x4000043C後fresh讀回，若大於200才再寫200。不能把MMIO讀回視為先前寫值而省略。再clock，fresh讀index／table／record+2 delay，寫u32(now+delay) deadline，最後fresh讀state並+1 byte store。

state1：先write16 compare0，再clock，fresh讀index／table／record+4 delay，加now寫deadline，最後fresh讀state＋1。

state2：先讀原index與table pointer，index+1以U8 wrap並store，再對新record+0做LHU。這次read在NULL判斷之前，不能插入原碼沒有的NULL／bounds gate。若非0，state寫0並返回；若為0，table pointer非NULL才呼ROM104並清table slot。gap+8先讀一次判斷：非0則clock後fresh再讀gap、寫deadline、清gap16，最後fresh state＋1；若gap為0，呼stop後返回。不得把兩次gap讀取合成snapshot。

state3：先stop，再fresh載callback pointer。非NULL時先清callback slot，再設a0=0呼叫；callback返回後才清flag+4。callback可能改動共享RAM，不能預先snapshot後覆寫成假定值；prototype與其他入參register意義尚未確認。

## Clock、stop與外部依賴

clock讀ROM table+124（slot0x4007C），間接call後以word-width MUL10、logical shift-right4返回a0，即`u32(raw*10)>>4`。這有word wrap，沒有提供量測時間／單調clock證明。cached V1.3官方header候選宣告為uint32 TMOS_GetSystemClock(void)，不足證明實體resident ROM。

Timer的ROM104 call在98D6，slot0x40068；a0是非NULL的table pointer，candidate header名為tmos_msg_deallocate、uint8 status(uint8_t*)。原控制流不依status分支，仍不能捏造其a0／memory effects。未知allocation／ownership與ROM實作本輪不擴張。

stop依序write16 0xFFFF到0x4000042C、write16 0到0x4000043C，再fresh read16 0x40000400、清bit0並write16，保留a0。pending清除仍由Timer entry負責。callback在992A另為raw dynamic function pointer，不能從候選名稱假定context-aware ABI。

cached SDK的TIM3_IRQn=45，observed向量word45確指977C，TIM3_BASE0x40000400亦吻合。可稱Timer3候選，但物理MCU／ROM／PFIC、RAM初始化／record extent、callback lifetime與真正頻率／排程意圖均未確認。deadline是直接unsigned比較，不能改造成假定wrap-safe的相對時間邏輯。

## 原生編譯與獨立ELF查核

[RED](stub-red.json)在C／C++各編出六個4B MRET，六個body均失敗；這是真正編譯後的失敗，未執行RV32。隨後[GREEN unit](unit-evidence.json)兩語各4144B，六個body共810B，其中本獨立問題的Timer／clock／stop共502B。除必須重新連結的立即數外，每個byte均與固定Runtime相同。18組Timer PC pairs、四個4B JAL ra及兩個2B C.JAL均核對實際relocation、register、target section／value與low-anchor，不只計算數量。

[六物件平台](platform-evidence.json)C18616B、C++18736B，皆13個public definitions、9個明列layout/data UND、134個relocations、無可寫的allocated section。向量slot36指向實際CAN函式，slot45指向實際Timer函式；53個default primitive、image JAL與原R34全部74個函式body保留。CAN三body亦核對raw bytes與兩個direct calls／一組PC pair以證明模組閉合；其深層CAN語義由另一獨立問題審查，本文件不冒稱已由Timer研究證明。

這些是`ET_REL`與原生指令證據。兩個2B C.JAL有最終placement／range限制，尚未經final linker解決；9個UND也刻意不填dummy。沒有最終可燒錄BIN、完整RAM初始化／alias、ROM實體ABI、IRQ auto-save／stack上限或硬體頻率證明。[驗證與限制](verification.md)列出精確hash及可重現流程。

原產品204files／manifest fd08acfb43aef10579aec4e047698409b41bd20f15c466f4394ba3dbb05c72df在上述編譯查核前後一致。父流程交付R35後，[最後live audit](final-audit.json)將該舊階段guard對照已封存prior-product，另驗現行209files／manifest 2e032b6d56dc65bed51f76ece90f961fd9031cec453039a2e5e9d4989080f403。無網路、原BIN執行／模擬、硬體、Flash或安裝，未解碼13E6A／13EFC／13F00。
