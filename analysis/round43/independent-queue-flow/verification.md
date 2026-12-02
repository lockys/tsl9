# R43 queue flow 獨立原生驗證

沒有阻斷發現。本scope五個完整函式的273指令／772B，及完整unit十一函式的434指令／1222B，都通過原始bytes與relocation核對。另六個init/scheduler函式的深入語意屬peer scope；此處只檢查完整本體、metadata及binding。

| 檢查 | C11 | C++17 |
|---|---:|---:|
| RET stub RED | 11個預期差異、actual exit1 | 11個預期差異、actual exit1 |
| RED物件 | 2,592B、0UND／0reloc | 2,592B、0UND／0reloc |
| 完整unit | 6,364B、11本體全符 | 6,364B、11本體全符 |
| unit public／UND／reloc | 2／6／58 | 2／6／58 |
| 十四物件平台 | 45,560B | 45,680B |
| 平台public／hidden／UND／reloc | 28／3／39／367 | 28／3／39／367 |
| 舊135個實體函式＋2舊alias | 逐bytes保存 | 逐bytes保存 |
| 舊13 raw object SHA | 12相同、只sgpio因alias改變 | 12相同、只sgpio因alias改變 |

unit SHA256：`7ff397bc6b8d9effffcb900f4d32410ae3b9ebbdae20be92b3bd23311259719b`。

C平台 SHA256：`486d58d7b59d5096b00f7f6f53fc4f46d3a6b36ef1f0e627d390686123d09051`。

C++平台 SHA256：`14a879bb5e2cc458c5f1b07ee6e5e213d71ad8021fe0b50f31d4df00dcd8e242`。

主與獨立實際物件SHA完全一致。證據：[RED](stub-red.json)、[unit](unit-evidence.json)、[平台](platform-evidence.json)、[native verifier](audit_native.py)、[platform verifier](audit_platform.py)。範圍與資料流見 [README](README.md)、[static-evidence.json](static-evidence.json)、[static verifier](audit_static.py)、[selected opcode／mask proof](selected-opcodes.json)。Exact snapshots：[red](red-baseline-manifest.json)、[green](green-baseline-manifest.json)、[platform](platform-baseline-manifest.json)。

## 閉合與明示缺口

16個直接邊全部保留32-bit JAL格式及rd，包含5個JALx0 tail。21對HI/LO包含17個I型、4個S型；每個指令遮蔽的immediate都另外驗唯一relocation、opcode／register／funct欄位、target、精確addend及LO自己的HI anchor。S型mask為0x01FFF07F，沒有遮掉store的rs1／rs2等真正operands。

0x174BA/0x174BE的self pointer仍是真正HI20/LO12_I relocation，精確綁定88B 0x17474本體。自指沒有被略過、留下舊絕對位址或當成無需relocation；即使source用顯式標準.reloc，測試也按同一份raw encoding／target／anchor規則驗證。沒有因assembler曾提前resolve而放寬oracle。

R36 initializer 0x922E的0x926A tail JALx0現指向完整88B 0x179CA；0x17498與0x17514兩個JALra綁定既有完整174B 0x1730E。原有BLE／RTC／RF initializer caller chains保持。peer caller contract的0x17474必須分開理解：a2=15是flags、a4=2才是producer copy長度；這不是本scope event／indexed producer的ROM4C copy7。沒有把17474當15B copy，也未由它宣稱讀取未初始化SP14..26。

新增的 `tsl9_internal_scheduler_register_9102` 為強STB_GLOBAL／STT_FUNC／STV_HIDDEN=2 alias，和原300B registration body同section/value/size及bytes，沒有重複實作。只有sgpio物件容器因此變SHA，原七個本體也在135舊函式逐bytes保存檢查內；另兩個舊hidden alias及binding保持。此scope直接解析實際新alias，缺失alias RED由peer init scope處理。

原RF queue 0x2000C8A8與lookup 0x1A76C只作符號身份，兩個新data皆UND，lookup內容和extent沒有讀取／猜測。C612保持UND／opaque，沒有將portable model當原生callee。scheduler slots仍與既有UND共用。既有353B allocated RO／全部STT_OBJECT、82-word vector／20zero／62pointer refs／53default primitives、BB/LLE、imageentry及MEPC→實際18B Runtime entry都保存。新queue unit沒有allocated non-executable或writable data。

## 關鍵語意與限制

event1優先、空queue／TX拒絕仍consume bit，event回傳保留raw32 XOR。enqueue入口count snapshot與第二次count gate分開，copy後index/count也fresh讀；不能合併成單次queue快照或假定atomic。lookup先用原byte cursor讀table，之後才REM7更新；沒有前置modulo或表長修復。

r2將0x1762E的type列為unk，但opcode字串為REM；額外由raw word0x02E7E7B3的opcode0x33／funct7=1／funct3=6／rd=15／rs1=15／rs2=14確認signed REM，而不是REMU。LBU+1目前值域1..256，不代表可以改掉原signed opcode。

本scope的7B stack copy（條件SDK）只寫SP8..14；LW SP12涵蓋本體未初始化的SP15，仍在已配置frame內。選取bits18..22或23的input mask與SP15 mask沒有交集，結果不使用該byte；這是靜態位元依賴證據，沒有取得其值、執行未初始化C讀取或宣稱frame外存取。原word讀取與部分初始化均保留。C612借入SP8的消費extent／retention未知，不能推導安全保存或只讀7B。

獨立verifier使用SHA pinned的既有ELF parser／JAL小函式，新的unit metadata由raw/canonical自行推導，並非父oracle或第二個獨立disassembler。compiler／linker只做離線編譯及`-r --no-relax`。完整平台stdout首次保存在owned native-output，分頁讀回正式收據；沒有截斷預覽或為讀輸出重編。source／tools／flags／recipe／objects／sidecar SHA都保存；裸函式stack sidecar不等於手工frame／IRQ的實體總budget。

實際resident ROM、MCU、callback ABI／retention、GP來源指標／資料範圍、lookup extent、queue不變式、C612行為、RF／排程成功、競爭／時序、新RAM／GP配置、最終link／BIN／OTA仍未確認。全程沒有網路、原碼／重建target執行或模擬、實體硬體操作，也沒有以dummy函式／資料或猜測linker位置補齊。
