# R38：完整scheduler原生契約

[fresh static](static-evidence.json)對固定Runtime／canonical／新r2逐條核對9102..922E，115條／300B。[契約](contract.json)區分confirmed／inference／unknown。RET9220後的9222掃描loop及922C回epilogue仍是本body，不能在第一個ret截斷。[C／C++ unit](unit-evidence.json)與[九物件平台](platform-evidence.json)已通過獨立compile／ELF查核。

## 原始槽位與frame

9110／9114（s2）及9166／916A（a5）兩組AUIPC／ADDI各自計出0x2000BE08；新code需PCREL_HI20到`__tsl9_scheduler_slots`、PCREL_LO12_I回指自己的HI anchor，addend0，不能沿用舊PC立即數。

15筆×12B＝180B，半開區間2000BE08..2000BEBC；每筆mode在+0 byte、callback/key在+4 word、context在+8 word。最後一筆從2000BEB0起、context寫至BEBB，下一位址BEBC恰是原Timer_state起點。原BSS包含這180B，僅證明identity coverage與鄰接，不證明新版allocation、alias或lifetime。

frame32B按原順序保存s2+16、ra+28、s0+24、s1+20、s3+12、s4+8；sp+0／4不用。兩個JR tail都先恢復原RA/SP，另外兩個JALR則在frame仍有效時呼opaque ROM。

## a2為0時先找空槽

先從index0 fresh讀15個callback/key+4，第一個zero即寫入input a0、mode byte0、original a3 context，a1形成low16(1<<index)。這條路**先找firstfree，沒有先比對既有callback**，所以原碼可能新增相同callback/key；不得自行改成總先dedup。

9152從ROM slot40050載t1，9156 fresh LBU GP+174作a0，恢復SP後915C `JR t1`。這是tail，沒有新增return address，也沒有把ROM結果轉boolean。輸入a1在此路不決定mode，原碼明確寫0。

如果這輪15個槽都非zero，會fallthrough9166再找callback match；不能在第一輪滿時立即return1。input a0也沒有NULL validation，寫0仍使occupancyword為zero，不能自行補不同的行為。

## 其他路徑：先match，再找firstfree

nonzero delay或前述fullscan才進入9166，保存s4=context a3、s3=delay a2、s0=完整32-bit mode a1。逐筆fresh LW callback/key比較input a0；raw a0=0也可能匹配空槽，沒有特別拒絕。

若找到match：先fresh LW舊context到a0，非NULL時9192 JALR opaque ROM[40068]，呼叫前不清contextslot。返回後919C fresh LBU task GP+174，然後SB mode、SW新context；既有callback/key word不改。這個ROM不能在本scope命名為free或推定ownership／回傳ABI。

若無match，再從index0逐筆fresh掃15個zero callback/key。找到時依序SW input a0、SB mode、SW context，**之後**9204才fresh LBU task。existing-match的task讀取在stores之前，新slot的task讀取在stores之後，不能合併成共用snapshot。

第二輪也無空槽時922A設a0=1，922C直接跳9212 epilogue，跳過SEQZ。這個1的業務含義未知，不能只從數值命名成成功或失敗。

## 換算、mode與四個opaque ROM出口

common path先以32-bit MUL計`input_a2*1000`、保留word overflow，再DIVU625。不能改成64-bit先乘或代數化成`delay*8/5`。a1是low16 slot mask；a0是fresh task U8；其他register依路徑與opaque callee而定，不猜完整prototype。

mode store只SB low8，但91C6 gate測試完整s0。例如原a1=0x100會存byte0，仍走nonzero mode tail；不可先轉uint8再分支。

| slot | site | 已確認邊界 |
|---|---|---|
| 40050 | 915C | restore RA/SP後JR t1，raw結果不轉換 |
| 40068 | 9192 | nonNULL舊context時JALR a5，回到9194 |
| 4022C | 91DA | full32 mode非0，restore RA/SP後JR t1 |
| 40058 | 920C | full32 mode為0，JALR後SEQZ raw a0 |

僅最後一條路以SEQZ回1（raw a0==0）或0；兩個tail不做同樣轉換。所有ROM均opaque，本scope不給名稱、不猜ABI、allocation/free或retention。task GP+174是原200040AE，三個讀取均LBU8；初始化與並行寫入未知。

## 原生查核

[RED](stub-red.json)兩語各編出七個4B MRET，七個body均失敗；GREEN兩語unit各3056B、2public definitions、1個明列`__tsl9_scheduler_slots` UND、10relocs。七個body230條／648B，scheduler完整300B包含ret後12B，兩個ROM JR tail沒有任何mask。scheduler只遮罩兩組必須重新連結的PC立即數，實際HI23／LO24與own anchor逐一核對。

另有一組9B4C／9B50 callback pointer pair，原identity9AB0，必須解析到實際18B helper；不能當作RAM pair處理。四個direct code edges為兩個R17／兩個R45，各自核對width、rd及actual target。其他六個GPIO body只做raw／relocation閉合，深層GPIO功能由另一獨立問題負責；9B2C止於9B6C，不讀接續的Flash函式。

九物件C25740B、C++25860B，19 definitions／26UND／181relocs，舊93函式及8個raw object SHA保留，兩個public caller解析到真實body，MEPC及62個vector pointers仍過。剩餘17個callee、9個layout/data義務與所有opaque ROM契約仍未閉合，沒有最終image。[驗證與限制](verification.md)保留hash與重現方法。

[最後live audit](final-audit.json)通過61個source guard、28個object SHA／fresh ELF與snapshot／文件連結。原編譯階段R37／219files／af84…對照已封prior-product；現行R38／224files／4df9dfa1baa6a4b34371069a85806e1d41701920600434585e8c65cfbc8743b0分開驗證，source guard未放寬。

無網路、安裝、API、原BIN執行／模擬、硬體或Flash。未讀13EFC／13F00／13E6A排除body，未處理UID／VIN。此處沒有完整scheduler行為測試或可燒錄image的聲稱。
