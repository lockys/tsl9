# R41：藍牙服務與 RTC 啟動

本輪是持續重建的進展，尚未達原機啟動或藍牙 OTA 完成。固定 Runtime V4.1.00 SHA256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`，不是使用者原機的 V4.1.60 dump。

[完整程式](../../experiments/tsl9-contract-model/src/target_ble_services.c)／[介面](../../experiments/tsl9-contract-model/src/target_ble_services.h)／[原始規格](native-specs.json)。15 個完整原生函式共 627 指令、1930B；R40 BLE 入口原來對 12388／1986A 的直接呼叫，現在連到這兩個真正本體。

| 原範圍 | 已重建內容 | 證據範圍 |
| --- | --- | --- |
| 12388..124D0 | 17 次 fresh ROM JALR、五組 PC-relative pair、三個 RAM pointer、兩個候選 callback 位址與 stack lanes | 112 指令／328B |
| 1986A..198AA | ROM task 註冊、GP+388 低位元組寫入及重新讀取、真 2B C.JAL、ROM 40058 tail | 22 指令／64B |
| 198AA..19928 | MMIO 初始化相依、四次既有 wait、真 18F1A callback、原 stack descriptor | 43 指令／126B |
| 18FEE..19418 | 完整 RTC 校正計算、有限外圈、無界 inner waits、六次穩定讀取呼叫及 RET 後兩個尾段 | 329 指令／1066B |
| 其餘十一 helper | 完整 power／clock／RTC write/read／calibration entry 相依 | 121 指令／346B |

服務初始化只重建 12388，112BE／11844 body 不展開。原三個 pointer：2000BFD0 對 caller operand24、2000BFE8 對36、2000BFC4 對12；參數單位、實際覆蓋與新配置均未證，三個符號保持 UND。雖位址相鄰也不合併成猜測 struct 或 allocation。

Stack writes 次序為 SB sp8=2 → SB sp10=3 → SW sp12=0 → SB sp9=1 → SB sp11=1。ROM40168 依序收到1039／sp12／operand4，1032、1033、1034、1037 分別對 sp8、9、10、11／operand1。36B pointer 區先三次 SB80 到0／12／24，再讀 ROM400C4 pointer，然後三次 SHFFFE 到2／14／26，最後 JALR。400C8 前先重綁 s1；兩次 task byte 都是 fresh LBU，不跨 ROM call 快取。最後 a0 保留第二次 callback 註冊的 full scalar。詳見[獨立服務契約](independent-service-init/contract.md)。

RTC 1986A 只保留196B0候選 callback 位址，不讀該 body。GP388 taskbyte 在硬體初始化後重新讀取；末端恢復 frame 後透過原 ROM pointer JR t1，保留原 a1=2000h、a2=2EE00h caller operands，不臆測 ROM ABI。

198AA 的 stack descriptor 保留原 word stores；sp12 仍為0，sp16／20／24 未初始化，不能替原程式補 zero-fill 或推斷 ROM 讀取長度／存續性。18F1A 是實際重建的90B穩定 MMIO LHU 讀取函式，PC pair 指向真本體。詳見[獨立 RTC 契約](independent-rtc-startup/README.md)與[校正分析](independent-rtc-startup/calibration-contract.json)。

18FEE 完整1066B，1940E 首 RET 後仍有19410／19414 decrement/backedge 尾段。保留 signed DIV(clock,-1800000)、DIV(clock,1800000)、DIV(clock,900000)與 wrapped arithmetic、GP112 fresh clock、LBU/LHU/SB/SH 差異，以及原 register restore 與最後 DIV／LHU／SH 的次序。1909E／191BA／192F6 的未使用 fresh LHU 也保留。校正外圈有界，bit15／counter-change inner waits 無界；沒有用 timeout、常數回傳或執行測試替代。這是指令證據，不是實體校正成功證明。

18E96 與18FC6 由[既有 board](../../experiments/tsl9-contract-model/src/target_board_init.c)／[事件程式](../../experiments/tsl9-contract-model/src/target_events.c)提供 strong STB_GLOBAL／STV_HIDDEN／STT_FUNC alias。每個 alias 與原 private 函式同 section/value/size，30／16B body 與原 BIN 相同；沒有複製程式碼或寫死新位址。四次 missing-alias RED actualexit1及四次 GREEN actualexit0，保留於[RED](shared-alias-red.json)／[GREEN](shared-alias-green.json)。兩個舊容器 hash 有意變更；其餘九個舊 raw object hash 保留，原114函式 literal 保留。

本輪真正 RED 兩語各15 body mismatch，actualexit1，保留[凍結來源](red-snapshot/src/target_ble_services.c)及[C](red-c.json)／[C++](red-cpp.json)。GREEN 單元兩語6612B SHA256 `74f90e1a5082483f65c4c86b37ffa77cc251b4b08a95b9f341edf64eee2abbc8`，2公開定義、8UND、39relocation；25個直接 edges（含三個rd0 tail、一個真2B C.JAL）、七個HI23/LO24 pair逐項證目標及原opcode／registerfields，其餘 bytes 完全一致。

十二物件 platform C36604B SHA256 `36f86f5a1fbab2e5c55bf19a85efce463a413872f8b325ecd521cd054fe08011`；C++36724B SHA256 `2189dc99c70f7cf5691ac0554ec18af399da755ed00f1b94b99c895ed24ea23f`。24公開定義、2hidden alias、37UND、257relocation；無新 RO/RAM data，原13B AD保留。37UND=15layout/data＋17directcallee＋5候選callback位址，是目前展開的依賴，不是全部剩餘工作。

[Staging](verification-staging.json)／[目的地](destination-verification.json)保存實際編譯與核對。266 body checks 描述兩語的新 unit／平台 cohort；四個 alias 單元另核對28個舊本體，原13B資料另兩次核對，均不代表全韌體覆蓋率或原機驗證。

原MCU／PCB／ROM／IRQ／stack、RAM alias與生命週期、196B0等callbacks、所有功能、final link／short-call placement、原機V4.1.60差異與OTA仍待證，詳見[原機條件](native-target-status.md)。19736／935C身分鏈、13E6A dispatcher、13EFC／13F00秘密指令及87C4／85E2 body不展開。全程離線，沒有target執行／模擬、網路、UID/VIN處理或 BLE／CAN／UART／Flash／硬體操作。
