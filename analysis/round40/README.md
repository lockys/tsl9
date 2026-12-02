# R40：BLE入口與排程執行層

固定 Runtime V4.1.00 SHA256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`。本輪4完整C11／C++17原生函式186指令／540B，以及原13B唯讀AD資料。R36 call8E82現在有真正本體，並接入R38的共享15槽排程；沒有只補不可達helper、dummy或跳回原BIN。[來源](../../experiments/tsl9-contract-model/src/target_ble_platform.c)／[完整規格](native-specs.json)。

| 原範圍 | 已確認效果 | 覆蓋 |
| --- | --- | --- |
| 8E82..8FE6 | 完整frame48、6directcalls及19個fresh ROM JALR、7個PCpairs、GP/task／stack欄位次序 | 117指令／356B |
| 9058..908E | scheduler pointer與opaque40048 a2=180，40080 callback8FF8，低8位回傳SB GP+174 | 19指令／54B |
| 8FF8..9058 | 第1個低15位event消費、slot callback/context/mode、先清再call與low16 return，含RET後tail | 38指令／96B |
| 85C0..85E2 | SP32、incoming a0低8位SB SP+15，再param773、length operand1／pointer傳ROM400174 | 12指令／34B |
| 19A84..19A91 | 原13B資料0201060302f0ff050954534c39，真正private const13／readonly object | 13B |

[BLE init獨立審查](independent-ble-init/contract.md)與[runner獨立審查](independent-scheduler-runtime/README.md)分scope深查，各自fresh raw／canonical／r2，沒有以metadata替代邏輯審查。原GP來源沿既有固定BIN證據，不推斷實體ROM或SDK版本。

Main保留6directcalls：19736／1986A／12388／173BC顯式unknown，9058及85C0實際defined。其中8EAE為2B C.JAL，其餘5個4B JAL。19736下游身分鏈、935C下游及保護dispatch不分析。87C4與85E2僅候選callback位址，不是本體直接call，也未讀它們的body。

10個HI23／LO24 pairs全部另驗原target、寄存器、role、defined/UND與LO anchor。Main7個：8E9C→2000B18C（__ble_state UND）；8ED0/8F5A/8F6C→87C4（opaque code-address）；8EF6→實際const19A84；8F94→19A94（__ble_service_callbacks UND，範圍未知）；8FCA→85E2（opaque code-address）。其餘3個為init的scheduler_slots／真8FF8與runner的同scheduler_slots。R38producer兩pairs與這裡兩data pair原target皆2000BE08，同15×12B槽區終點BEBC；新配置／alias／lifetime仍未證。

19A94只是opaque pointer；a1=4／a2=16是ROM caller operands，不能把16猜成表長度或把相鄰常數當callback。未複製該表。13B AD則是固定原始bytes與length operand13對照；只證明資料一致，不證明ROM讀取契約或實際廣播。單元非執行allocated data合計只13B；全平台readonly data相較前輪增加13B，沒有猜測表／RAM allocation。

Main的19個ROM JALR與wrapper的一個皆保留fresh table讀取。GP+165在8FA8重新LBU，不能用較早ROM返回snapshot。SP+12為U16=6，SP+14先SH1000，8F3C僅SB zero到SP+14，SP+15仍03；不改成SH0。773 wrapper另有自己的SP+15 byte。Main最後與773都保留ROM full scalar a0，taskbyte store不改寫return。

Runner只掃原a1 bits0..14，無bit回0（包括bit15-only）。第1個setbit即處理並return原mask XOR bit再low16；NULLcallback不讀mode/context，仍consume。非NULL先LBU mode／LW context到a0，mode0依序SW callback0、SW context0，再JALR先載原a3；callback可重新登記，不作post-call清理。callback返回值會被mask計算覆蓋。init第二ROM呼叫只重設a0=8FF8，不能假定a1/a2在先前opaque call後仍0／180；restore RA/S0→SB GP174→SP+16次序原樣，a0本身不mask。

真正RED兩語各4body mismatch、actualexit1，const13B仍正確；保留[來源](red-snapshot/src/target_ble_platform.c)與[C](red-c.json)／[C++](red-cpp.json)。GREENunit各3468B SHA256 `990393cb672619c3f5e8731a299643beb878762f523ccf35884f1c8fe7aaccbc`，1public／9UND／26reloc；4body非relocation bytes完全相同，6flow＋10pairs分別證目標。AD另證STT_OBJECT、size13、allocated readonly、原bytes與零data reloc。

十一物件platform C／C++30860／30980B，22public／33UND／218reloc、無writable allocated section；舊110函式literal、328B向量與62target map另證保存。33UND=12layout/data＋19directcallee＋2候選callback地址，入口展開使依賴顯式，不是剩餘工作量。214 body checks是兩語各4unit＋103platform，4份readonly檢查另列；較前輪不同unit scope，不是全BIN覆蓋率。[staging](verification-staging.json)／[目的地](destination-verification.json)保留實測。

__ble_state原pointer2000B18C、ROM長度operand2124；參數單位／覆蓋及新配置未知。scheduler operand180也不單憑名字假定ROM fill ABI。原MCU／ROM／IRQ／stack、所有服務／callback、initialized data、final link／compressed-call placement及OTA仍待證，詳見[原機條件](native-target-status.md)。來源不是原機V4.1.60 dump；沒有target執行／模擬、網路、廣播或任何硬體／Flash操作。
