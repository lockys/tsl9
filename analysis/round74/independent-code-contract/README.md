R74 capture-only 獨立 code contract 核對通過，`findings=[]`，`target_ready=false`。本包只讀已產生的 capture、SCOPE、27 個 direct seeds、R73 已保留 caller code 與 ELF/layout metadata。沒有重新 disassemble 原 BIN、讀原 canonical／新資料窗口，沒有編譯、連結、target 執行／模擬、網路或硬體操作。舊封存與 parent stage 未修改。

實際總和為 **66 個完整本體、3,400 bytes、1,124 指令**。`callback-proven-closure-code.json` SHA 為 `9b87024c91e94091749cff840182a0baffb8e40ee3dd7b56c813afec8ee28bbb`；其 `passed=true`、pending／stop 均空。最初 32 個本體的 partial 是 `passed=false`，1,756B／572ops、4 pending；48 個 partial 也是 `passed=false`，3,118B／1,034ops、18 pending。機器核對它們的每個舊 body rows、bytes、邊界、CFG、external edges 與 raw-scope hash 在最終 66-body capture 逐項相同；沒有重跑舊 producer。

| 獨立機器核對 | 實際結果 |
|---|---|
| CFG | 1,124 nodes／1,124 internal edges；在 returning-call 抽象下每個本體全部節點由其入口可達，所有 fallthrough 留在該本體 |
| Direct edges | 71 條：50 × 4B JAL rd1、20 × 4B JAL rd0、1 × 2B C.J rd0；future reloc 型別分別為 17、17、45 |
| PC pairs | 101 組 adjacent AUIPC＋consumer，88 I form／13 S form；每組從原 raw immediate 算出 exact uint32 target，未讀 target 內容 |
| 其他 | 4 個 indirect calls、100 次 ANDI／ORI／XORI mask observations、37 項 GP direct-memory／address-only observations |
| Incoming seeds | 27 個 entry、45 個 R17/R45 incoming sites，精確對回 R73 ELF 的真 UND symbol＋addend metadata |
| Closure | 71 條 direct targets 全由 R73 已保留 FUNC 定義或本次 admitted code 覆蓋；不代表間接／資料／硬體 provider 閉合 |

`evidence.json` 保存每個函式範圍、row count、raw hash、CFG 數量與 outgoing edges；另保存每組 pair 的原 target、HI/LO form、own-HI anchor 義務、100 個 mask immediate、37 個 GP observation、seed JSON 與 R73 ELF 的一致性。指令 bytes 欄位的尺寸、RV32/RVC length、所使用 opcode 類別、控制轉移立即數、直接 memory 寬度／base／offset，以及 mask immediate 由本包 raw decoder 核對。fresh-r2/canonical 的全 opcode 相等是 capture 中保留的 producer 證據，本次沒有另行重跑 decoder；本次獨立核對的範圍已在欄位中區分。

9E8E 的精確本體是 `SB zero,183(gp)`（9E8E，4B）及 `RET`（9E92，2B），沒有 stack、calls 或 PC pair；a0 全 32-bit 原值保持，不能重建為固定成功碼／boolean。R73 A212 caller 的 retained rows 顯示 A272 寫 GP183=1、A27A/A27E 形成 9E8E 地址，A284 tail 到既有 9102；a1=0、a3=0、a2 源於 wrap32 乘1000。這證明 address/dataflow，不能證明 scheduler 或 ROM 曾實際觸發它，也不能推定實體時間單位。

幾項會影響忠實重建的原始行為：

