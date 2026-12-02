# R73：三個initializer callback獨立契約

僅使用已准入capture及既有caller metadata。三段合計 **470B／164指令**，capture digest、連續邊界、control immediates、memory widths與PCpairs通過獨立核對；沒有讀原BIN／canonical、資料／ROM內容或新的callee本體。

| 範圍（end exclusive） | Bytes／ops | CFG nodes／edges |
|---|---:|---:|
| 13B5C..13BE8 | 140／46 | 46／49 |
| 16C6C..16D22 | 182／65 | 65／73 |
| 170E2..17176 | 148／53 | 53／60 |

所有指令在「calls返回、external tail為terminal」抽象下可達。16C9C與17138的RET後仍有可達blocks，不可當函式結束。capture保留的max cap不是本輪額外讀取範圍。其他算術mnemonic沿用capture觀察；未聲稱另行重新解碼每個非control／memory指令。

## 三項不能統一的行為

**13B5C有不同return／tail契約。** 先call133FA，再讀config-record原地址C790的halfword+2、byte+5、halfword+6、byte+9。條件提早RET時保留133FA的full raw a0。正常處理中，非零status走raw100／0／13160地址參數的9102 tail；零status才call81B0並fresh讀GP344。差值為wrap32 unsigned；<=34走raw35的同一tail，>34先SW完整a0到GP344，再a0=0 tail13160。兩個tail均先恢復ra／SP，皆為4B JALx0；不能變普通call、布林回傳或推定毫秒。

**16C6C先mask2、再4、再1。** GP361／362各以LBU讀、+1、ANDI255，然後才與2作unsigned比較。因此255→0會直接SB0而不call helper；原2→3才清0進16BF4／必要時16B48。full zero／nonzero判斷不可改成bit0或uint8。mask1路徑先查兩次16BF4；都為零才call9ACE及1291C，否則fresh讀ROM40058並交raw entry a0、a1=1、a2=48。結果都由完整保存mask XOR consumedbit形成；沒有recognized bit回0。

**170E2的status規則不同。** mask1先call16F4A，之後才從GP84 fresh讀4B pointer，再LBU其+8與+3並各mask15。只有+3 nibble==15且8294的**full a0==1**才把保存nibble上限設3；其他情況原0..15照傳A212。mask2從GP84另fresh讀pointer，依byte+4 bit4及AB12的full zero／nonzero決定是否call17048。mask4以a0=0普通call13B5C，然後忽略其status回完整mask XOR4。沒有把GP84未知內容補成預設值，也不增加null／bounds guard。

[逐PC契約及未執行反例](contract.json)詳列原順序與unknowns；[機器證據](static-evidence.json)保留每段CFG、全部直接／間接轉移、memory decode與caller JSON pointers。

## 原生C11／C++17核對規格

三個callbacks本身有18個4B direct transfers：16個JAL rd1及2個JAL rd0 tail（13BB2→9102、13BD6→13160）；另外16D1E有1個2B indirect call。9個本地C.J保留2B。三組PCpairs全在13B5C：

- 13B66／13B6A LHU→2000C792，可對應既有config-record originC790＋2。
- 13B70／13B74 ADDI→2000C790。
- 13BA8／13BAC ADDI→13160地址；與13BD6的直接tail是兩種不同use。

未來只計這三callbacks，在獨立function sections保留symbolic binding時，需18個type17＋3個HI23／3個own-anchor LO24＝24筆；這不是本輪編譯結果，也不涵蓋parent另行准入的helper closure。13B6A必須保持LHU，不可錯當ADDI-form。retained caller的17048、16DAC、17176各有一組地址HI／ownLO對應這三entry，但提供地址不證明ROM會invoke或ABI已知。

無compile、target execution／emulation、網路或硬體操作；未修改產品、父stage、oldseal或helpers。初次探索query誤以為rows在JSON頂層而停止，正式程式使用`callbacks`容器；沒有輸出檔、producer或capture變更。baseline為實際R72／403files／264inputs，memory180UND；本包不認證更後輪的交付。來源及六檔hash見[final-audit](final-audit.json)。
