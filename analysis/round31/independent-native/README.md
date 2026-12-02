# R31：獨立 native reset／clock 審查

修正後的真實C／basic-assembly元件通過獨立原生物件審查。reset第一批指令先建立gp／sp；volatile32 MMIO C core有真正readonly provider table與C呼叫鏈；新增naked clock shim保留原leaf的caller registers及正常返回結果。這些仍是RV32可重定位元件，尚無final image或可燒錄BIN。

[最終證據](final-evidence.json)含精確來源、工具、命令、objects、relocations、raw native decode與stack-usage資料。[audit.py](audit.py)只編譯重建來源及靜態解碼，不執行原BIN／native物件。保留[修正前收據](pre-shim-evidence.json)，不能將它當目前來源的通過證據。

## 獨立發現與修正

原1849E SystemInit是leaf，對a0／a1、a6／a7、t0..t6及ra無寫入；最早的一般C wrapper可能clobber這些caller-saved registers。在ROM handoff前只還原t0=mepc，無法證明整組入口暫存器一致。另最初reset省略原body尾端第二個mret與self-loop。

這兩項已由主實作修正，獨立審查未修改產品來源：

- sc_native_init現在是真正naked函式，先配置48B對齊frame，以12個sw保存a0、a1、a6、a7、t0..t6、ra；呼叫private C core，再以12個lw還原，SP+48後ret。不是依靠C編譯器碰巧未clobber。
- private core的raw AUIPC／JALR immediate靜態算出恰好落到local `tsl9_sc_native_core`。這個本地call已由assembler解決，不能因為沒有named call relocation就誤說缺乏呼叫鏈。private core不是新增public export。
- a2=20000、a3=40021000；fresh HSE失敗正常返回時a4=0／a5=1，成功switch返回時a4=a5=8。來源是93條原碼的18584→1851E→18520失敗路徑及18576..1857C成功路徑；最後才還原原a0。callee-saved registers仍依編譯器C ABI保留。
- reset最後現在有JAL x0 handoff、兩個mret與self-loop，沒有填入假ROM或替代main。

這確認**正常同步返回的明確register mapping**。額外call／stack／IRQ時間與整個ROM handoff協定的等價性仍未證明，不是形式化或實體執行證據。

## 原40＋93條與MMIO順序

Runtime／canonical固定SHA同前輪。fresh r2／canonical／raw BIN核對完整reset183FE..18492共40條，以及SystemInit1849E..18588共93條，總133；未解碼13E6A或13EFC／13F00。

原reset先設gp20004000、sp20010000；word copy到data end，再word clear BSS；寫CSR BC0=31、804=3、mstatus set1888、mtvec=vector|3；呼叫clock、設mepc，再無link跳40000。新版使用linker symbols替代原data／vector／runtime固定位置，保留該順序；這不表示已完成真實linker layout。

Clock C逐項保留40021000／004／008的32-bit讀寫與mask；兩對表面重複的CONFIG讀／寫仍存在。HSE初始poll上限4096，無論poll如何結束都fresh讀bit17；未ready時正常返回。HSE成功後才設定後續CONFIG／PLL，PLL與switch waits維持原本沒有timeout的行為。native provider實際為volatile uint32_t load／store，mask全known；host測試的HALT／unknown不能被當成native MMIO timeout。

成功路徑15個MMIO stores；初始HSE失敗路徑7個。這只描述程式存取，不測量實際頻率／PLL鎖定或確認板級晶振。重建的local machine/counter放在真正C stack，不假造原SP地址；它與原機stack footprint不同。

## 原生證據與連結缺口

| 檢查 | C11 | C++17 |
|---|---:|---:|
| reset＋clock部分連結 | 3816 bytes | 3936 bytes |
| defined public C ABI exports | 4 | 4 |
| relocation records | 21 | 21 |
| 精確允許的undefined | 8 | 8 |
| R_RISCV_RELAX／writable allocated section | 0／0 | 0／0 |

C bundle SHA `1cbc6354c015b61ee7e97a3f47d9e3d10ed9fdbc46ca9d70e4fe17468b9274c5`；C++ SHA `cbe3473030816f8efb771703b69dcc55505766716cbef6863389469eab0630d5`。Clang flags為rv32imac_zicsr／ilp32／mno-relax／freestanding／Oz，linker只用`-r --no-relax`。獨立查核另加fstack-usage產生收據，沒有執行物件。

SC standalone raw object有3個defined exports且0 UND；reset raw object還有sc_native_init未解析，部分連結後此C呼叫已closed。剩下8個UND完全是：data_load、data_start、data_end、bss_start、bss_end、vector_table、runtime_entry、rom_entry，各有`__tsl9_`前綴。沒有額外UND，也沒有把這8項算成defined exports。

data／BSS／vector／runtime位置使用PCREL_HI20／LO12 relocation；reset→sc_native_init用CALL_PLT AUIPC／JALR pair；ROM handoff是R_RISCV_JAL，raw rd確為x0，沒有藉t0做間接跳轉。最終仍須把rom_entry定義為正確absolute40000並證明JAL範圍、vector alignment/mode、Flash image entry、data/BSS alignment／length／GP對應與低16KB ROM RAM保留。沒有dummy vector、main或linker地址來強行消除缺口。

native_backend實際位於readonly section，12B `{NULL,native_read,native_write}`，+4／+8為已定義R_RISCV_32函式指標。native_read／write decode確認單次32-bit lw／sw。普通C closure成立；這不是resident-ROM函式表。

## 堆疊及仍未確認的條件

編譯器.su對naked shim報0，因它不統計basic assembly中的SP調整，必須**手動另加48B**。目前private C core48B，sc_run、modify、read_s、write_s各32B；native providers0B。按已見同步call nesting保守加總上限192B，包含手動shim48；部分tail／inline路徑較少。這不是整機stack／IRQ high-water保證，也不能直接用原16B leaf frame推測新需求。

還缺實際linker script／sections與vector、runtime entry、原ROM身份／handoff ABI、固定RAM ownership與stack/heap／中斷預算。mstatus設MIE與mtvec的相對順序依原碼保留，未因此驗證中斷安全。原ROM execution、new native execution、模擬、BLE／CAN／UART／Flash及網路皆未進行。

本輪亦確認已封存independent-abi六個檔案SHA不變，R30產品177files manifest未改。工具自查曾修正r2 paD超過輸入bytes後顯示zero padding的處理，以及本地已解決call不一定留relocation的假設；只改獨立auditor，未放寬產品契約。
