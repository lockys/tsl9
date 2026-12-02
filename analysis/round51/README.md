# R51：reset 記憶體契約與 C790 重複引用修正

本輪補上原機啟動所需的記憶體依據，並修正一項原生連結引用。沒有新增原生函式；21物件執行層仍是ET_REL，沒有可燒錄BIN。

[離線C/C++解析器](../../experiments/tsl9-contract-model/src/runtime_memory_layout.c)、[介面](../../experiments/tsl9-contract-model/src/runtime_memory_layout.h)、[測試](../../experiments/tsl9-contract-model/tests/test_runtime_memory_layout.c)、[host verifier](../../experiments/tsl9-contract-model/verify-runtime-memory-layout.ps1)、[原生bridge](../../experiments/tsl9-contract-model/src/target_bridge_frame.c)。

## 原始reset的靜態證據

| 觀察 | Runtime183FE..18492 | BOOT2BD8..2C6C |
| --- | --- | --- |
| 完整範圍 | 40指令／148B | 40指令／148B |
| GP／SP | 20004000／20010000 | 同左 |
| copy source | [1A7E0,1A868) | [3E90,3EF8) |
| copy destination | [20004000,20004088)，136B／34words | [20004000,20004068)，104B／26words |
| BSS | [20004088,2000C950)，35016B／8754words | [20004068,200099A0)，22840B／5710words |
| vector及mtvec | 8038、8038 OR3 | 1038、1038 OR3 |
| clock／MEPC | 1849E／8FE6 | 2C78／1A52 |
| ROM JALx0 | 40000 | 40000 |
| BSSend到SP數值差 | 14000B | 26208B |

[fresh Runtime](fresh-reset-runtime.json)、[fresh BOOT](fresh-reset-boot.json)、[解碼結果](observed-reset-layouts.json)。兩個word loops均先做unsigned端點比較；LW/SW及+4步長、兩MRET和末尾self-loop都保存。效果以有效實體記憶體、provider及無fault正常完成為前提，沒有執行原reset或模擬CPU。CSR BC0=31、804=3、mstatus OR1888只作指令事實，不推斷核心型號或中斷硬體相容性。vector low bits的vendor含義仍未知。

原始data bounds與替代程式最終section配置是不同義務：未讀初始化data內容、未產生自動linker binding、未假定所有UND都有已驗證配置。數值stack gap不是實際可用stack或巢狀IRQ證明。來源仍server V4.1.00，非原機V4.1.60 dump；Runtime／BOOT／canonical完整身份保持原值。

## 所有layout/data引用與數值同址

[origin來源](origin-provenance.json)、[範圍ledger](origin-range-ledger.json)。37個歷史引用名稱從既有native oracle pairs的target−addend推導，無衝突；另6個reset layout欄位，覆蓋原43個layout/data UND。34個RAM名稱共33個唯一原地址，起址都在Runtime BSS、都不在BOOT初始化RAM範圍；沒有把1-byte起址核對當完整allocation大小證明。三個Flash引用（BLE callbacks、RF lookup、opaque default）只保留地址，不讀／hash其內容。

新發現：R50 bridge82E8/82EC引用2000C790，與R39 config14A5E/14A62的既有__tsl9_config_records原地址相同。本輪把bridge的AUIPC HI23引用改至既有符號，LO24仍綁本函式AUIPC anchor、addend0。未新增RAM物件或strong alias，也未宣稱兩個C struct／生命週期已證明同一。原先獨立配置兩個名稱可能造成錯誤，現在從引用層消除此重複。

C91C+52恰等Runtime BSS右端C950；C790的已知10B selector存取窗口、BFB0的20B清除窗口都位於Runtime BSS。GP384=20004180落在兩個BSS；RAM20000004／20000008不在這兩段reset的copy/zero範圍，因此callback安裝來源仍是獨立未知，不能由zero UND或reset存在推論有效。

## C/C++離線工具及原生核對

Host recognizer只辨識宣告的148B reset形狀，驗證固定寄存器／迴圈／CSR等bits，靜態解AUIPC/ADDI與JAL。地址與有號立即數以uint32模運算處理；支援區段、跨界、空範圍及wrap分類。它不是一般反組譯器、CPU emulator、原機測試或韌體函式。固定file SHA由verifier先後核對；C測試只讀兩段reset code，不讀data payload。

兩語host各262checks/0fail，包含實際兩profile、常數／邊界／錯誤opcode與register／truncated／endpoint mismatch／overflow及37origins。真正RED stub各exit1、104fails，保存於host-red-*與host-red-snapshot。初始測試comment把endpoint mismatch誤稱alignment，已只修comment並保留舊測試snapshot；不改實際case或放寬parser。

Native alias RED使用舊C790名稱、期望新綁定，實際exit1且只有82C8的symbol proof失敗，8CFA仍通過；見alias-red-*／alias-red-snapshot。GREEN兩語unit1968B／SHA be85b94b579602a1c3c8ad225ffeccfc0c3eb1e446a7c2f667957ffae220c5d1，1public／2UND／5reloc。2函式165指令／470B與原始raw保持；沒有把參照修正說成新增功能。

21object platform C75992B／SHA2b764a6b71d31a68d5df59d5d449fb01afc8731b752a114b9542f36b09a61bd4；C++76112B／SHAab45d05e101d23e8c8efb377ee209619c9fc88189d35bbecdaa2c93db5d635bc。41public＋15hidden／54UND／615reloc，229physical／244FUNC名稱。全部原body、15hidden aliases、353B RO、82vector slots／62pointer reloc／IRQ與MEPC保持；21oldraw中20SHA相同，只有bridge符號容器變更。

[staging](verification-staging.json)、[父方核對](parent-staged-native-audit.json)、[目的地驗證](destination-verification.json)、[Runtime／origin獨立複核](independent-runtime-memory/final-audit.json)、[BOOT／parser獨立複核](independent-boot-memory/final-audit.json)。原生440bodychecks與host524checks分開計，不當整BIN完成率。[unit freeze](native-freeze-unit.json)／[platform freeze](native-freeze-platform.json)。父方最初審計仍用前輪227舊body數，已只修checker為實際229，不改來源／oracle／mask。

## 尚待證明

54UND＝42layout/data＋3directcallee（14AF8、935C、19736）＋9callback位址引用。[原機條件](native-target-status.md)仍包括physical MCU／PCB／ROM／RAM、data內容與最終section放置、callback／GP／stack／IRQ ABI、完整功能、V4.1.60差異、final ELF／短分支、image metadata／checksum／BOOT相容性及授權實體BLE OTA／啟動。完整替代或混合原下層未決；未擅自選擇。原始bounds是證據，尚未成為實際可刷layout。沒有target執行／模擬、網路或硬體動作；goal保持active，R23..R50封存完整保留。
