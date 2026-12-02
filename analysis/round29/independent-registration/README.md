# R29：parameter callback、三個87C4 tasks與role table

只讀固定Runtime／canonical與R28交付基線，fresh r2核對7個完整函數、**521條指令**；所有VA／size／opcode／raw bytes及函數內直接分支相符。[完整證據](evidence.json)保存逐條記錄，[契約](contract.json)列出operands／live loads／限制，[audit_static.py](audit_static.py)是本機唯讀查核程式。未執行或emulate原BIN，無網路／硬體，未改R28或產品。

R28基線為153 files，manifest SHA `6b6c0536ba51433421a70780ec7eb5efc7a17265714a965ba631b6ecd083bf18`；這是R29實作／交付前的身份記錄。Runtime SHA `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`，base8000；canonical SHA `82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8`。

## 8778完整parameter callback

`8778..87C4` 是26條／76 bytes，沒有本地stack frame。先LHU GP158比對完整raw32 a0；不符才讀GP162。duplicate handles選slot0，也沒有FFFE額外拒絕。

匹配後算 low16(a1-12)。若該值<=12、raw32 a2==0、raw32 a3==200，直接返回；三個條件任一不成立，便fresh LBU GP156+4*slot，tail ROM88(task_byte,4,4800)。4800是明確原碼實參，不能在沒有ROM／時間ABI證據時直接命名成milliseconds。

因此a1=65548仍等同low16 interval12；但a2=65536不是零，a3=65736不是200，raw handle10007也不匹配stored7。若typed callback先將全部參數截為U16，會改變raw32契約，必須明示實際ROM呼叫的窄型別前置條件。原callback的C return type未知；未排程時a0可留entry handle，tail路徑可回ROMscalar，不能把這些incidental register值變成自造成功旗標。

## 初始化實際註冊三個相同handler

`8E82..8FE6` 完整117條／356 bytes。三次AUIPC／ADDI都得到**87C4**：

|ROM128 callsite|回值低byte寫入|用途（依路徑推論）|
|---|---|---|
|8ED8|GP165|共用role event task|
|8F62|GP156|slot0 transport task|
|8F78|GP160|slot1 transport task|

這不是只有兩個connection tasks。8FA8會fresh LBU GP165，8FB2 post ROM80(task,8)。87C4的event8在slot/task匹配前處理，所以這個第三task可在8A34呼ROM420(entry_task,0,19A78)，把role callbacks交給ROM。

初始化順序也可見：先ROM72清兩個1062-byte queue，再呼19736／1986A／9058；註冊GP165後經多個setup calls；註冊GP156後在第三registration前SH FFFE至GP158；第三task結果SB至GP160，之後SH FFFE至GP162才ROM312(FFFF,GP136)。ROM304(GP,4,16,19A94)之後才fresh讀GP165並post8。各task回值只被SB，沒有checked-success predicate。

後續還呼12388／173BC，清GP152起3 bytes，再以ROM128註冊**85E2**並SB回值至GP152。9058另外清180-byte BE08 registry、註冊**8FF8**並寫GP174；這兩個不同callback obligations不能當成87C4重複項消掉。

## 19A78與19A94是不同callback carriers

從raw BIN核對12-byte範圍的LE32 words：

|位址|offset0|offset4|offset8|使用者|
|---|---|---|---|---|
|19A78|8A3C|0|8778|87C4 event8 →ROM420(task,0,table)|
|19A94|0|8B2E|0|初始化ROM304(GP,4,16,table)|

這確認了觀察到的pointer carriers與使用點。19A78是三欄role callback table的解讀有強證據，但resident-ROM struct的完整extent、函數prototype、argument/result widths、是否retained等仍未知。19A94是另一個attribute callback obligation，不能用role table替代。

原VA只是原映像中的identity。新C/C++ typed binding要產生真正linked function pointers與relocations，保持NULL中欄、三次task註冊、穩定table lifetime；不得把87C4／8A3C／8778整數cast成新版可執行pointer。若API加上host context或改成窄型別，那是新adapter contract，並未自行證明原ROM可直接呼叫同一prototype。

## 第一個role callback 8A3C的最小本地closure

`8A3C..8B2E` 完整83條，直接依賴85C0與13C22。本次兩者也完整fresh核對。

- state<2不讀message。state2／3只在message+2 type6走斷線；state4只在type5走連線；其他state返回。
- 連線先LHU GP158，再讀message+10的新handle，選第一個FFFE transport slot；兩個都滿則ROM380(new handle)。成功先SH handle，再fresh讀task交ROM80(task,4)。
- post返回後ROM216前**重新**LBU task、LHU handle，並傳真實stack U16=247的pointer；ROM216後fresh讀兩handle是否仍有FFFE，再本地85C0(any_free?1:0)。
- 斷線先依message+4選matching transport slot並SH FFFE，呼85C0(1)；返回後才**重新**LHU message+4，交13C22(fresh_handle,0)。
- 85C0把低byte放真實stack，再ROM372(773,1,&byte)。13C22清的是固定C790 app-registration handle／auth／mode，和GP transport slots是不同表；connect分支本身沒有在此建立C790 slot。

ROM216／ROM372傳入stack pointer的實際同步與retention仍需ROM ABI證據。Source只顯示caller在返回後繼續執行，沒有讀回247的值；不能把這點擴大成「ROM一定不保存pointer」。新provider必須清楚聲明同步借用與memory effects。

## 可移植的鏈與仍未閉合的startup

目前可從原碼整理出：
`GP165 post8 →87C4 →ROM420(role table) →8778 →ROM88(task,4,4800) →87C4 event4 →ROM424(handle,12,24,0,200,task)`，以及role state `8A3C→85C0／13C22` 的本地操作。ROM是否及何時呼回、排程實際時間與硬體動作仍是外部條件。

完整8E82還有19736／1986A／12388／173BC等native prerequisites，以及85E2／8FF8和attribute callback8B2E；不能把一小段typed registration叫作完整startup。最小可攜本地closure可先實作8778／8A3C／85C0／13C22，配合R28 task／transport與明示ROM effects，再獨立核對typed pointers／穩定storage／原生RV32布局。[獨立實測與native查核](verification.md)記錄後續C/C++結果與portable descriptor界線。這仍不證明MCU／PCB、ROM／中斷、完整image placement或原OTA接受條件，也沒有可燒錄BIN宣稱。
