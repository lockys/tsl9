# R37 獨立clock divisor／watchdog原生驗證

檢查通過，沒有發現本輪兩個leaf的指令或整合阻斷錯誤。沒有執行原BIN、新native body、MMIO或實體硬體。

## 來源與重現

[static evidence](static-evidence.json)記錄固定Runtime SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc、base8000、canonical SHA82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8與r2 SHA。兩個leaf共26條／80B逐條fresh r2／raw／canonical相符。

[RED](red-baseline-manifest.json)與[GREEN](green-baseline-manifest.json)各3檔、[platform](platform-baseline-manifest.json)20檔，來源與副本SHA前後一致。RED實際C／C++編譯後各七個body都只有4B MRET、七個失敗／0reloc，保存在[stub-red](stub-red.json)；未放寬oracle。

[unit auditor](audit_native.py)從固定canonical／raw建立七個body及六個call inventory；[platform auditor](audit_platform.py)再編八個原生物件並連結。只AST載入已封存R33 ELF parser／primitive checker及R36 MEPC checker的函式定義，先檢SHA，不執行舊主流程。

NDK Clang18／ld.lld，RV32IMAC+Zicsr、ILP32、freestanding、no-relax，C11／C++17。每份JSON保留工具SHA、source SHA、精確flags／commands／object／stack-usage。只有`ld.lld -r --no-relax`，沒有final linker image。

| 產物 | bytes | SHA256 |
|---|---:|---|
| unit C／C++ | 2476 | 3936fdcb5548b0d91781c6c2a13d18df2a3407d7d6c3c89722f5f40d04b8d559 |
| 八物件C | 23548 | bc712041eccec8d24abe110eac16fd86759492d57d7d3fd1e01718479aac570e |
| 八物件C++ | 23668 | ad7644e701262c745c29ac8b8cd0b5b25ea61c36d54753ddbc03a981631ee660 |

## 實際ELF證明

unit為3個public C ABI symbols、0UND、6個R_RISCV_JAL、無可寫allocated section。七個body120條／344B；19490與9E66的全部80B精確raw相同，沒有需要遮罩的立即數或reloc。DIVU／mask／SB／MUL／SH、五個SW32及ret的順序與register效果都以此保護。

其他五個body只遮罩六個JAL立即數，同時要求唯一R17、rd=ra、4B、target實際section/value與預期private helper一致；其他byte不得改。這排除private C++ mangling或assembler先解成不保留符號的local call。深層CSR／RCC用途仍由另一問題審查，byte相同不代表量測到硬體行為。

平台17 definitions、27UND、171 relocs，沒有RELAX或非空SHF_ALLOC|SHF_WRITE。R36 init9236／923A／923E分別解析到真正STT_FUNC的144B／40B／40B，並非零值alias或dummy。三個歷史`tsl9_runtime_unported_*`名稱在本輪已是defined；剩餘19個callee僅從真正UND清單計算，另有8個layout/data義務。

原R36全部86函式body及七個raw objects與同語言先前SHA相同。MEPC的HI23／LO24仍指向實際18B Runtime entry，t0接CSRW mepc,t0；328B unrelocated table、20個zero／62個pointer slot、53個default primitive與imageentry JAL均維持。完整symbol／reloc／slot／caller證據見[platform receipt](platform-evidence.json)。

## 尚未證明

- Watchdog實體timeout、clock source、prescaler／reload semantics、enable狀態與MCU型號；不從address或key猜秒數。
- 新版GP／RAM layout、資料初始化與alias。GP380／382在原BSS內只是原reset coverage；原.data136B／BSS35016B不等於新版配置。
- 尚未移植19個callee、8個layout/data義務、ROM／callback ABI與完整開機。一般C函式宣告不能替代raw assembly的寄存器契約。
- 最終JAL／C.JAL／PC-relative placement range、完整stack／IRQ nesting；naked asm的`.su`不足以證明stack安全。
- 沒有final可燒錄BIN、OTA、實體BLE／CAN I/O或任何target執行／模擬。

[最後live audit](final-audit.json)通過58個source guard、26個object SHA與fresh ELF、三份snapshot及Markdown links。舊R36／214files／77ebab…guard對照封存prior-product，現行R37／219files／af84d871ce67a65d46b74b644aa51714a7547c8b7c1e4e93a06a2bd7cc2ada74單獨驗證，收據保存明確current參數。

首次RG source摘要有工具顯示截斷，僅用來定位，未作完整證據；完整source snapshot與raw ELF才是本報告依據。沒有網路、安裝、API、Flash或硬體，未讀13EFC／13F00／13E6A排除body。
