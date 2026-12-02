# R68：C/C++ 原生初始化檢查

本輪將啟動鏈既有9E2C呼叫的935C，以及必要直接callee 9312／9298／926E重建為C11／C++17原生函式。目標仍是原硬體可啟動、相容原藍牙OTA的BIN；目前未達成。固定輸入是伺服器V4.1.00，不是實機截圖V4.1.60。

已完成的[範圍准入](scope-admission.md)、[直接callee准入](additional-code-admission.md)與[讀取／轉換鏈准入](check-chain-code-admission.md)限於以下可執行程式；92D0..9312的66B gap未讀、未填。沒有讀取識別／授權／初始化資料內容、ROM內容或其他新增函式。

| 原位址 | bytes / 指令 | 已確認行為 |
|---|---|---|
| [935C..9388](init-entry-code.json) | 44 /17 | 讀9D9E的a0/a1，LHU保存第一word上半欄位；呼叫9312後，以zeroextended保存s0與完整32bit回值相減，再SEQZ、SB到GP+175 |
| [9312..935C](init-value-code.json) | 74 /31 | 32B frame，呼叫9298後依序讀SP+0..11，迴圈及每次三次926E呼叫完全保留 |
| [9298..92D0](identifier-code.json) | 56 /22 | 兩次重新LW ROM4004C pointer，raw參數1FFFF7EC／8與1FFFF7E8／6；第二次為恢復frame後的JR t1 tail |
| [926E..9298](transform-code.json) | 42 /17 | 原移位／XOR／signed16條件／8輪轉換，保留全32bit入參與a1/a3/a4/a5副作用 |

fresh r2、保留canonical與216B原始code逐條一致，共87指令。935C不能將右側截成16bit、跳過比較或固定寫成功；保留快照需要9312的原callee-saved行為，已由完整機器碼核對。GP+175與caller清除的GP+177是不同位元組。

ROM4004C的provider、參數單位及實體ABI仍未知。8與6僅是暫存器參數，不宣稱已複製14B、12B frame已初始化或等同memcpy；保留原未檢查回值的行為。沒有主機啟用碼生成器，也沒有將截圖UID／VIN套入運算。

新增 [target_init_check.c](../../experiments/tsl9-contract-model/src/target_init_check.c)／[header](../../experiments/tsl9-contract-model/src/target_init_check.h) 與[原生verifier](../../experiments/tsl9-contract-model/verify-target-init-check-native.ps1)，C/C++檔使用RV32/RVC naked basic inline assembly保存原指令和暫存器效果。這是可編譯原生重建，並非完整高階C原始碼。六個symbolic call保留一個4B JAL17、五個2B C.JAL45，沒有AUIPC pair。私有符號使用明確asm label，解決C++ internal linkage名稱差異。

9D9E仍共用既有34B私有本體：只在config source完整R67前綴17664B之後追加273B strong hidden alias，沒有複製或改寫本體。9E2C既有4B JAL@9E5C現有已定義935C目標；caller機器碼與檢查不變。舊53 frozen來源仍是47 whole＋6 exact prefixes，另證明完整R67 config前綴保留。

| 本輪驗證 | 結果 | 範圍 |
|---|---|---|
| [RED C](native-red-c.json)／[RED C++](native-red-cpp.json) | 四個RET dummy確實被同一oracle拒絕 | 未執行target |
| [unit C](native-green-c.json)／[unit C++](native-green-cpp.json) | 同SHA，1984B ET_REL；四函式／六reloc／一個config alias UND | 216B非重定位欄位與所有call欄位一致 |
| [platform C](platform-c.json)／[platform C++](platform-cpp.json) | 同SHA，140640B ET_REL | 34components、283physical、327FUNC names、69public、44hidden |
| [layout C](layout-green-c.json)／[layout C++](layout-green-cpp.json) | 同SHA，135424B ET_REL | 289 input／286 output ALLOC；reset仍148B、無合成padding |
| [host C](host-c.json)／[host C++](host-cpp.json) | 每語2540checks／0failure | frozen fixture未變；82 native／91 input guards |
| [原生獨立父審](native-parent-audit.json) | 574 primary body checks、566 layout保存核對 | 舊279physical／322名稱／1441B RO保留，32舊component raw SHA不變 |
| [嚴格final link](strict-final-link-gate.json) | 219個真UND全數致命拒絕 | 沒有executable／BIN，未使用忽略未解選項 |

C++首輪GREEN曾出現mangled static名稱，單元oracle拒絕；加extern C後仍有額外符號，第二次亦拒絕，兩份失敗回執完整保留。最後以明確asm label修正來源，C與C++皆用未改動oracle通過；不將失敗回執覆蓋或計為成功。整合時也修正verifier的舊1818計數為實際1824，未放寬重定位內容檢查。

既有設定儲存單元驗證器只同步更新alias契約：五個增加為六個，新增34B共用讀取入口的section／value／size／visibility檢查；原本體與其他驗證條件不變。[C](config-storage-green-c.json)及[C++](config-storage-green-cpp.json)兩份補驗證均通過。最終目的目錄也另外實際跑兩份，不重複編譯來源守衛未變的其他八份原生／模型結果；完整性則在新manifest產生後重新執行，舊回執完整保留。

兩項獨立封存：[指令與契約](independent-init-check-contract/README.md)、[caller與alias／prefix](independent-init-check-linkage/README.md)，各六檔。它們證明靜態契約，不是硬體或OTA成功。

`ld.lld -r`的ADDR assertions通過仍會序列化sh_addr=0，因此已知原位址只是link plan；沒有最終VMA／LMA或完整可執行映像。219個未解符號含程式／資料／配置義務，不能叫做219個未完成函式，也不能換算進度百分比。MCU／PCB、resident ROM／ABI、RAM0/4/8、GP來源、stack／IRQ與原OTA驗證均待補證。

[目的目錄驗證](destination-verification.json)的十一個實際作業全部通過，包含兩份設定儲存單元補驗證；原八份producer的全部來源守衛再次核對未變，新manifest另重新執行完整性驗證。[目的目錄原生父審](native-destination-audit.json)再次核對574 body／566 layout保存檢查。最終386檔產品manifest SHA256為 `0e93499f6914548845ea72c443f6161003236d0e7ffa97170add6a0911e354ad`，實際驗證SHA256為 `0ba4e3341d29db45ee8999bdb120f44bba2dcebf8cc1534b02e5748b853e5058`。13份前版備份、45個舊sealed package（4889 members／90 identities）及三個R64導航檔保持不變。全程無網路、真實BLE／CAN／UART／SPI／Flash，未執行或模擬原始／重建target。

[原機映像狀態](native-target-status.md)。
