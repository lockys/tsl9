# R36 獨立入口／初始化原生驗證

檢查通過；沒有發現本輪entry／init／clock移植的阻斷錯誤。所有工作只做本機static與compile／ET_REL parsing，沒有執行原BIN、新Runtime入口或任何IRQ。

## 封存與重現

[原始證據](static-evidence.json)固定Runtime SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc、base8000及canonical SHA82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8。entry8／18B、init19／64B、clock58／174B及reset memory prefix21／78B逐條raw／canonical／fresh r2相符。

[RED](red-baseline-manifest.json)、[GREEN](green-baseline-manifest.json)各3檔；[平台](platform-baseline-manifest.json)18檔精確source副本，來源／副本SHA前後確認。RED六個body均4B MRET，C／C++各六個失敗，沒有造假RED或放寬長度；[收據](stub-red.json)記錄0reloc。

[unit auditor](audit_native.py)自行從固定canonical建立actual direct call inventory，未讀external callee body；[platform auditor](audit_platform.py)使用已核對unit證據閉合其七物件連結。舊R33 ELF parser與primitive checker只AST載入函式定義，先核對封存SHA，不執行其原主流程。

工具為NDK Clang18／ld.lld，RV32IMAC+Zicsr／ILP32、freestanding、no-relax；C11／C++17。收據記錄精確compiler／linker／source／object SHA、flags、commands及stack-usage檔。只做`ld.lld -r --no-relax`。

| 產物 | bytes | SHA256 |
|---|---:|---|
| unit C／C++ | 4224 | a566f1c6ff5728bb43b167aba5e2846180f5e4af36e0be3ffdf216d0cc2f0bda |
| 七物件C | 21980 | dc6f6a5026d12e4776dc446643565bd02696be4f5b6ed860703f3a9a136fda6e |
| 七物件C++ | 22100 | 99062d9d293271192bd3d2058332bf1986acf97e0b83cc231a6f38f8407b01c1 |

## 具體證明

新六個body共668B；本獨立問題的三個body共256B。移除必須重定位的立即數後，其他所有byte皆相同，未遮罩frame、MMIO、CSR、branch、ret或fresh load。每個被遮罩site必須同時通過唯一relocation、opcode／rd／width及target symbol的實際section/value或明確external name檢查。

8FEA、9246、924C是三個2B C.JAL，funct3=001／quadrant01、implicit ra、type45；926A是4B JAL x0 tail。其餘25個4B call與tail共26個type17，連同CAN pair的type23／24為31 relocs。CAN consumer pair以原opcode計算出的0x2000C034對照`__tsl9_can_rx_slots`，low回指自己的HI instruction。未移植函式僅保留22個`tsl9_runtime_unported_<原VA>`符號，不把domain model當ABI替代。

平台14 definitions／30 UND／165 relocs，無非空SHF_ALLOC|SHF_WRITE及RELAX。reset中唯一指向`__tsl9_runtime_entry`的HI23連到實際18B STT_FUNC，LO24回指reset內同一HI anchor，AUIPC／ADDI皆t0，下一條是CSRW mepc,t0。這證明新的原生入口在部分連結中被引用，不證明MEPC實體位址、ROM handoff或開機。

原R35全部80函式body及六個raw object SHA相同；原328B unrelocated table、20個zero／62個pointer slot、53個default primitive與imageentry JAL都保持。各symbol、reloc、slot與保留函式的完整證據列在[platform receipt](platform-evidence.json)，並明列8個剩餘layout/data及22個external callee。

## 限制與未完成項目

- `.data`原136B copy與BSS原35016B zero的coverage已確認，CAN384B及Timer20B都在其內；新image的GP／RAM alias、raw data中typed pointers及新relocation尚未證明。GP+64 lookup與GP+112 word在原.data內，不代表本輪已建立新版完整初始化資料。
- 18588沒有外部call，但它讀寫真實MMIO及共享GP storage。數值32000000等是原指令常數，實體clock、MCU／ROM/PFIC及IRQ同步未知。scalar與address-range candidate已分開，未輸出其他原data words。
- initializer仍有14個未移植native callee（13 regular＋tail179CA）；其餘consumer另有8個。它們的`void(void)` declarations只為asm references提供符號，不能推定實際參數、回傳型別、ownership或caller-saved行為。
- 部分連結不檢查最後placement的C.JAL／JAL／PC-relative range，不提供final linker layout；未填dummy code/data來產生最終image。
- stack-usage對naked asm不能代表ROM、動態callback、IRQ硬體保存或nested stack上限；未執行新程式或硬體，沒有Flash／OTA可用性證明。

[最後live audit](final-audit.json)通過53個source guard、24個object SHA與fresh ELF，並核對三份snapshot及Markdown links。第一次仍期待R35時正逢產品交付、guard正確停止；隨後fresh讀取R36／214files／manifest77ebab4ba25d41f7610b8d3c821cd932447cc9b541eb82efe7a7bfeea62e048a，舊209／2e032…對照已封prior-product再重跑，其他guard完全相同。收據記錄明確current參數，不把交付階段變化當source drift。

沒有網路、安裝、API、BLE／CAN I/O、Flash或target execution／emulation；未讀13E6A body與13EFC／13F00指令。沒有以被拒絕的操作改換工具或通道。
