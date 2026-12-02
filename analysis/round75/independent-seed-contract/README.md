R75 seed-contract 唯讀核對通過，`findings=[]`、`target_ready=false`。審查範圍是既有 R74 ELF／layout／original-target receipts／retained caller source，以及 R75 原始 seed 清單與 **173-body partial** 的狀態；不是新 code 的編譯或硬體驗證。本包沒有讀原 BIN、canonical 或新 payload，沒有執行／模擬／編譯 target、網路或硬體操作，舊封存與 parent stage 未修改。

實際數字與證據層級：

| 項目 | 獨立結果 |
|---|---|
| Unique seeds | 106；103 個有 direct sites，3 個只有 address references |
| 四個明示 address flags | D69A、EF80、F384、F42C；**EF80 同時有1個 direct site**，所以不能把106寫成102 direct＋4純地址 |
| Direct incoming | 177，實際全為 R17：163 個 rd0 tail、14 個 rd1 call；R45＝0 |
| 其他 incoming | 6個 HI23 address references，與177合計183個 references／original-target JSON pointers |
| Current implementation coverage | 所有106個 target 都不落在既有382 physical code ranges，ELF symbol 為真 UND；missing-original-target-proof＝0 |
| Explicit excluded direct | R74尚有18484→`__tsl9_rom_entry` 的R17／UND，位於 application code 選擇範圍外；它不在177個 application sites中，沒有被隱藏為已閉合 |

本包逐一解出 `code-seeds.json/original_target_checks/path` 指向的 R74 receipt row，核對 symbol、原 numeric target、addend、caller originalVA＋offset／hi_offset、relocation type、verified／anchor guard；再與實際 ELF relocation 比對。177 個 sites 的已編譯 JAL opcode／rd 位元另行核對，因此「tail」和「call」不是由工具欄位名稱猜測。所有 addend 為0，6個 address refs 也維持 U，沒有讀其內容或假定可呼叫。

三個最高 fanout seeds 的 retained caller 證據均來自原15378 dispatcher，source line／原 PC／近鄰指令完整保存在 `evidence.json/fanout`：

- **DD2A：19個4B R17 rd0 tails。** 154CE、154DE、154EE、154FE、15C70..15CE0、15D20..15D40、15E82..15EB2 各自先 restore caller16B frame，再傳立即數 a0。19個值完整覆蓋1..19。這只能證明不同分支交給同一 dependency 的 raw selector 值；不能據此命名功能、斷言函式 prototype、其他暫存器輸入或回傳／成功語意，也不能把靜態19次 fanout 當成執行頻率。
- **B57E：12個4B R17 rd0 tails。** 11處的 a0 是原 literal；15DF8 的 a0 必須保留整條 **`13 + unsigned(3 < ((LBU GP356 − 1) & 255))`**。原15DDC讀byte，15DE2減1，15DEA截8，15DF0用SLTU，15DF4加13。byte0因wrap255而產14，byte1..4產13；不能省略減1或截位後改成「原byte>3」。不讀 GP provider 真值，不推功能 enum 或硬體效果。
- **8E64：7個4B R17 rd0 tails。** 可直接證明 (a0,a1) 為 (0,1)、(252,0)、(253,0)、(u8(saved s0＋28),0)、(200,0)、(201,0)、(202,0)。16058在 restore s0前先用其保留值計算，16066才AND255。153C6曾把a0存到s0；跨下游呼叫仍需原 register-contract 假設，不能把 ABI／provider correctness 自動視為已證。這些值不證明它是發送／控制 API 或回傳成功。

四個 address candidates 的種子證據是：D69A於DD1C一個HI23；EF80於F504一個HI23加15602一個R17；F384於F540/F572兩個HI23；F42C於F5A4/F5D6兩個HI23。address/reference 與實際 invocation 分開；種子准入不是 C prototype、callback 可呼叫性或權限繞過授權。EF80 的 overlap 也表示不該一律稱四者「只有 callback address」。

原 `code-closure-capture.json` 狀態必須保持 **passed=false／proven_candidates_valid=true**：173個 proven candidates、18,542B／6,093ops，4個 quarantine，pending與stop都是0。106個 seed中104個已 admitted、2個為 BC1A／DA56 quarantine，沒有遺漏；另外 E0AA／17E26 是 captured direct dependency 的 quarantine。這裡的 admitted 是 capture 狀態，不能計作本包已供應 native code。`proven_candidates_valid` 不能替代 full closure。

`failed-candidate-diagnostics.json` 是被保留的額外 producer 證據：四個候選的 issues 空，reachable CFG 有未讀內容的 gaps及computed-JR contexts，合計6個間接site（BC1A三個，其餘各一個）。本包只核 metadata 的候選集合／capture身分／gaps及counts；沒有對這些診斷重新做原 disassembly，也沒有讀取、核定或替後續 jump-table 資料範圍、長度、索引合法性背書。Quarantine仍明確保留，沒有因未見invalid而改成成功。

Scope provenance 曾出現正常 phase 差異：173-body capture 綁定原 SCOPE SHA `5775f27b48518d3590cb50684d03f87cd6ec5f17c46cc75a7cc0c505086b85f8`，parent其後在 SCOPE 追加新phase。第一次 checker 拒絕整檔 hash 不同後，獨立確認 **現檔最前2,154 bytes** 恰為原SHA；parent同意只使用此 exact prefix witness。`evidence.json/scope_prefix_guard`與 final-audit明寫長度／hash，seal再次讀前2154B驗證。後面的新增RO／callback scope不是本包的分析輸入，沒有重標舊producer或改回任何scope。

`code-seeds.json` 的精確 SHA為 `c2ce6bd7785e6eba99fba0b13db043b6445c73e128e4020d9a22b6fc2621dc1c`；原173 partial capture為 `6a1b9cada35d35351766e055af865f84e5db8f89de88098d627d127e964378de`。全部來源／ELF／tool hashes與原proof JSON pointers保留在 evidence。當前 R74 platform SHA `e922dd027500b80f3a454eb04103a32ffe7846820ab9ff3ad47befc077333555`，175UND；這份契約沒有更新產品或聲稱其137 memory UND已解除。

可重現：以被記錄的本機 Python 執行 `analyze.py`，只讀 metadata／已知 code，已有 evidence 時拒絕覆寫。`--seal`只核 guard及scope前綴、寫final-audit並立即readback。四檔封存後停止此目錄寫入。
