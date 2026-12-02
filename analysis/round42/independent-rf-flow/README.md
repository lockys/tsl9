# R42 RF producer／完成／重試獨立審查

只分析固定 Runtime V4.1.00 的三段完整函式；raw bytes、canonical、fresh r2 逐指令相符。[證據](static-evidence.json)與[重現程式](audit_static.py)保留來源、工具及 product phase SHA。

| 入口 | 終點（不含） | 位元組 | 指令 |
|---|---|---:|---:|
| 0x171C2 complete | 0x17216 | 84 | 29 |
| 0x17216 retry | 0x1724A | 52 | 16 |
| 0x1730E produce | 0x173BC | 174 | 59 |

共310B／104指令。17個 AUIPC/LO pair（8個I型、9個S型）皆指向原始 0x2000C79C 加精確 offset，須使用同一 `__tsl9_rf_state` UND 加 addend；沒有推定 struct、分配容量或新RAM地址。唯一直接跨函式邊是0x17230→0x171C2的32-bit JALx0。完成路徑有動態 callback JR；重試路徑有ROM JR，均不能改成一般call。producer 首RET後的173B8/173BA busy分支完整保留。

## 確認的資料流

state+9 同時是 producer 的 busy 判斷與 `low8(raw_length+3)` 儲存欄位，不是單純布林旗標。非零即回1，發生在GP366／state寫入及16B frame配置之前。可進入時，先LBU GP366，加1／AND15／SB；該四位sequence與原始a2 flags OR後只在SB時截成8位，flags沒有先AND15。

header半字為 `low16((raw_a0<<8)|(raw_a0>>8))`，raw_a0先保持32位。不得提前轉成uint16或普通16-bit byteswap；原始byte2仍可經OR影響結果。狀態寫序為 SH header+10、SB flags+12、SB counter+8=50、SB length/busy+9、SW callback+4，才呼叫copy provider。

copy provider指標由ROM槽0x4004C在每次呼叫前讀取，a0=state+13、a1=原a3 source、a2=原a4完整32位長度。只有state+9截斷，沒有可見長度上限檢查。接著fresh ROM0x40200以保存的原a1為a0；fresh ROM0x40058拿task byte、event2、320；fresh ROM0x40050再次讀task byte、event1。這兩個task byte讀取不能合併。provider返回狀態沒有被檢查；producer正常epilogue固定回0，不能稱射頻或排程成功。

完成函式先讀ROM0x4005C，再配置16B frame、保存原a0，呼叫provider(task byte,2)。之後先SB0 counter+8，再SB0 length/busy+9，才fresh LW callback+4→t1。nonnull時a0回原輸入、還原s0/ra、SW0 callback+4、還原SP，最後JR保存的t1。這是tail callback，沒有本地回呼後續操作。NULL則還原frame直接RET，沒有強制a0值；不可以假設回0或原輸入。

重試讀counter+8，減1、AND255、SB後才分支；原值0會wrap成255，沒有修復。結果0時a0=1並tail JALx0完成函式；非零時fresh ROM0x40058→t1，a2=2、a1=1、a0=fresh task byte，然後JR。實際重試次數、排程接受及時間都未觀測。

## 條件 SDK 與未知

只用本機R9保存的官方header revision `64be9554615df522899579633530fd234d685682`（raw SHA `647a185941fedeb6ba16d544d9bca91a6f53219bb649a5513b59abeb21a9a94c`）作條件對照：ROM4C宣告void memcpy(dst,src,uint32 len)、50=set_event、58=start_task、5C=stop_task、40200=void SetChannel(uint32)。精確宣告／原行號在static-evidence的conditional_cached_SDK。這不證明實體resident ROM版本、實際call ABI、provider效果或hardware身分。

callback是原輸入的動態指標；沒有解碼其本體或推定原型、同步、重入及壽命。來源／目的容量、overlap、payload是否被保存、state配置、GP／stack／IRQ／最終link與OTA皆未知；busy讀與寫不是原子鎖。這輪重建必須忠實保留原始truncation／copy長度，不自行加bounds repair來改變行為。

查詢R9快取時一次欄位篩選誤帶nested images，產生過大的舊context預覽；該預覽已丟棄，沒有作本輪證據，也未複製其中無關函式。正式證據只節錄五個官方slot的明確definition/prototype欄；新BIN解碼僅限上述三段。沒有進入動態callback、其他worker本體、身分鏈或受保護區域。

獨立 native RED/GREEN 與十三物件平台已通過預期檢查，詳見 [verification.md](verification.md)。C／C++ unit皆4,336B；C平台40,108B、C++平台40,228B，26個public＋2個hidden alias、37個明示UND、309個relocation。舊129個實體函式本體與2個hidden alias、12個raw object SHA、向量表／RO／MEPC全部保存。這是ET_REL組件，不是最終可燒錄BIN。

全程沒有網路、原碼／重建target執行或模擬、射頻及其他硬體操作。最終封存另核對來源、產物、文件連結與明確product phase；不會把local/native/SDK證據稱為實體ROM或RF執行驗證。
