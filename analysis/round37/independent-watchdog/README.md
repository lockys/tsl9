# R37：時脈整數比例與watchdog候選初始化

[fresh證據](static-evidence.json)對固定Runtime、canonical與新r2逐條核對：19490..194B8為11條／40B，9E66..9E8E為15條／40B。兩者均完整leaf、無call／branch、無stack frame。[契約](contract.json)列出confirmed／inference／unknown；[native unit](unit-evidence.json)與[八物件平台](platform-evidence.json)已完成獨立C／C++編譯與ELF檢查。

## 19490：先截低8，再乘1000與截低16

GP+112只做一次LW32；以DIVU除8000000，AND255取quotient low8，先SB至GP+382（0x17E）。再以該low8乘1000，SH low16至GP+380（0x17C）。SB在SH之前，兩筆field相鄰但不重疊，不會寫到GP+383；不能改成一次合併SW32。

原reset的GP=0x20004000，因此來源20004070在initialized data內，目的2000417C..417F在原BSS內。這只有原identity coverage；新版GP／alias／資料初始化仍未知。整數結果可截斷、wrap；沒有量測時脈或換算單位的證明。

return前a4=1000、a5是low8×1000的完整32-bit product，SH只保存low16。a0、RA、SP、GP及其他未寫register保留。若以一般C重寫只看storage，可能忽略caller-saved register狀態；native需逐byte保護。

## 9E66：五個32-bit寫入的確切順序

| site | address | width | value |
|---|---|---:|---|
| 9E70 | 40003000 | SW32 | 5555 hex |
| 9E74 | 40003004 | SW32 | 3 decimal |
| 9E7A | 40003008 | SW32 | 1500 decimal |
| 9E82 | 40003000 | SW32 | AAAA hex |
| 9E8A | 40003000 | SW32 | CCCC hex |

沒有readback／status polling／delay。常數可以放入16-bit不代表原碼使用16-bit寫入。return時a4=0xCCCC、a5=0x40003000，其他register保留。

這個address／key pattern可稱watchdog候選。真正timeout仍需要實體clock source、頻率、prescaler mapping、reload語義及silicon證據；不能從這兩段宣稱特定MCU或計算已驗證的秒數。末筆可能啟用watchdog，所以只compile／inspect，絕不呼叫target body。

## Caller與前輪保護

原init在923A用4B JAL ra呼19490，緊接923E呼9E66。18588與19490之間還有9A20；它在R36屬未移植，本輪也已納入實際body並由另一scope深入審查。本scope維持原GP112 fresh load，不用假定的頻率常數替代。新body真正定義穩定asm符號`tsl9_runtime_unported_19490`／`tsl9_runtime_unported_9e66`；解除UND同時核對實際body，沒有alias或dummy。

實際平台已保留原R36全部86函式body及七個raw object SHA；9236／923A／923E的R17分別解析到實際9A20／19490／9E66本體。`unported`只是保留舊callsite的歷史asm符號，是否已實作以STT_FUNC與body證據判斷。原先22個external callee減成19個，仍有8個layout/data義務，共27個UND。

## 原生結果與界線

[RED](stub-red.json)在兩語各編出七個4B MRET，七個body全部失敗；GREEN兩語unit各2476B、3public definitions、0UND、6個R17。七個body共344B；本scope兩個leaf80B全部raw bytes一致，沒有mask。其餘五個body核對byte與六個實際helper binding，深層CSR／RCC契約由另一獨立問題負責。

八物件C23548B、C++23668B，17 definitions／27UND／171 relocs，MEPC→18B Runtime entry及62個vector pointer仍通過。這些是ET_REL證據，沒有最終image、實體timeout或新版完整RAM layout證明。[驗證與限制](verification.md)保留來源、工具與產物SHA。

[最後live audit](final-audit.json)通過58個source guard、26個object SHA／fresh ELF及snapshot／文件連結。編譯時的R36／214files／77ebab…對照已封prior-product，現行R37／219files／af84d871ce67a65d46b74b644aa51714a7547c8b7c1e4e93a06a2bd7cc2ada74分開核對，source guard未放寬。

原.data136B／BSS35016B仍只證明原identity coverage。無網路、API、原碼執行／模擬、硬體、Flash或安裝，未讀13EFC／13F00／13E6A排除body。