- **byte store 與 raw branch 不等價。** F332 在 F33A 只 SB a2 低8位，F33E 保存 full a2、F342 比較 full a2。若輸入為 256，寫入 byte 是0，但分支仍走非零路徑。F85A 在 F872/F88E SB full-entry s0 的低8位，F876/F892 卻比較完整 s0；不能以儲存後 byte 取代比較值。
- **calls 後 fresh loads 必須保留。** F738→13B5C、F73C→13A62 後，F740/F744 重新 LBU GP277／GP276；F1E6→CEB0 後 F1F0 重新讀 pointer＋4。135D4 在 135E8 讀 ROM40048 pointer，在 13724 與 137EE 分別重新讀 ROM4004C pointer，不能合併成跨呼叫 cache。
- **F714 的 stack lookup 無額外 index clamp。** F7AE/F7B2 把0x00408000存到 SP12，只有4 bytes 的明確 local store；F7B4 若 GP280 raw byte 非零，F7BE/F7C0/F7C2 直接讀 `SP12 + raw_byte`。非零 byte 可達255，原碼沒有把它限在該 word 或32B frame。另一條零值路徑從 fresh provider byte 取 low2。不能補合法 index／擴大初始化／宣稱此讀取有足夠實體 buffer。
- **F77E/F782 僅形成 opaque 0x1A7D0 地址。** 隨後以讀到的 provider bits 做動態 byte lookup（F786/F788）；沒有讀取 lookup 的原始內容，不對其長度、欄位、配置或是否是合法 table 背書。
- **EBBC 是 modulo-byte 累加與 signed loop。** EBCE 的 length-byte−1 先成為 −1..254，EBD2 用 signed BLT；loop counter EBE4 與 sum EBEA 均 AND255。length0/1 不進 payload loop，length255 可取 payload offsets3..256。這是算式／存取需求，沒有證明 input buffer 有257B，也沒有加入邊界修復。
- **135D4 的80B frame 不等於已證初始化。** 首 byte 非零時 135DC→1395E 直接返回，沒有 frame，a0 保留。另一條路徑把 raw a2=33、a1=0、a0=SP12 交 ROM40048；後續兩次 ROM4004C 的 raw a2 分別4與5、destination 分別SP20與SP30。不能先假定 API、count units、效果、return 或 scratch 都已初始化。之後 bit packing 保留未改位元及 provider-dependent scratch，不能自行補零。
- **135D4 的發送與回傳保持 opaque。** 13916 起只依兩次 raw index0/1、stride4 形成讀取點；LHU＋2／LBU＋5／LBU＋4 gates 原樣，13944 呼叫8CFA時 a1=176、a2=SP12、a3=33。slot overlap、allocation、資料格式與 ROM 成功均未證。13948/1395A/1395C 的兩次掃描及共同 restore/RET 與最後 early RET 都保留。
- **13A62 不得統一 return／時間語意。** eligibility false 可直接 13AEE RET；13AB2 取 clock 後 13ABA fresh LW GP340，wrap32 subtraction 再 unsigned compare34。大於34寫回 full clock並 tail135D4；否則 raw a2=35、address135D4 tail9102。這些數字沒有被標為毫秒，tail 的 full return 仍由下層決定。
- **分支失敗也要原樣。** F85A 的 CEB0 return 必須 full32 精確等於1，否則 F89A 設a0=0呼叫94E6後走既有 tail13B5C。F076 若沒有改變且 full entry a1=0 可直接 RET，另一路 restore 後 tail12864；不可一律補 success return、補合法值或假 provider。

未證部分包括 ROM40048／4004C 真實 ABI 與計量單位、F34C 的 register-supplied callback 可呼叫性、provider pointer 效果及 ownership、dynamic buffer extent、物理時間／RAM／stack／IRQ／BOOT／OTA。直接 CFG 閉合僅能作為後續 C11/C++17 basic-asm 的輸出與 relocation 規格；新的 ET_EXEC/BIN 仍需另外閉合所有明確義務。

本包 checker 在成功 evidence 前曾因手工抄漏 initial SHA、CB compressed immediate bit-group 對調，以及把 `external` 中的 ucall 當作 direct-only 清單而中止。均只修正本包工具；最終分開核對71 direct＋4 indirect，沒有修改 capture、父 source、oracle 或舊 producer。沒有把這些工具前提錯誤當作 firmware finding。

可重現命令：以已記錄的本機 Python 執行 `analyze.py`，只分析既有 metadata 並於新包產生 evidence；已有 evidence 時拒絕覆寫。`--seal` 只核 guards、寫 final-audit 並立即 readback。四檔封存後停止目錄寫入。
