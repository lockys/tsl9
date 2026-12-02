# R40：scheduler事件runner與初始化

[fresh static](static-evidence.json)逐條核對固定Runtime、canonical與新r2：8FF8..9058為38條／96B，9058..908E為19條／54B，合150B。[契約](contract.json)區分confirmed／inference／unknown；[unit](unit-evidence.json)與[11物件平台](platform-evidence.json)已通過獨立C／C++ compile／ELF檢查。沒有追入BLE／UID或identity相關callee。

## 8FF8：每次只處理第一個set bit

16B frame按原序保存s0+8、ra+12、s1+4。從index0到14，以RV32 SRA raw a1再AND1尋找第一個setbit；只處理一個。若這15位都沒有setbit，a0=0返回，因此bit15-only也回0；原碼沒有把它當第16槽。

選到slot時保存s1=原a1，依12B stride取callback/key word+4到a3。若word為0，直接跳9038消耗該bit，**不讀mode／context**，也不清這些field。非NULL才依序LBU mode+0、LW context+8到a0，再AND mode255。

mode byte0時依序SW callbackword=0、SW contextword=0，然後9036 JALR先前載入的原a3。mode非0則保留欄位後call。mode byte本身沒有被寫；清欄位不是已證明的free／ownership操作。

call後本body不再寫slot，所以callback在call中重註冊的資料不會被本body的post-call cleanup清掉；其他並行寫入未知。只確認a0=context的explicit setup，不從其他live registers或`void(void)`宣告猜callback prototype。callback返回值被覆蓋，若它正常返回，a0最終是`(原a1 XOR (1<<index)) & 0xFFFF`。沒有selected bit則固定0，並非一律回原mask。

904C ret後仍有904E..9058共10B的index loop與回epilogue跳轉，屬完整96B body。R38 producer的mode store為byte、但gate用full32；此consumer讀的是儲存的byte，不能把兩者的gate改成同一套縮窄邏輯。

## 9058：opaque初始化與callback地址

配置16B frame後save s0，s0設ROM tablebase40000，load ROM40048，再save ra。a0=原2000BE08、a1=0、a2=180，在9072 JALR。180恰等於15×12B，不足證明count units或fill ABI，不能直接稱已memset180B。

接著從ROM40080載pointer，a0以9078／907C PC pair計出實際8FF8函式地址，在9080 JALR。只有a0重新設定；a1／a2是前一opaque callee留下的狀態，不能聲稱仍是0／180，也不猜event callback API或retention。

返回依序restore ra（9082）、restore s0（9084）、SB raw a0 low8到GP+174（9086），再SP+16／ret。store在部分register已恢復、SP仍有效時；SB截低8但不修改a0，所以函式raw return仍是ROM40080完整結果。

## 與R38 producer的同一storage

9012／9016與906A／906E各自算出2000BE08，與R38兩組producer PC pairs完全相同；範圍2000BE08..2000BEBC是180B，end鄰接原Timer_state。新code必須共用同一`__tsl9_scheduler_slots`符號，不能另配一份slot array。

9078／907C是code address pair，原identity8FF8，應綁到真正96B STT_FUNC；另外兩組是slots data，不能混為三個RAM references。GP+174的SB與R38 producer三個LBU是同一原byte identity；ROM／event ABI及其runtime流程仍未知。

## 原生整合結果

[RED](stub-red.json)兩語各編出四個4B MRET、四body失敗，13B readonly AD另驗仍正確。GREEN兩語unit各3468B、1public definition、9UND、26relocs；四body186條／540B，本scope兩body150B。兩個scope外BLE initializer／wrapper390B只作raw／binding整合，深層語義由另一獨立問題負責。

11物件C30860B、C++30980B，22 definitions／33UND／218relocs。原110函式與10個raw object SHA保留；R36 9246→真356B8E82、8EAE→真54B9058兩層C.JAL皆通過。callback pair解析到真正96B runner，R38 producer兩組加新runner／init兩組共四個HI／LO都指向唯一slots UND、addend0。

MEPC與62個vector pointers仍正確；AD只複製19A84..19A91的13B，19A94保持unbounded data UND，不猜table extent。剩餘21個callee及12個layout/data義務；六個新增unknown仍不展開。[驗證與限制](verification.md)保存hash與重現資訊，沒有最終image。

[最後live audit](final-audit.json)通過64個source guard、32個object SHA／fresh ELF與snapshot／文件連結。原native receipts的R39／229files／94c790…對照已封prior-product，現行R40／234files／a1d57d91ec8772141c70d4cb030bbf7694fa7ac01437a9e024fb4ae296cb62e4分開核對；producer與其他guard未改。

原BSS coverage、同symbol及原Timer鄰接只建立記憶體邊界證據，新配置、alias、lifetime與並行存取未確認。無網路／安裝／API／target執行或模擬／硬體／Flash，未讀19736／18CAA UID、935C身分鏈、13E6A／13EFC／13F00排除body，未處理UID／VIN。
