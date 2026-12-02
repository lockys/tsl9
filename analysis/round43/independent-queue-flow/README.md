# R43 queue／lookup flow 獨立靜態審查

本目錄只深入五個完整函式；raw、canonical、fresh r2逐指令相符。證據：[static-evidence.json](static-evidence.json)、[重現程式](audit_static.py)。固定Runtime SHA256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`；canonical SHA256 `82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8`。

| 角色（僅方便閱讀） | 起點–終點（不含） | bytes | 指令 |
|---|---|---:|---:|
| event | 0x174cc–0x17650 | 388 | 135 |
| enqueue | 0x17650–0x176cc | 124 | 43 |
| construct | 0x176cc–0x1771c | 80 | 29 |
| mutate | 0x1771c–0x1775e | 66 | 22 |
| indexed_producer | 0x1775e–0x177d0 | 114 | 44 |

共5本體、273指令、772B；11對PC相對地址（7I／4S），6個直接呼叫或tail跳轉。0x17548第一次RET之後到0x17650、0x177B6 RET之後到0x177D0皆仍包含本函式的分支與backedge，沒有截掉。

## 已確認行為

0x174CC以原始32位a1的bit0優先於bit1。event1讀queue count，非零時用原始byte讀index形成queue+3+7*index，呼叫既有0x1730E：a0=0xB562、a1=21、a2=0、a4=7、a5=實際peer 0x1743A地址。只有回0才fresh讀index更新(+1)&15，再fresh讀count減1並SB；佇列空或TX拒絕仍回原raw eventmask XOR1，沒有AND16。未命中兩bit則回0。

queue原始base為0x2000C8A8；直接觀察的offset僅0/1/2，記錄指標算式為base+3+7*raw byte index。沒有推定新配置、struct、容量或前置clamp。0x17650 enqueue先將count byte存s1，接著又fresh讀count判unsigned<=15。copy provider之後fresh讀write index，再(+1)&15，fresh讀count再SB增1。是否還原frame後帶a0=255 tail跳0x1743A，由最初保存的count s1==0決定，不能改成copy後count。跳過copy／copy後的a0都不是固定boolean success。

0x174CC event2先fresh讀GP104來源指標，按GP376原始byte索引*7，交給fresh ROM0x4004C copy7到SP+8。provider之後重新讀GP376；符合非零及SP+9低兩位以外全0時，先SB0 GP376，再重新讀ROM指標及GP104，copy第一筆7B。不能把這些指標／index讀取提升或合併。

lookup地址pair 0x1760E/0x17612算回0x1A76C，但沒有讀其內容或猜表長。先用GP370原始LBU值*4做LW，才執行cursor+1的signed REM7及SB更新，不能提前mod7。實際REM編碼保留；當前LBU+1輸入為1..256，這不授權把opcode改成REMU。表word低16位替換SP+8 word的高16位；表word右移16之後只SB到SP+12，不能改成SH或覆寫SP+13/14。

所有event2分支最後都把SP+8借給opaque C612（僅callsite 0x175B8，沒有進本體），然後回原raw eventmask XOR2。type1使用GP369 raw byte XOR1，沒有先正規化成boolean，依結果決定halfword OR；以saved entry a0原32位task參數與event2交ROM0x40058。type2先更新lookup cursor再LW原stack word、排程，詳細a0/a1/a2及fresh讀順序在證據中。

0x176CC只要求ROM0x40048對SP+8、len7清理，再逐word／halfword／byte修改，JAL enqueue時stack仍存活。0x1771C無條件修改record word與第6 byte；raw mode0即RET，mode2跳過halfword OR後tail enqueue，其他非零mode先OR halfword再tail enqueue。0x1775E先unsigned檢查原a1<=35；raw a0==0時從fresh GP100指標copy7到stack並依記錄bit更新GP367/368，再enqueue。a0非零則存GP376並fresh呼ROM0x40058；沒有觀測排程成功。

## 部分初始化與未知邊界

本機R9官方SDK候選宣告memcpy／memset的a2為byte長度；這是條件header證據，不能假定實體resident ROM相同。若遵循此候選語意，copy7只初始化SP+8..14。0x175EA/0x17640與0x17794/0x177A2的LW SP+12實際包含SP+15：它位於已配置frame內，但沒有由本體初始化。後續取bits18..22或bit23會遮掉SP+15，不代表可以移除原word read或改成完整zero-init。也沒有宣稱讀出SP+15實值或發生frame外存取。

C612的參數原型、最大消費長度、同步／retention都未知；借入的stack pointer不能推導出只讀7B或可保留。來源指標安裝、record／lookup範圍、原始queue/index不變式、provider是否修改共享狀態、callback重入、ROM／MCU、RF執行、GP／RAM／stack／IRQ／最終BIN與OTA仍未驗證。沒有bounds repair、dummy callee、猜測配置或網路／target執行／模擬／硬體操作。

獨立native RED/GREEN及十四物件平台已通過，見 [verification.md](verification.md)。完整unit11本體／434指令／1222B；本scope五本體273指令／772B。六個peer init/scheduler函式只做完整unit metadata／bytes／binding核對，不接管其深入語意。另以 [selected-opcodes.json](selected-opcodes.json) 記錄signed REM的raw位元欄位及SP15不影響選取結果的遮罩；沒有執行原碼或取得實際stack內容。

