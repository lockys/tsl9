# R33：向量表／image entry／platform獨立原生審查

獨立C11／C++17編譯確認真正的82-word readonly C向量表、image entry JAL與原始default handlers。四元件platform保留前輪13個函式body，五個未重建handler仍是明確undefined。沒有產生final image或可燒錄BIN。

[最終證據](final-evidence.json)包含精確來源／工具／object SHA、每slot relocation與primitive body檢查；[auditor](audit.py)獨立解析ELF，不執行target。[RED快照](red-baseline-manifest.json)與[GREEN快照](green-baseline-manifest.json)均為精確native copy，包含當時來源／必要header／兩個主verifier。[compiled RED](stub-red.json)保留真實編譯的失敗基線。

## 原始資料與RED／GREEN

固定Runtime SHA同前輪。直接讀raw8038..8180的328B，LE32共82個words：20個0、62個非零指標。只把這段當observed block，沒有推定實體IRQ總數或後12個零的reserved語意。

對非零目標分類：52個不同的2B `C.J 0` self-loop，一個4B `mret`（1848C），一個image entry，BB與LLE兩個已重建IRQ，五個未重建handler共六次引用（8440兩次）。完整table words與raw SHA在evidence；不是依來源註解決定預期內容。

fresh r2唯讀核對8000 image entry及53個default targets，共54條原始指令：entry是4B JAL x0到183FE，52個loop每個2B且jump恰好自己，一個4B mret。未解碼13E6A或13EFC／13F00。

凍結RED把52個loop都錯寫成4B mret。兩語言皆**實際編譯成功**，unit10648B，表／image JAL／符號合約均通過，但每語言52個primitive byte checks失敗，共104。GREEN換成真實self-loop後，每語言53個primitive body檢查全過，unit10544B。不是把編譯失敗當預期RED，也未放寬期待值。

## 真實表與primitive pointers

`__tsl9_vector_table`是真正STT_OBJECT／328B，section flags2（ALLOC、不可WRITE／EXEC），alignment4。尚未relocate的328B全為零，沒有把舊image absolute addresses硬塞進新版table。

每個原始0 slot要求literal0且沒有relocation。每個原始非零slot要求恰好一個R_RISCV_32，並逐項核對symbol section／value＋addend落到真正具名C函式；支援assembler使用section-symbol＋addend，而不錯誤要求所有local pointer都保留name relocation。未重建的五個目標則必須是具名undefined，不能暗換成loop或empty handler。

53個default函式各有獨立executable section／local STT_FUNC，stable asm名稱在C++也不被mangle：52個size2且bytes01a0，一個size4且bytes73002030。這些只是原先的default行為，不是對未重建功能的fallback。

`tsl9_image_entry`是真正4B JAL x0，opcode／rd由raw instruction驗證；唯一R_RISCV_JAL relocation指向tsl9_reset_entry、addend0。entry到reset的最終距離、執行位址及Flash入口尚未連結證明。它不是movabs／間接跳轉或C wrapper prologue。

## 原生產物及前輪保存

| 檢查 | C11 | C++17 |
|---|---:|---:|
| vector unit（單object經-r） | 10544 bytes | 10544 bytes |
| unit defined exports／UND／relocations | 2／8／63 | 2／8／63 |
| 四元件platform ET_REL | 13916 bytes | 14036 bytes |
| platform defined exports／UND／relocations | 8／12／84 | 8／12／84 |
| prior R32函式body逐byte保存 | 13 | 13 |

unit兩語言同SHA `ed22e875f2b43fff0f9a5ce651228e174c9650a12b74723b0300c5f4755a7f35`。platform C SHA `e20aa10f4296cbef7f6e6cf5818fca43e5ed114b392cc861b055a12e8ca90409`；C++ SHA `a90c727aabeeda1f071634309307ac8a36ec1c93dd640c2f6fdda9420bbfc2b7`，均與主stage產物相同。

unit只export真正function image entry與真正object vector table；UND為reset、BB、LLE及五個unported。platform把reset／BB／LLE接到已編譯元件，並解決前輪的vector_table linker symbol；留下7個layout／runtime／ROM義務加5個unported，共12。

前輪startup_clock、target_reset、target_irq三個raw object SHA與R32完全相同；包含private helpers、clock shim、reset及BB／LLE在內13個函式body在新platform中逐byte保存。BB12B與LLE134B另直接對原BIN確認。沒有R_RISCV_RELAX或writable allocated section。

## 主verifier的證據範圍

凍結的兩個主verifier確實檢查table extent／zero slots／R_RISCV_32目標、53個不同section的原始primitive bytes及entry JAL，並保留unported undefined。獨立auditor從raw table重新導出預期目標，沒有拿主suite輸出當oracle；主產物SHA僅在獨立檢查完成後作比較。

仍須限制其結論：table是**relocation mapping吻合**，不是與舊table absolute bytes逐byte相同；image entry是正確symbolic JAL，未證明final placement／range；`original_body_equality`只可指已明列的primitive／BB／LLE body，不能延伸成整個image等價。82個observed words不等physical IRQ count。`0 writable`不代表callback RAM已初始化，`12 UND`也不涵蓋所有板級／執行期缺口。

## 仍未確認

真實linker script、image／vector位置與mtvec模式、五個unported handler、runtime entry與data／BSS layout、physical ROM及core／PFIC中斷ABI、RAM callback初始化、IRQ priority／nesting、stack及硬體操作皆未驗證。C.J0的意義僅為固定原碼self-loop；沒有測試它在真機的中斷行為。

沒有新增dummy main／vector／unported body消除缺口，也未將可重定位物件改稱final ELF／BIN。全程離線，未執行原BIN、emulation或新native code，無網路／BLE／CAN／UART／Flash／實體硬體。原產品與封存R32只讀。

最終live稽核由[final-audit.py](final-audit.py)執行，見[收據](final-readonly-audit.json)。compile時產品基線為R32／193files；主流程其後已授權更新R33／199files。稽核確認唯一變動guard為產品manifest，舊193files身份仍與prior-product備份相符，現行manifest亦匹配已通知的199files身份；沒有把這個預期交付變動誤報成native來源改動。
