R75 switch-closure 靜態核對通過，`findings=[]`、`target_ready=false`。本包依序保留六表、九表與最終十表的 phase identities，原 seed-contract seal 完全不改。審查只讀已准入的 code/table captures；canonical 另外僅選 E0EA..E10A、E692..E6B2、E7D6..E800 三個明示 code windows 共37條指令，與 final capture逐欄一致。沒有開啟原 BIN、ROM／identity／其他 opaque payload，沒有編譯、target執行／模擬、網路或硬體操作，也未修改stage／product／舊封存。

最終 capture 的獨立重算結果：**199 bodies／24,500B／8,011ops**，無 quarantine／pending／stop。原 `code-complete-capture.json` 的183個 body，每個**完整 JSON 物件**均與 final 相等；最早173個亦完整相等，沒有重跑舊producer或重標較早的partial。九張舊table與六張更早table的完整物件同樣保留。`code-final-capture.json` SHA：`e610a3e4159c19c0f098e76aa10da3e00c0a92363f5a388d433bf335de27d472`。

以下 table範圍均為半開區間，不包含相鄰byte：

| root | JR PC | 原table範圍 | ordinals | unsigned最大index | 超界分支 |
|---|---|---|---:|---:|---|
| BC1A | BFEA | 19AA0..19AE8 | 18 | 17 | C026 |
| BC1A | C04E | 19AE8..19B14 | 11 | 10 | C152 |
| BC1A | C140 | 19B14..19B40 | 11 | 10 | C1A4 |
| DA56 | DA88 | 19D74..19DD4 | 24 | 23 | DAAC |
| E0AA | E0CE | 19DD4..19DE8 | 5 | 4 | EA34 |
| E0AA | E108 | 19DE8..19E60 | 30 | 29 | E112 |
| E0AA | E6B0 | 19E60..19FAC | 83 | 82 | E5B8 |
| E0AA | E7FE | 19FAC..19FD4 | 10 | 9 | E824 |
| E0AA | E8F6 | 19FD4..1A0C8 | 61 | 60 | E824 |
| 17E26 | 17E5A | 1A788..1A7A0 | 6 | 5 | 17E6A |

合計 **259個little-endian32 words／1,036B**。最後一張表在1A7A0之前結束，沒有讀取該處version內容。各declared區間互不重疊；間隙沒有被當成表／code或讀取payload。

每一 ordinal 逐項重算 `uint32(table_base + sign_extend32(word))`，必須等於保留的 target，且 target是該root實際contiguous body的一條指令起點；`case_offset`另外等於target−root，它**不是**存入表的table-relative offset。由保留words重建little-endian bytes後，每張raw SHA均吻合；這是獨立metadata／encoding一致性，不冒稱本包重新從原BIN抽取。259個ordinal全部保留，當中133個ordinal重複既有target，沒有去重。所有LI、BLTU、HI/LO與index×4→LW→add-base→JR dataflow均核對，CFG dominator計算確認guard支配JR、bound LI支配guard。

E0AA三個後續dispatch及最後第四層的必要契約：

- **E108**：E0EA `a5=s0−43`，E0EE AND255；E0F2 raw LI29，E0F4 unsigned `29 < a5`則到E112。否則E0F8/E0FC形成19DE8、E100左移2、E102加base、E104 LW、E106加base、E108 JR。因此30個word是guard與scale導出的精確窗口，不能把原s0額外限制為signed byte或擅自clamp。
- **E6B0**：E692直接修改s0為s0−5，E694截8；E698 LI82，E69C unsigned超界到E5B8。E6A0/E6A4 base19E60，E6A8..E6B0使用83個word。s0的原暫存器副作用必須保留，不能改成只改臨時index的C邏輯。
- **E7FE**：E7D6呼叫B4EE，E7DA full a0非零先到E824；E7DC fresh LBU GP269、E7E0非零也到E824。只有此後E7E2的s1−1／E7E4 AND255結果再受E7E8 LI9、E7EA unsigned guard限制，經E7EE/E7F2 base19FAC取10個word。這些額外gates保留；不因表內10項就推定所有case在真實執行都可達。
- **E8F6**：E8D6 `a5=s0−14`，E8DA AND255；E8DE LI60、E8E2超界到E824；E8E6/E8EA形成19FD4，再shift／LW／add／JR。61個word的244B scope已由parent另行明示，沒有將較早九表scope默默擴成十表。

初始checker把dispatch鏈誤設為最後五條連續指令，在E0CE中止。原碼其實在LW與add/JR間交錯stack frame／save／mv，17E5A也交錯ANDI／LI。只修正本包checker：按原順序找scale／address／load／add／JR，逐段核對所有interleaved instructions沒有clobber仍live的index／base／loaded／sum registers，也沒有插入control transfer。完整chain含交錯指令保留於evidence，父檔、oracle與code未改。沒有把這次checker限制當成firmware finding。

全199 bodies逐一核對raw-size／hash／連續起訖及CFG edges，table edges保留ordinal multiplicity（包含重複target）。在returning-call抽象與所有table ordinal下，每個body的全部節點可由入口到達；這不等於條件語意可行性、provider回傳或終止證明。573條direct transfers為438call／135tail；**external conditional edge為0**。106個seeds與5個reference候選都在final擁有精確相同的entry，而非只落在其他function區間或其exclusive end。199FC仍不在這些code reference准入內，其內容沒有被選讀。

仍有 **8個opaque indirect calls＋4個opaque indirect tails**，沒有被switch表解析偽裝成direct closure。對原ROM ABI、pointer contents／callability／ownership、stack／GP／RAM0/4/8、BOOT、final placement／OTA與硬體效果均不作成功宣稱。

未來重建表時，語義應是每個ordinal的 `target_label - table_base_label`，並獨立檢查實際ELF中ADD32(type35)／SUB32(type39) pairs；這259項對應各259個預期fixup，不能因target重複而省槽，亦不能把原absolute-layout raw words直接貼到新位置。本包沒有編譯，因此這是待驗證的native輸出合約，沒有宣稱assembler已產生518個relocations。

來源phase鏈已核對：原六表scope prefix4073B、九表prefix5252B在目前5954B SCOPE仍精確保存，各自SHA與舊table receipts相符；最終SCOPE SHA `6a5f6de5d420ff3a1330d8fc002b1358df47da5008227b700b603706c8596ceb`，十表capture SHA `e815ec24af772f816da15cb20926e0beb8f8b1ffc18049f98df99bbf73f59493`。沒有覆寫原173／183 partial 的failed狀態。

`analyze.py` 是可重現的靜態host checker，只寫本包evidence，已有結果時拒絕覆寫。`--seal`只重驗input guards、寫final-audit並立即readback。final-audit清單列出其他三檔的path／bytes／SHA，自身SHA由外部回報，避免循環自雜湊。四檔封存後停止本目錄寫入。
