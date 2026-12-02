# R42 獨立 RF flow 原生驗證

沒有阻斷發現。deep scope三個完整函式共104指令／310B；完成／重試／producer的busy判斷、raw32輸入、狀態寫序、callback清除及tail控制轉移均由raw/canonical/fresh r2核對。其餘init／task／status三個本體的深入語意由另一worker負責，此處僅獨立比較完整unit的raw bytes與relocation。

| 檢查 | C11 | C++17 |
|---|---:|---:|
| RET stub RED | 6個預期差異、actual exit1 | 6個預期差異、actual exit1 |
| RED物件 | 1,784B、1UND、0reloc | 1,784B、1UND、0reloc |
| 完整unit | 4,336B、6本體全符 | 4,336B、6本體全符 |
| unit public／UND／reloc | 2／1／52 | 2／1／52 |
| 十三物件平台 | 40,108B | 40,228B |
| 平台public／hidden／UND／reloc | 26／2／37／309 | 26／2／37／309 |
| 舊129個實體函式＋2hidden alias | 逐bytes保存 | 逐bytes保存 |
| 舊12 raw object SHA | 全相同 | 全相同 |

unit SHA256：`177f71baa3073f1809948ec4295f65fe240d71e7bddeb9d5e2ca466de360e841`。

C平台 SHA256：`c86a6641894663ccfb080cdfb0962631ec24107ada5c28edcda638be8968c439`。

C++平台 SHA256：`abe960e7670ee0589f2be3ea700b6e7d058f77987211e4fdce558e8a44fb75c3`。

主流程與獨立編譯／部分連結的實際物件SHA完全一致。證據：[RED](stub-red.json)、[unit](unit-evidence.json)、[平台](platform-evidence.json)、[native verifier](audit_native.py)、[platform verifier](audit_platform.py)。原始scope與語意細節見 [README](README.md)、[static-evidence.json](static-evidence.json)、[static verifier](audit_static.py)。三組exact snapshots分別在 [red manifest](red-baseline-manifest.json)、[green manifest](green-baseline-manifest.json)、[platform manifest](platform-baseline-manifest.json)。

## 真正綁定與未閉合邊界

既有0x8E82 initializer在0x8FB8（原函式+310）之32-bit JAL ra，現在解析到完整126B的RF initializer 0x173BC。原有service／RTC caller chains、兩個STV_HIDDEN alias與五個shared calls仍由原樣舊物件保留。

完整RF unit有四個直接邊：17230→complete171C2為JALx0、172B8→complete171C2為JALra、172D8→retry17216為JALx0、17308→complete171C2為JALx0。不能把三個tail改成call。init的兩個函式地址pair實際指向完整120B task1724A與76B status172C2，不是dummy或猜測可執行地址。

producer1730E是174B真public STT_FUNC入口，並包含完整狀態產生流程；本輪沒有移植／證明其上游transmit caller。不能將initializer閉合誤稱整個原生RF傳送路徑已由主runtime觸發。

24個HI/LO pair包含15個I型與9個S型；state refs只用一個`__tsl9_rf_state` UND加原始精確offset（完整unit為0/4/8/9/10/11/12/13）。函式callback pairs則綁實際STT_FUNC，LO均回指自己的HI且LO addend0。沒有將原始RAM地址寫死於新配置，也沒有建立推測state struct或buffer allocation。

82-word向量表／20zero／62pointer refs／53default primitives、BB/LLE、imageentry、MEPC→實際18B Runtime entry保存。原有353B allocated RO及所有原STT_OBJECT內容保持相同；新RF unit沒有allocated non-executable或writable data，也沒有虛構全域狀態。

## 驗證方法與限制

獨立verifier從原始instruction encoding解出S型split immediate與I型immediate，算回原始target/addend，不以父流程native-specs作唯一oracle。遮蔽的只有JAL／AUIPC／LO immediate；每個site另檢查唯一relocation、type、rd／opcode／rs1／rs2／funct3、target、addend與LO anchor。S型保留mask為0x01FFF07F，沒有把store的operand一起清掉。全部其他bytes及post-RET tail逐一相同。

此流程沿用已封存且SHA pinned的ELF parser／少數JAL normalization函式，因此不算第二個獨立disassembler。compiler／linker只編譯及`-r --no-relax`部分連結，沒有執行或模擬target。裸asm的stack sidecar不是實體stack budget；原始16B frame、provider／callback stack與IRQ競爭仍需額外證據。

平台完整producer stdout首次即保存在owned native-output/platform-run.json，再分頁讀取並保存正式收據；沒有依賴被截斷的預覽，也沒有為讀輸出而重編譯。完整source、工具、flags／recipe、objects與sidecar SHA均保留。R9快取一次過寬舊context預覽已丟棄，正式SDK節錄只含五個官方slot declaration；沒有擴解新BIN的無關函式。

本機R9官方header是條件SDK證據。實體resident ROM、動態callback ABI／retention／重入、copy source/destination容量與壽命、原輸入寬度保證、state／GP配置、RF成功／實際重試／時間／on-air行為、MCU、IRQ／stack、最終link／OTA皆未證明。producer正常回0僅表示進入其本地epilogue；所有provider狀態原樣忽略，不能稱實體發送成功。
