# 固定2581映像：BF35 writer／lookup domain獨立審查

**結論：尚不能嚴格證明固定映像的所有執行皆滿足q<=238，更不能據此關閉19D10缺口。** 已識別直接呼叫／寫入的條件集合很小，q僅見0、2、3、4、5；但這是有前提的寫入集合，尚非排除ROM、計算別名或外部狀態變更的全域不變量。本輪到具體未知邊界即停止，沒有新增host model、修改分支、驗證器或填入尾端資料。

來源固定為原2581 Runtime76800B、模型base0x8000、SHA256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`。現有feature.c與兩份native assembly C來源只用作錨點；重要位址、參數和store均回到原BIN核對。所有新檔僅在本審查目錄。沒有執行／模擬韌體、執行硬體／網路、修改原BIN、D或舊稽核。

## Lookup實際用的q未被7遮罩限制

- CD64/CD68的AUIPC/LBU pair讀取0x2000BF35，LBU給出完整unsigned byte0..255。
- CDDA的`andi a3,a4,7`只產生寫入frame欄位的副本；原a4中的完整q未因此改變。
- CD9C對原a4左移4位；CDAC/CDB0建立0x19D10，CDB4/CDB6加入16*q與counter，CDB8再LBU。
- counter為`(frame_byte4+1)&15`，因此域為0..15。`q==5`的特殊frame欄位分支也不取代table用的完整q。

實際索引是`0x19D10+16*q+counter`。現有來源可供此起點後3824B，最後位址0x1ABFF。若要對所有counter證明不超界，q<=238是充分界限；q=239、counter=0即0x1AC00。q239..255共17列、每列16B，正是來源未提供的272B。不能把frame欄位的3-bit遮罩當成q<=7的證據。

## 可辨識的直接寫入與caller

| 寫入來源 | 原始指令／位址 | 對BF35的結論 |
|---|---|---|
| CEBA入口 | CEBA/CEBE構成基址0x2000BF34；CECC `a380a700`即`sb a0,1(a5)` | 寫入uint8(a0)，入口沒有q上界檢查 |
| CEBA其他欄位 | CEC8寫active1；CED0寫uint8(-a2)至phase；CED4寫uint8(a1)至budget | 不限制a0的低8bit |
| CEDA非alt路徑 | CF26 `2329f700`為對BF34的4B store；CF14/CF1E/CF36建出0x01000501／0x01000401／0x01000201 | little endian的BF35分別為5／4／2 |
| 原reset zero loop | 18442的zero store，原BSS span0x20004088..0x2000C950涵蓋BF35 | 若該初始化實際完成，q初值0 |
| CF4C ROM邊界 | CF50讀vector slot0x40048，CF58/CF5C構成a0=0x2000BF34；a1=0、a2=16；CF60 `jr t1` | 類似請求清除名義16B狀態區，含BF35；實際provider／ABI／寫入效果未知，不能算成已證zeroing |

從R81已知原code spans逐指令寬度掃描JAL／C.J／C.JAL，CEBA的五個可識別直接caller為：

| Caller | q設定指令 | 呼叫／tail jump |
|---|---|---|
| A148 | A144 `0d45`，li a0,3 | A148 `6f203057` |
| AB90 | AB88 `0d45`，li a0,3 | AB90 `6f20a032` |
| D3D0 | D3CC `1545`，li a0,5 | D3D0 `6ff0bfae` |
| E074 | E072 `0d45`，li a0,3 | E074 `efe07fe4` |
| E572 | E570 `0d45`，li a0,3 | E572 `efe09f94` |

所以這五個直接邊進入CEBA時的q為3或5，而非UI推測或任意raw input。原先僅從target_dependency_closure.c找符號會漏掉target_startup_callbacks.c中的A148；本輪已補到原BIN direct-call cohort。

CEDA直接callers在15B06、15B16、15B26、15B44，分別由小常數選擇器提供4、2、1、條件選出的2或4。更關鍵的是CEDA自身非alt路徑只有q1／2／4可走到該word store，產生BF35的5／2／4；其他q不直接寫該欄。alt分支CF46 tailcall FED4，寫另一狀態欄，不能誤算成任意q直寫BF35。其速度helper、gear比較等條件只影響是否寫入；本輪沒有實作或改動相關控制行為。

CD3A本身可直接寫BF34、BF36、BF37及frame欄位，並不直接重寫BF35。實際直接lookup caller在14BC2。CF4C的可辨識直接caller在1529A，指令`ef703fcb`。名義清除區域的傳入位址及count均已用原指令核對，但resident vector本體不在這份Runtime中。

## 為何不能提升為全域上界

若另外假設：初始RAM／reset契約有效、只有上述直接caller、ROM0x40048確實具有預期清除語意且不破壞其他狀態、沒有alias或其他mutation，則可建立條件集合`q∈{0,2,3,4,5}`，其最大lookup地址0x19D6F確在來源內。這比單看局部U8域更強，但那些前提尚未由固定載體證完。

停止點有具體原始證據：

1. **未知ROM寫入邊界：** CF4C..CF62把狀態位址BF34與count16交給vector0x40048，q在名義區域內。沒有ROM body／ABI／mutation contract，不能用「看起來像memset」取代provider證明。
2. **入口契約無界：** CEBA直接SB a0低8bit，沒有比較238或更小上界。已識別caller的常數界限，不等於所有間接入口／ROM回呼／非局部轉移已封閉。
3. **別名與外部mutation：** 本輪掃描覆蓋已知code spans中的直接跳躍與相鄰AUIPC+LO address references；它不排除較長位址建構、計算式指標寫入、frame/state alias、callback或外部狀態變更。不能把符號名搜尋當成全域memory-ownership證明。

紙上的**入口契約反例**可以具體表示：若CEBA入口a0=239、a1=2、a2=1，原stores會形成active1、q239、phase255、budget2。之後若CD3A取得有效且不重疊的frame，frame byte4低nibble為15，又無中間mutation，則budget降至1、counter0，CDB8讀取0x1AC00，超出目前來源。這只是靜態入口反例，**不宣稱已由上述五個constant caller證出該輸入可達，也不是實機路徑／漏洞／控制操作證明**；未執行任何模型或韌體。

因此目前答案是「全域q<=238未證」，而不是「已證原機一定超界」或「已證可安全縮域」。原strict19D10義務、缺失272B與ROM未知必須保留。不以UI設定範圍縮域、不更改比較／錯誤分支、不從別版本拼接或合成尾端。

## 收據

`review.json`包含固定來源與現有C/layout檔的hash、每個重要原始片段的VA／offset／完整bytes／SHA256、直接caller集合、相鄰PCREL references、條件集合與unknown停止原因。`inspect-writers.py`只做來源byte讀取、數值解碼和有限reference掃描，不執行／模擬韌體，也不建立新的控制model。其掃描限制已在JSON明列，不能拿reference清單冒充完整alias分析。
