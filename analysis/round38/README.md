# R38：GPIO 與排程原生相依鏈

固定 Runtime V4.1.00 SHA256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`。本輪從既有 Runtime init 及 CAN consumer 的實際 call target 9B2C、9B14 延伸，實作七個完整 C11／C++17 原生本體。以可讀 inline assembly 保留完整 register side effects；沒有跳原 BIN、嵌入整個 firmware array、dummy 或猜測的 RAM allocation。

| 原範圍 | 已確認效果 | 覆蓋 |
| --- | --- | --- |
| 9B2C..9B6C | 清 GP+176，配置指標+3 bit0x10 條件下登記9AB0 callback，設定 GPIO，再 C.J tail 9ACE | 23 指令／64B |
| 9B14..9B2C | GP+176為零時 fresh W32 4001080C→XOR2→W32 | 7 指令／24B |
| 9102..922E | 完整15槽、12B stride 排程登記／更新與 ROM call／tail | 115 指令／300B |
| 9A02..9A20 | SP上構造 GPIO spec，CALL18CDC | 12 指令／30B |
| 18CDC..18D9E | spec讀序、pin0..7／8..15 nibble config、逐pin set/reset與config寫序，包括RET後兩段tails | 61 指令／194B |
| 9ACE..9AE0 | GP+176為零時 W32 40010810=2 | 6 指令／18B |
| 9AB0..9AC2 | 先SB GP+176=1，再W32 40010814=2 | 6 指令／18B |

[本體證據](native-specs.json)、[C／C++ 來源](../../experiments/tsl9-contract-model/src/target_scheduler_gpio.c)、[GPIO 獨立審查](independent-gpio/contract.md)、[排程獨立審查](independent-scheduler/README.md)。9B6C 起是另一個函式，未混入 9B2C；GPIO 與排程都是原碼行為，不能直接宣稱實體 LED 或免打擾功能已就緒。

9B4C/9B50（init+32/+36）callback-address HI23／LO24 pair 連到真正私有 9AB0；9102 的 +14/+18 及 +100/+104 兩 pair 連 `__tsl9_scheduler_slots`（原2000BE08）。15×12=180B，終點2000BEBC與既有Timer state起點相鄰，沒有重疊；原BSS的清零範圍可涵蓋，但新配置／alias／lifetime／初始化仍未證。本輪不分配空白記憶體來消除 UND。

排程三路搜尋及副作用分別保留：a2=0先找free，找到可先新增相同callback；第一掃描滿才落入matching／free流程。mode gate用完整原a1，存入mode byte不代表先窄化gate。舊context可能先經opaque ROM40068呼叫，原callbackword並未清除；GP+174在matched路徑早於mode/context stores讀取，在newfree路徑則較晚，不合併。乘1000先按RV32 wrap，再DIVU625；單位與ROM ABI未知。40050／4022C 是恢復frame後JR t1 tail，不改寫為一般call；40058回傳才經SEQZ；槽滿回1與ROM0→SEQZ1不可命名成統一成功狀態。key=0未見validation。

GPIO spec讀序是mode W32+8→僅mode&0x10時讀speed W32+4→pin U16+0。a6=(mode&15) OR選讀speed，沒有二次clamp；raw mode40／72以完整word判斷。低half逐pin可能先set/reset後config word，全部低half完成才fresh讀高half config；不可同時snapshot兩組或合併逐pin MMIO。

兩語真正 RED 各7 mismatch、實際exit1，保留[來源](red-snapshot/src/target_scheduler_gpio.c)與[C](red-c.json)／[C++](red-cpp.json)。GREEN unit各3056B SHA256 `f503f79c79c4972fab97c189f123cc61c9ada295da956e9cc4b7a21781698343`，2公開函式、1顯式RAM UND、10reloc；7body非relocation bytes與原碼相同。4個直接call／tail包含4B JAL兩個、2B C.JAL與C.J各一個；後兩者同為type45但rd與opcode不同，逐筆核對。三組HI/LO另證原target、defined callback／undefined shared RAM與LO anchor。

九物件 platform C／C++25740／25860B，19公開定義、26UND、181reloc；舊93本體literal及328B向量／62target map另證保存。26UND=9layout/data＋17實際callee，僅這個partial-link邊界；本輪減少兩個實際功能缺口，同時明列一個新共享資料依賴。192 body checks是兩語各7 unit＋89 platform，非全體BIN覆蓋率。[staging](verification-staging.json)與[目的地](destination-verification.json)保留完整身份與實測。

原機接線、實體角色、ROM／IRQ ABI、所有初始化／功能、GP data及stack完整配置、final link／shortjump range、封裝與OTA都仍待證，詳見[必要條件](native-target-status.md)。來源不是原機V4.1.60 dump。全程離線，沒有原碼執行／模擬、網路或硬體活動。
