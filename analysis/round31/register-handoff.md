# 原生 C clock 的 register handoff 修正

原1849E..18588是leaf，只改a2..a5及短暫sp。初版一般C sc_native_init→sc_run會依C ABI改動其他caller-saved暫存器；獨立審查發現這個差異。本輪已用真正naked C basic-asm shim修正，沒有只靠文字宣稱等價。

保存a0/a1/a6/a7/t0..t6/ra共12個32位暫存器，48B仍16B對齊。C core使用實際volatile MMIO後返回fresh HSE gate結果，不增加MMIO重讀。成功或失敗都恢復a2=20000、a3=40021000；fresh HSE失敗路徑a4=0/a5=1，成功switch路徑a4=a5=8，皆由原93條指令的末端狀態獨立確認。其後恢復保存的暫存器、sp及ret；s-registers/gp/tp由生成C的ABI另行核對。

Reset透過真正JAL x0 relocation至__tsl9_rom_entry，保留t0=mepc；沒有換成覆寫t0的li/jr序列。8個未定義symbols不填dummy值。新版ra保存呼叫者實際返回地址，不要求數值等於舊18478。

獨立原生物件審查另以編譯器stack-usage及實際指令核對：private core48B，SCrun／modify／read_s／write_s各32B；naked shim在.su被列0，必須手動加48B。正常同步native call chain的保守call-sum上限192B，僅限此編譯器、flags及這個封閉呼叫鏈，不是整機或IRQ保證。

此修正只支持正常同步返回的register契約。新增48B shim與C core／helper巢狀stack、MMIO時序、原生中斷／异常、whole-program stack worst-case與physical ROM ABI仍未知。原clock16B frame不等於可忽略新版堆疊增加；沒有實機啟動或OTA證據。
