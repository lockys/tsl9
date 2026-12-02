# R70：原Runtime地址provider的獨立可行性

**36個RAM地址symbol可由單一原布局容器表示；另1個data_load只能條件綁定。** 其餘181個UND不能由這個provider補齊。這是配置表示的可行性，不是已實作、已供應或已證明原硬體相容。

R69的C／C++ ELF、layout及retained receipts交叉得到：218個UND、491筆引用（245 HI23／246 JAL17），全部有來源JSON pointer，沒有孤立引用或origin衝突。70個symbol有HI/LO證據；其餘148個只有直接轉移證據，**不是缺少metadata**。每筆origin由保留的original_target−實際addend取得；本輪未讀原BIN、canonical、初始化／UID／ROM內容。

| 候選 | Symbol數 | 可表示範圍／條件 |
|---|---:|---|
| DATA起點 | 1 | `__tsl9_data_start`：RAM section offset0，OBJECT136B |
| BSS地址別名 | 34 | 同RAM section、精確offset、zero-size NOTYPE，不猜各object大小 |
| BSS end-point | 1 | `__tsl9_bss_end`：offset35152、NOTYPE0、one-past |
| opaque initializer | 1（條件） | `__tsl9_data_load`：獨立RO136B OBJECT；另需真實內容provenance與placement證明 |
| 不能由此provider綁定 | 181 | stack-top、ROM handoff、未重建code、opaque RO／地址等 |

[完整逐symbol／逐reference的origin與來源pointer](origins.json)包含全部218個symbol；[候選契約](candidate-contract.json)列出34個BSS別名、型別／大小規則、不可綁symbol查詢條件與正反條件。沒有把預期數量當成結果。

## 原copy／zero的算術

既有 `target_reset_fidelity.c` 的原指令註記證明：GP由data_start取得；1841A形成GP+136，18422／18426以4B讀寫複製，1842E做unsigned loop；18432從GP+136開始，18442以4B SW zero清到exclusive bss_end。原數值契約為：

- GP／DATA start＝20004000；DATA end＝20004088，136B；load origin＝1A7E0。
- BSS＝20004088..2000C950，35016B；合計RAM window＝35152B。
- stack-top＝20010000只是observed point；不是從C950到10000推得的stack reservation。

這些是原程式算術與循環的metadata證據，**不是實體RAM容量、合法mapping、heap可用空間或provider內容證明**。來源檔精確行號與hash已記錄在origins。既有placement groups與候選RO136B／RAM window在數值計畫上不重疊；這仍不等於最後ELF的VMA／LMA已成立。

## C／C++配置必須保留的界線

單一35152B NOBITS＋ALLOC＋WRITE容器可以同時保留DATA接收區與BSS區，reset仍負責先copy136B再zero35016B；不要再另配一份重疊DATA物件。34個BSS符號僅表示該section內的零大小地址。實際compiler可能讓assembler alias繼承OBJECT大小，因此後續必須檢查真正ELF的type／size／section index，而不能只看C宣告。data_start是136B OBJECT的特例，bss_end則是one-past NOTYPE0。

全部RAM候選的已觀察target仍在原window；BFB4的−4與−3引用也逐筆對上。這不會把負addend變成新配置，也不能把C790再分配成一個bridge object。最大觀察點或欄位offset並不是完整object extent；heap同樣只有地址身分。RAM0／4／8不在此容器，沒有設定其值或補造callback。

data_load目前只是地址義務。即使新C物件長度136B且RO flags正確，也不能單靠那些metadata證明其內容是原初始化資料。本worker沒有讀／列印／單獨hash該內容；不能用零、假pointer或任意136B取代。若後續parent另在合法範圍完成opaque carrier的精確保留與placement驗證，才可把這個條件候選納入；本輪實際UND減少數為0。RAM-only表示可使數量變成182，RAM＋經證明initializer則可能為181，兩者都仍不是BIN。

## 正反metadata查核與封存

[seal checker](seal.py)只構造synthetic section／symbol descriptors，核對候選的形狀與所有已觀察addends；不產生資料內容、不執行reset或其他target。它檢查正例，也拒絕短136B前綴、錯section type／alignment、ABS alias、錯alias offset／type／size、錯one-past、假的stack容器及錯initializer長度。即使descriptor宣稱內容已驗證，checker仍回報內容／provider尚未在本scope證明。

baseline：R69實際389files／259inputs，manifest `b504527664d4b119d5559c8b619a43fd91a408624dd6d7bd5e8587348eac6c03`；verification `57d5ec96452a1233dddc581bdfdcc5684725401e368a8dbd4f54692a4a145ea5`。現存native為284physical／328FUNC／34components／218UND／1830relocs／1441B RO。這輪沒有重跑compiler、linker、target或舊producer，沒有網路／硬體；產品、父stage、舊seal與helpers都未修改。[最終收據](final-audit.json)列出六檔及精確來源hash；本包未重跑全product member完整性。
