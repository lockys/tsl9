# R43：RF queue 與共享排程 C／C++ 原生重建

完成十一個完整本體，共434條指令／1222B；新增target_rf_queue.c/.h與unit verifier，接到十四物件RV32執行層。這是ET_REL靜態重建，尚無可啟動或可由藍牙OTA燒入原硬體的BIN。

## 來源與範圍

[程式](../../experiments/tsl9-contract-model/src/target_rf_queue.c)、[介面](../../experiments/tsl9-contract-model/src/target_rf_queue.h)、[單元驗證](../../experiments/tsl9-contract-model/verify-target-rf-queue-native.ps1)、[native-specs](native-specs.json)。

| 原始範圍（右端不含） | 角色 | 指令／bytes |
| --- | --- | --- |
| 908E..9102 | scheduler cancel | 45／116 |
| 1743A..17474 | completion callback | 22／58 |
| 17474..174CC | handshake／retry producer | 30／88 |
| 174CC..17650 | queue task callback | 135／388 |
| 17650..176CC | enqueue | 43／124 |
| 176CC..1771C | empty-frame helper | 29／80 |
| 1771C..1775E | frame modifier | 22／66 |
| 1775E..177D0 | selection／event producer | 44／114 |
| 17966..17998 | handshake start | 17／50 |
| 17998..179CA | enable／periodic helper | 17／50 |
| 179CA..17A22 | queue initializer | 30／88 |

已解析原922E初始化的926A tail JAL x0→179CA，以及17498／17514→原生1730E。更正R42文字：producer上游函式起點17474、callsite17498，原先17496記載不正確；舊封存沒有改寫。177D0..17966其他上游不屬本輪，不能宣稱全部RF功能閉合。

## 已確認的指令契約

- 908E逐槽比對callback word+4，只取消第一個相符槽；slot+0保持，+4/+8清零。非空slot+8先經fresh ROM40068呼叫，之後clear，再tail ROM4005C。match路徑返回值取決於尾呼叫，不能一律固定1；no-match才明確返回1。
- 17474以SH初始化SP12..13，a4=2、a3=SP12、a2=15呼叫1730E。R42的1730E在17324執行a2←a4，17352令a1←a3，17382呼叫ROM4004C；所以caller copy operand為2，a2原15是flags，不是15B payload。未加入buffer補零或clamp。
- 17474的counter以低byte回繞，255→0後仍符合<=4分支而排程。1743A及17966保留fresh GP-byte讀取；17966兩條return路徑都重新讀GP+378，不用舊cached值替代。
- 174CC優先處理event bit1，返回raw32 eventmask XOR1；queue為空或transmit拒絕也走相同return；event bit2在另一條路徑。沒有先將eventmask截16-bit。
- 17650保存入口舊count到s1，再fresh讀count做<=15 gate。copy後fresh讀index、加1&15，再fresh讀count加1並SB。最後是否tail1743A(a0=255)由入口舊count==0決定，不由copy後count決定。
- 1760E以原GP+370的raw LBU值乘4先讀lookup，之後才以原signed REM7更新index。沒有提前mod7、推定表長或補index guard。
- 174CC／1775E向ROM4004C的copy operand為7。後續LW SP12涵蓋frame內SP15，該byte未由本體初始化；取bits18..22或23時不消費SP15的bits24..31。這不是frame外讀，也不代表任意原stack值已知；保留原word讀取與遮罩。
- 1775E以unsigned a1<=35 gate，再依raw a0分支使用GP+100 record pointer或設定GP+376／ROM事件。179CA保留兩次獨立的ROM40048 zero-fill operand（GP+376長3、queue長115）、fresh callback register、取消及尾呼叫順序，未合併或宣稱ROM實際效果。
- C612僅保留不透明native callee；沒有用可攜模型或dummy補成成功。

以上是原指令、caller operand與資料流事實。留存SDK可條件性說明ROM4004C等宣告；未把其ABI或byte單位綁定為原機resident ROM實證。排程／radio／callback實際效果與生命週期仍未確認。

## 重定位、共享程式與記憶體

21組PC pairs為17 I-format／4 S-format，連同16條4B JAL edges共58 reloc；逐一核對原目標、rd、opcode/register bits、HI/LO型別、signed immediate、addend及實際LO anchor。函式引用自身位址174BA／174BE時，組譯器原先提前解出local delta而省略兩relocs；[診斷](self-reference-diagnostic.json)保留失敗結果。現以明確標準HI20／LO12_I .reloc保存真symbolic pair，沒有放寬位元或目標oracle。

既有[9102程式](../../experiments/tsl9-contract-model/src/target_scheduler_gpio.c)只新增一個strong GLOBAL/HIDDEN STT_FUNC alias：tsl9_internal_scheduler_register_9102→tsl9_sgpio_register_9102，同section/value/size=300B，沒有重複code。舊本體的PC pairs／calls以原bytes、mask與目標驗證，不能直接把relocated bytes與原absolute encoding比較。

新queue原基址2000C8A8、addends0/1/2及lookup原1A76C都維持UND；共享scheduler slots仍為既有2000BE08符號。不建立猜測struct、RAM配置或lookup表長，也沒有新增allocated RAM／ROdata。39UND=18layout/data＋16directcallee＋5候選callback-address refs；閉合179CA同時展開C612及兩個data依賴，UND數不能當剩餘功能數。

## 實際驗證

[staging](verification-staging.json)、[目的地驗證](destination-verification.json)、[init/scheduler獨立審查](independent-queue-init/final-audit.json)、[queue/flow獨立審查](independent-queue-flow/final-audit.json)。

- 新unit真RED兩語exit1、各十一個body mismatch；GREEN兩語6364B SHA256 7ff397bc6b8d9effffcb900f4d32410ae3b9ebbdae20be92b3bd23311259719b，全十一body通過，2public／6UND／58reloc。
- 共享alias另有兩語真RED（七舊body全相等、僅alias缺少）及GREEN；unit兩語3112B SHA256 c8926daad924cc0bfe6a1052f95d8768990d4a99c945a4830a1a00be29ea6a60。十四個舊body checks是額外alias驗證。
- 十四物件platform C45560B SHA256 486d58d7b59d5096b00f7f6f53fc4f46d3a6b36ef1f0e627d390686123d09051；C++45680B SHA256 14a879bb5e2cc458c5f1b07ee6e5e213d71ad8021fe0b50f31d4df00dcd8e242。28public＋3hidden／39UND／367reloc。
- 舊135physical／137FUNCnames及全部原alias本體保存；新增十一個physical及一個same-body alias，總146physical／149FUNCnames。十三個舊rawobject中十二SHA相同，scheduler只有alias造成容器hash變化；原七個實際本體另證不變。原vector82word／62refs、MEPC與全部353B allocated readonly data保存。
- staging四組主native、目的地五組（含integrity）各核對292個body checks與兩個AD資料checks；另有上列十四alias checks。這些是本輪cohort，不能加總成整個BIN覆蓋率。

固定Runtime76800B SHA256 32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc；BOOT12288B SHA256 650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb。GREEN queue C source SHA256 3a51742669cc7211302697e0629c3da6f08ea278f8d54dcdbbf41c04ebad3dca。原輸入不變，產品覆寫檔保留八份備份，歷次封存不改。

[原機必要條件](native-target-status.md)仍缺實體MCU／PCB、ROM／RAM／IRQ／stack ABI、最終link／layout、V4.1.60差異與BLE OTA。僅本機編譯與靜態分析，沒有原或重建target執行／模擬、網路、敏感身分資料、BLE／CAN／UART／Flash或硬體操作。
