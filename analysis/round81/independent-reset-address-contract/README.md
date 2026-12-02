# R81 reset address：數值與provider分開

SP的原始數值已知：18406的`AUIPC sp,0x1FFF8000`用的是18406本身的PC，1840A的ADDI為signed−1030，結果恰`20010000`。目前UND表示尚未提供native binding，不能解讀成原operand數值未知。原GP pair同理得20004000，data source1A7E0、BSS end2000C950、vector8038、runtime MEPC8FE6均可由已准入raw bits獨立重算。

可提出**address-only linker constant**方案，保留stack符號的原值20010000與真HI23／LO24、sp寄存器、寬度及LO anchor，不配置storage。這和「已證實可用的stack」不同，也不能把它當現有NOBITS物件內的合法storage alias：現有RAM容器只到C950，距10000的14000B是數值差，不能推成usable stack extent。若另行准入，應要求zero-size NOTYPE、無新allocated bytes、無dummy array／padding、physical gates仍false。這只是proposal，本包不binding、不連結。

ROM tail的數值也已知：18484的raw JAL signed displacement162684，target40000，rd=0。它不寫ra，不建立返回18488的link。數值常數不能替代該處缺失的code provider，所以本包沒有提出ROM raw-PC ABS補洞。R9／R31既有provenance加目前file-size metadata給出原Runtime[8000,1AC00)及BOOT[1000,4000)，均不含40000，也不含root[0000,1000)。不從另一型號／版本借bytes，不以空白Flash填補。

R59本機public-reference盤點只保留候選ROM少量片段，候選40000的JAL去6DD04，下一個完整code provider未落地；它也沒有和實體TSL9 resident ROM建立identity。不能用public-board／header／ROM名稱替代物理證據。本包只引用已封存provenance，未讀新BOOT／ROM／identity內容。

真正active unit是`target_reset_fidelity.c`；舊`target_reset.c`仍保留，但不是目前platform compile list中的reset。current D的`verification-r80.json`而非更舊的`verification-local.json`追溯目前兩語memory artifact。source與artifact各自guard，不能把舊source／舊proof重新命名成current。

8000 image entry的JALx0進183FE；reset沒有建立stack frame，SP只在18406／1840A被指定，reset的copy／zero stores不以sp為base。18474的4B clock JAL寫ra=18478；其後MEPC設8FE6，再以rd0跳40000。18488 MRET、1848C default MRET、18490 self-loop的bytes仍保留各自入口；與ROM tail相鄰不等於證明正常控制會落到它們，也不證ROM會mret進runtime。

`audit.py`只處理已准入canonical reset／image-entry code與current native ELF metadata，獨立解AUIPC/I和JAL/branch的raw bits及寄存器；有限integer countercases檢查PC用錯、LO未sign-extend、rd誤改、數值地址被冒充成storage/provider等錯誤。沒有r2、compiler/linker、nativeproducer或target執行，未開原BIN。檔案大小只作metadata，原carrier SHA只引用既有retained記錄，不冒稱本輪重新hash原BIN。

觀察診斷：初次old-seal格式盤點使用通用`members`欄位而遇KeyError；既有R59／R65／R51 seal schema不同，改讀實際keys／metadata，沒有將那次失敗冒稱成功，也未改舊seal。當前checker／seal的actual exit另載於final-audit。

五檔封存後停止修改；`target_ready=false`。所有physical RAM／stack／IRQ、ROM ABI／provider、root loader、final VMA/LMA與OTA gates均保留。
