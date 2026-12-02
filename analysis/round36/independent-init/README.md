# R36：入口、初始化與原始RAM覆蓋證據

[fresh static](static-evidence.json)逐條比對固定Runtime、canonical與新r2結果；[契約](contract.json)區分已確認、推論與未知。這個獨立問題深入查entry、initializer、first clock leaf與reset memory prefix，未展開其餘callee。[native unit](unit-evidence.json)及[七物件平台](platform-evidence.json)已完成C／C++獨立編譯與ELF核對。

## 已確認的入口與呼叫順序

8FE6..8FF8共8條／18B：16B frame，保存ra於sp+12；8FEA用2B C.JAL呼922E，8FEC用4B JAL ra呼8180。若8180返回，restore ra、a0=0、sp+16、ret。兩個call前都沒有額外argument setup，不能替它們捏造C參數或省略live register state。

922E..926E共19條／64B：同樣16B frame與ra+12，順序呼18588、9A20、19490、9E66、12FDC、8E82、9B2C、9936、9E2C、12B9C、14A54、1524E、16DAC、17176。9246→8E82與924C→9936是2B C.JAL，其餘12個是4B JAL ra。之後restore原incoming ra、sp+16，926A用4B JAL x0尾轉179CA；這個tail不是第15個會返回到initializer的call。

若只移植18588，仍有13個regular callee與一個tail共14個native缺口。過往portable feature model不能當作這些原生函式已實作；本輪沒有解碼其body，也不保證它們返回或保留特定register。每次call後的incidental caller-saved state必須依原碼繼續傳遞。

## 完整18588 leaf

18588..18636是58條／174B，零direct／indirect callee、無stack frame。第一個185CA ret之後仍有分支block，不能在那裡截斷。全部branch/jump留在本body。只修改a2（其中一路）、a3、a4、a5；a0、a1、SP、RA、GP及其他未寫register照原碼保留。

先fresh read32 0x40021004、mask0xC：等於4選數值32000000，非4／8選8000000；等於8時，fresh CFGR bits21:18加2形成factor，17改成18。再依另一次CFGR bit16、後續fresh CFGR mask0xC00000／bit17，或0x40023800 mask0x10，選4000000／8000000／16000000作base，再做U32 product。這是指令中的數字與gate，尚未證明板上真正clock源或頻率。

各路先write32結果至GP+112；接著再次fresh讀0x40021004，取bits7:4作index，LBU(GP+64+index)，再fresh讀GP+112、以RV32 SRL（shift count取low5）右移，最後write32 GP+112並ret。重複MMIO讀取與store後的fresh GP讀取不能被C常數傳播或snapshot取代；原碼不排除中斷／其他共享寫入。

## 原reset資料範圍

reset memory prefix183FE..1844C共21條／78B。AUIPC／ADDI逐式計算出GP=0x20004000、SP=0x20010000、data source=0x1A7E0、BSS end=0x2000C950；不是從文件名稱推定。

| 區間 | bytes／word stores | 已確認用途 |
|---|---:|---|
| source1A7E0..1A868 → RAM20004000..20004088 | 136／34 | 原reset逐word copy |
| RAM20004088..2000C950 | 35016／8754 | 原reset逐word zero |
| CAN2000C034..2000C1B4 | 384 | 完整在原BSS內 |
| Timer2000BEBC..2000BED0 | 20 | 完整在原BSS內 |
| GP+64＝20004040..20004050 | 16 | indexed lookup在原initialized data內 |
| GP+112＝20004070..20004074 | 4 | shared clock word在原initialized data內 |

這證明原始identity區間會被原reset初始化，不能證明新版linker／GP配置也維持同一alias。兩個新增RAM symbol不可各自另配一塊dummy storage而破壞其他函式對相同base的存取。

.data僅讀136B作SHA與address-range候選清單，未dump原始內容，未輸出不屬候選的19個word。15個range hits全部`typed_pointer_verified=false`；0x4000C／40012／40018與0x10000可能是packed scalar或常數，不能因落入ROM／code數值範圍就當可呼叫指標。真正pointer typing與新image relocation仍需各自的load/use證據。

## 原生閉合結果

六個新body共668B；本獨立問題的entry／init／clock是18+64+174＝256B。其餘main／EXTI consumer／CAN consumer只做raw byte與direct relocation閉合核對，深層功能語義由另一獨立問題負責。GREEN C／C++ unit各4224B、1個public definition、23個UND、31個relocs；三個C.JAL均保留2B與rd=ra，926A tail保留4B JAL x0。RED六個MRET在兩語各編譯後六個body失敗，收據保留於[stub-red](stub-red.json)。

七物件C21980B、C++22100B，皆14 definitions、30 UND、165 relocs；舊80個function body與六個raw object SHA保留，向量62個pointer逐一核對。reset的PCREL_HI20／LO12_I現在指向真正18B `__tsl9_runtime_entry` definition，t0接CSRW mepc,t0；沒有用絕對dummy symbol或假body解除undefined。

30個UND仍是8個layout/data義務與22個實際未移植callee；init的13 regular callee與179CA tail仍在其中。這些`void(void)` extern僅承載raw asm符號，不是已知C ABI。完整資料初始化、pointer alias與final linker仍未閉合，原始BSS coverage不能當新版完整RAM證明。[驗證與限制](verification.md)提供精確hash與重現方法。

[最後live audit](final-audit.json)通過53個source guard、24個object SHA／fresh ELF及snapshot／文件連結。編譯階段的R35／209files／2e032…guard對照已封存prior-product，現行R36／214files／77ebab4ba25d41f7610b8d3c821cd932447cc9b541eb82efe7a7bfeea62e048a分開確認；未放寬source檢查。

無網路、安裝、API、原BIN執行／模擬或硬體接觸。沒有讀13E6A body及13EFC／13F00指令。本報告不宣稱已有最終BIN、物理clock、完整startup或可安全燒錄。
