# R32：IRQ入口與platform部分連結獨立審查

真實naked C／basic-assembly的BB與LLE入口，在C11及C++17物件中均與原Runtime的12／134 bytes完全相同；加入platform後亦保持。原reset／clock的來源及11個函式body未變。這確認離線編譯與位元組，不確認實體中斷ABI或可燒錄image。

[最終證據](final-evidence.json)記錄精確來源／工具／命令／物件SHA與byte checks；[auditor](audit.py)只編譯與靜態decode。[凍結基線清單](red-baseline-manifest.json)及[compiled RED](stub-red.json)保留mret-only實作前狀態，非未編譯的假失敗。

## RED／GREEN與原始邊界

凍結stub／header是精確原樣複製，source前後及copy SHA相同。C11、C++17都編譯成功，各兩個byte checks失敗：兩函式實際均4B mret，分別不足12／134B。換成完整實作後，同一auditor的四個byte checks全通過。

fresh r2從明確入口重解BB18492..1849E共4條、LLE8490..8516共64條，所有bytes對原BIN吻合。linear canonical只有LLE的8492起63條，**缺8490入口**；這63條加BB4條皆一致，不能宣稱canonical原本完整涵蓋64條。入口8490由fresh r2與原始bytes確認，未改canonical。

BB body SHA `f7a24c86bf0be9fc86c0c96ee6947f62ee99e3e99f8f703419047c350557611e`；LLE body SHA `d4cd66dcce6f24ad8ca4dc75e882cb851321268c465e2b644de42e3cd95f7f2a`。這些是函式body，不能混同整個ELF object SHA。

## BB入口

四條確為lui a5,20000；lw a5,4(a5)；jalr a5；mret。它讀logical RAM20000004，再以該數值作callback；沒有NULL guard，也沒有C prologue或額外軟體保存register。

因此，BB能否保留被中斷狀態依賴原core／PFIC自動context行為及resident callback契約。只有bytes相同不能證明在任意RV32核心可用；沒有新增泛用interrupt attribute取代此行為，也沒有實際呼叫callback。

## LLE入口

先SP−128，再以29個sw保存ra、tp、t0..t2、s0..s1、a0..a7、s2..s11、t3..t6，依序位於frame+4..116；不是保存gp或原sp。frame+0／120／124三個word保持未寫入。入口SP若原本16B aligned，128B調整保留對齊；實際bounds／nesting未知。

dispatch原樣建立a1=gp+384，讀a0=RAM[a1]，再jalr a0。gp若20004000，slot地址才是20004180。callback看見a0為函式值、a1為slot地址；不能把這兩個register自行改成context-aware C參數。其餘interrupted argument registers也沒有被清零。

呼叫後29個lw按相同offset還原，SP+128後mret。只在jalr局部使用norvc，保留原84D2的32-bit指令；其他壓縮形式仍匹配。沒有預先NULL驗證、其他CSR操作或額外wrapper。gp由被呼叫者保留的要求／硬體context仍需證據。

## 物件與既有元件保存

| 檢查 | C11 | C++17 |
|---|---:|---:|
| IRQ raw object | 1128 bytes | 1128 bytes |
| IRQ exports／undefined／relocations | 2／0／0 | 2／0／0 |
| 三元件platform ET_REL | 4288 bytes | 4408 bytes |
| platform defined exports／undefined／relocations | 6／8／21 | 6／8／21 |
| 原R31函式body逐byte保存 | 11 | 11 |

IRQ raw object兩語言同SHA `f9e3ce22333fa8dbb5feba30a2e3bcedacdeea75e8251fd5972ad3f101ce7d0a`。主流程IRQ單物件經`-r`後1256B是另一產物階段；不能拿尺寸差異當成body差異。

platform C SHA `0c884c84f9eb909b54a66c5931985a1e7cb1f50fe2e64242b7e668aa53254d88`；C++ SHA `a198f3a39c2bee45855e0db0bf6d7a08d724fb43666745435146bd5354fd84d1`，與主流程相同。三物件為startup_clock、target_reset、target_irq，以Clang rv32imac_zicsr／ilp32／mno-relax編譯，再ld.lld `-r --no-relax`。

SC／reset的五個來源／標頭SHA與R31收據相同，兩個raw object SHA也相同；platform中包含private core、native providers、helpers在內11個既有函式body與R31bundle逐byte一致。沿用封存auditor的純ELF／decode函式定義時先pin其SHA，沒有執行其module body。

沒有R_RISCV_RELAX或writable allocated section。8個undefined仍完全是`__tsl9_data_load/start/end`、`__tsl9_bss_start/end`、`__tsl9_vector_table`、`__tsl9_runtime_entry`、`__tsl9_rom_entry`；不存在IRQ新增的ELF依賴。但RAM中的兩個callback不屬ELF UND，**0 UND不表示它們已初始化或有效**。platform21個relocations皆來自保留的reset／clock；IRQ沒有relocation。

## 仍未關閉的gate

尚無真實vector table／entry patch／linker layout／ROM身份、低16KB與GP-slot callback初始化、IRQ routing／priority／nesting／automatic context及stack high-water證據。LLE手動frame為128B，編譯器.su對naked函式會報0，必須另外計入；callback自身與硬體額外context尚未知，不能只加128就宣稱整機stack足夠。

未建立dummy vector／main／ROM provider來強行產生final ELF或BIN，也未執行原BIN、emulation、新IRQ或硬體；沒有網路、BLE／CAN／UART／Flash。只有本工作目錄新增證據；sealed R31與產品內容不由本審查修改。
