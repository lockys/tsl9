# R30：GATT callback carrier與CCCD tail binding

只讀固定Runtime／canonical與R29交付基線。[fresh evidence](evidence.json)包含兩個完整函數共**270條**：8B2E..8CFA為153條／460 bytes，8E82..8FE6為117條／356 bytes；VA、size、opcode、raw bytes與函數內直接分支皆一致。[契約](contract.json)逐項保留operands、入口順序、alias與ABI限制，[audit_static.py](audit_static.py)為唯讀查核程式。

沒有解碼13E6A body；它在本輪只是一個dispatch provider identity，也未查看13EFC／13F00秘密。未執行或emulate原BIN，無網路／硬體，未修改R29或產品。R29基線165 files，manifest SHA `b20658750705fd6a695280891e2a6750c7a6dc7d217a7172eb6a14b7e732cbe2`；Runtime與canonical身份仍為前輪相同固定SHA，保存在evidence。

## 19A94 carrier與ROM304的已知operands

raw `19A94..19AA0` 的12 bytes是LE32 `{0,8B2E,0}`。這確認了觀察範圍中只有中間一欄非零，但不能憑它證明resident-ROM callback struct的完整extent、prototype或retention。

8F90 load ROM table+304，8FA4呼叫時明確：
- a0=GP，即20004000；
- a1=4；
- a2=16；
- a3=19A94，算式8F94+11000−1280。

4與16的語意、Attribute array長度與元素大小仍需ABI證據；不能直接把兩個常數乘出64而宣稱已證實範圍。ROM304所在8E82有其他startup prerequisites；單獨做typed register片段不代表完整startup。原GP mapping與原table VA也不能當成新版linked image中的可直接使用地址。

可攜binding應以真正C callback pointer配合穩定context／descriptor，把原19A94留作identity。context-aware descriptor及typed C callback不是已證明的原ROM table／無context prototype，必須明示不能cast後直接傳入ROM。

## 8B2E入口：先gate，再決定CCCD或parser

順序與前綴不可調換：
1. 先讀attribute+8 byte，只消費bit20；設置時直接return8，不讀UUID／value／clock或parser。
2. 再讀attribute+0 byte，非2直接return0。
3. 讀attribute+4的U32 UUID pointer，再LHU該pointer。
4. UUID=2902時走CCCD tail；這條路**不讀attribute+10**。
5. 其他UUID才讀GP36 pointer及其U16 UUID；不符return0。相符後才比較attribute+10的U16與GP42的U16；這是attribute handle，不是把entry connection handle對GP158／162做TX選槽。
6. 全部相符才保存entry handle／value pointer／length到callee-saved registers，再呼81B0 clock helper。

這些是本地存取證據；permissions／UUID struct／實際callback參數型別的名字仍屬推論。不要對所有路徑預先要求完整attribute或value span：例如flags拒絕不需要UUID；CCCD不需要本地讀取attribute handle或value bytes。

## ROM324 tail完整保留與alias

8B64 load table+324，8B68設a5=1，8B6A直接tail：
`ROM324(original a0, original a1, original a2, original a3, original a4, 1)`。

因此entry a0..a4全保留；第5raw operand可推為offset，但寬度與語意仍未由ABI證實。entry第6operand從未被讀取，不能誤傳成最後一參數；原碼明確改為1。

CCCD本地不配置、不copy，也不先讀value bytes或檢查length／offset。typed provider應拿到原attribute／value來源的真實references及alias，不能換成獨立copy而改變可觀察效果。僅snapshot view descriptor，讓bytes保持live；若兩個source alias同一個RAM／C object，provider仍應看見這種關係。ROM324是否改動CCCD table／其他RAM、是否保留pointer、真實status型別都未知，需明示provider contract。正常tail回值來自provider，不是自造統一成功值。

## 一般parser入口對binding的限制

一般parser路徑不檢查entry offset或第6operand；它覆用a4/a5。對應attribute相符之後，即使len0也先81B0，再fresh讀GP168 last-clock，unsigned delta>299才清GP164，並總是寫入now。沒有native clock_set或每connection獨立parser。

byte loop每次先在8C0A讀state，再8C0E讀來源byte。來源base／entry handle／length在clock前已保存，但來源bytes、parser RAM與之後讀取皆live；clock／dispatch或此前store造成的alias變動必須可觀察，不能整批snapshot來源。

native比較用low16(index)<raw32 length，source地址卻用完整index。raw length>65535沒有本地早期長度拒絕，正常比較不會終止。可攜API應明示U16 caller前置條件或有限分析budget/HALT界線；不得假造原機return0或偷偷截斷raw length。

8CEC只把saved connection handle、fresh command、固定mapped payload B9D8與fresh U16 payload length交13E6A provider。callback正常返回後才清state0並繼續loop；HALT／TRANSFER要保留state6／先前prefix，不執行清零後綴。最後callback return0只是接收端callback的回值，不能說明應用命令成功或peer收到回應。本輪不追dispatch body、不提取秘密、不發出服務請求。

後續API落地時，獨立測試將以本地合成來源核對CCCD raw operands／alias與typed registration pointer邊界；native object／partial link只證明C符號與relocation，原ROM／board／startup與OTA gate仍保持未驗證。

API落地後的獨立測試與原生部分連結已完成，詳見[最終驗證](verification.md)及[精確收據](receipts.json)。本段之前為實作前靜態分析記錄；沒有以後續模型結果回寫成原ROM／板級證據。
