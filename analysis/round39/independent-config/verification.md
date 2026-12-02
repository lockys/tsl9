# R39 獨立config wrapper原生驗證

檢查通過，沒有發現四個wrapper／record body的指令或整合阻斷錯誤。所有工作僅本機static／compile／ET_REL parsing，沒有執行原BIN、新target、ROM或Flash。

## 來源與重現

[static evidence](static-evidence.json)固定Runtime SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc、base8000、canonical SHA82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8。四個body共72條／194B，fresh r2、raw與canonical逐條一致。沒有解碼935C或其下游，也沒有讀身份內容。

[RED](red-baseline-manifest.json)與[GREEN](green-baseline-manifest.json)各3檔，[platform](platform-baseline-manifest.json)24檔，來源／副本SHA前後一致。RED每語十個body都只有4B MRET、十個失敗、0reloc，保存在[stub-red](stub-red.json)。沒有放寬oracle。

[unit auditor](audit_native.py)從固定canonical／raw建立十個body、九個direct edges及一組records PC pair；[platform auditor](audit_platform.py)再編十個物件。R33 ELF parser／primitive checker與R36 MEPC checker先驗封存SHA，只AST載入函式定義，不執行舊主流程。

工具為NDK Clang18／ld.lld，RV32IMAC+Zicsr、ILP32、freestanding、no-relax，C11／C++17。收據保留工具／source／object SHA、flags、commands與stack-usage。只做`ld.lld -r --no-relax`。

| 產物 | bytes | SHA256 |
|---|---:|---|
| unit C／C++ | 3388 | bea542091536b49b29050806740331245c0be01bfc8f1521f7451ca3e0b342a3 |
| 十物件C | 28256 | 43cd2bc8c7b638c3cafeae5c3cc3342354edab8a068166b1879ce9f61c19674d |
| 十物件C++ | 28376 | a5a61dfa80dcfd473cf53bdb0f2a762cb1eb0421edf1bf090ad2a3a9919c4e99 |

## 實際ELF證明

unit2個public definitions、2個明列UND（`__tsl9_config_records`／`tsl9_runtime_unported_935c`）、11relocs，十body171條／456B。四scope194B完整比對，只移除必須重定位的立即數，同時核對唯一reloc、type、width、rd、實際symbol section/value或明列UNKNOWN，以及records low回own HI anchor。其他byte一律不mask。

9D94／9E34／9E5A三個2B C.JAL的opcode、implicit ra、type45都保留；9E5C的4B JAL ra只解析到935C undefined symbol，未讀該body。14A5E／14A62計原2000C790，HI23指向records UND、addend0，LO24回自己的HI。SP272／32／16、read/store順序、兩個byte gates、SH0xFFFE與SB各寬度都以原byte保護。

其餘Flash controller六body262B只核對原byte／native call closure，深層controller語義由另一scope負責。這不是Flash可執行性或安全性證明；ROM4004C／40048的count units、mapping08077B00、272B frame初始化與實際source內容均不能由byte相同推得。

平台21 definitions／26UND／192relocs，無RELAX或非空SHF_ALLOC|SHF_WRITE。原init兩個R17解析到真實58B／62B STT_FUNC，沒有假body或絕對alias填洞。剩餘16個callee與10個layout/data義務明列在[platform receipt](platform-evidence.json)，其中935C仍未知。

舊100函式body及9個raw object SHA相同；MEPC仍以HI23／LO24指向實際18B Runtime entry，t0接CSRW mepc,t0。328B table、20個zero／62個pointer slot、53個default primitive及imageentry JAL均保留。

## 未完成與邊界

- ROM4004C的a2=8、ROM40048的a2=10都是raw operand，不推定byte count、copy／fill ABI或覆寫extent；record bytes0／1沒有本地post-ROM寫入，不宣稱為0。
- writer call只明設a0=08077B00／a1=SP，a2未在opaque ROM之後重設。不能把8當writer長度，不能聲稱272B source全已初始化。
- 935C／9312／9298身分鏈不展開，不提供UID／VIN、憑證或secret內容。935C前無新arg setup，不把兩條entry路徑虛構為同一known prototype。
- 原10B records在BSS內僅是identity coverage，新storage／alias／lifetime／alignment、Flash partition／mapping、residentROM與實體MCU仍未知。
- 最終C.JAL／JAL／PC-relative placement、完整stack／IRQ nesting、powerfail／錯誤處理未驗證。naked asm `.su`不能證明全stack安全。
- 沒有final可燒錄BIN、OTA、target執行／模擬、API、BLE／CAN／Flash I/O或硬體。

[最後live audit](final-audit.json)核對63個source guard、30個object SHA／fresh ELF、三份snapshot與Markdown links。static／RED／unit各自的producer before／after位於R38／224files／4df9…，platform則位於交付後R39／229files／94c790cde3b0653856f0c9fa39c810b5b2a240cae1502bbf07979ed716bffda2。首次只接受prior phase的auditor正確停止；之後僅將PRODUCT guard分成這兩個明確identity，prior對封存prior-product、current對live，並核各receipt宣告round／count／SHA，其他source／tool／artifact guard完全相同。沒有重寫producer證據或重編native。

全程離線，未解碼13EFC／13F00／13E6A排除body，未處理UID／VIN。
