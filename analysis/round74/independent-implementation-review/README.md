R74 actual implementation 獨立唯讀審查通過，`findings=[]`、`target_ready=false`。原 code-contract 四檔 seal 保持不變。本包只讀 stage C/H、已保留 capture、native-spec、實際 C/C++ unit／platform／layout／memory／host receipts、parent native-stage-audit 與 ELF metadata／已知 code／已准入 RO。沒有重新編譯、連結或執行 target，沒有讀取新的原 BIN、canonical、initialized／opaque payload 或 provider 窗口。

兩語結果相同，重點為獨立解析實際 ELF，並非只採用 parent PASS 欄位：

| 核對項目 | 實際結果 |
|---|---|
| 新本體 | 66 個，3,400 bytes／1,124 原指令；非 relocation 位元、每個函式 size／visibility／binding 與已保留 capture 一致 |
| Direct relocations | 50 × R17 rd1，20 × R17 rd0，1 × R45 rd0；原寬度與 rd 保留 |
| PC pairs | 101 × HI23，88 × LO24 I form，13 × LO25 S form；每個 LO 指向自己的 HI，原 target＝symbol origin＋signed addend |
| 新 unit | 27,128 bytes，66 public FUNC、30 UND、273 relocations；沒有新增 allocated RO／writable data 或假 provider |
| 平台 | 36 components、382 physical bodies、433 FUNC names、2,222 relocations、175 UND |
| public／hidden 類型 | 167 public FUNC＋1 vector OBJECT＝168 public symbols；51 hidden aliases，沒有新 alias |
| 舊保存 | 316 physical／367 FUNC names／51 aliases、1,441B RO 與 vector 82 槽／62 R32 refs 不變；35 個舊 raw components SHA 全相同 |
| 舊來源 | R73 manifest 中原有 170 個 C/H 逐一 bytes／SHA 相同，未修改任何既有 C/H |
| Memory | 原 38 bindings／35,152B NOBITS 原樣，137 true UND；strict-final diagnostic 與實際 ELF 未解析集合完全相同 |

S form 只遮掉 immediate bits [31:25]／[11:7]，使用 `0x01fff07f`，保留 rs2、rs1、funct3 與 opcode；I form 用 `0x000fffff`。HI20 用 `0x00000fff`，JAL R17 用 `0x00000fff`，C.J R45 用 `0xe003`。除這些符號立即數外，全 byte／bit 精確相等。唯一 symbolic C.J 位於 **F92E→FC22**，2B、rd0、R45，沒有被放大成4B JAL 或改成 rd1。

RAM 以 15 個既有 zero-size anchor 加正／負 offset 表示，精確等於 capture 原 uint32 target。這些 anchor 與現有 memory38bindings 都未新增配置，沒有把 signed addend 的最低／最高位址當成 struct 邊界或實體 buffer。具體 pair、addend、form、symbol 逐項保留在 `review.json/pairs`。

UND delta 精確為 **202−31＋4＝175**；memory 為 **164−31＋4＝137**。新增四項是 D69A、F384、F42C 的 address-only symbol，以及 opaque `__tsl9_const_1a7d0`。EF80 是沿用的舊 UND。這些 symbol 沒有實體定義或 provider stub；沒有讀其函式／資料內容，也不能由名稱推論可呼叫性、table 長度或 ABI。52 個舊 relocation references 的 U 被改成真實同名 D，其他舊 normalized relocations（site／type／target）完整保留，然後只增加273個新 relocation。

R73 stale profile 已與實際產物分開核對：R74 known-layout 直接記錄382 physical／433 FUNC／175 UND／2222 relocations，memory 記錄137 UND；本包直接解析數字與集合，而非沿用 R73 預期值。Host receipts 的 native_profile_round=74、100 native source guards／109 total source guards 均對到本輪精確檔案 SHA。Host C/C++ 的2,540 checks／0 failures 是已產生的 producer 證據；本次只核收據／exe 身分，沒有執行 suite。

四種實際物件兩語均相同：

| 產物 | bytes | SHA256 |
|---|---:|---|
| unit | 27128 | `4d0764b3bb3b64749d045a7ab79d15204e013888b31ffd6a90eabef5b7c2a96c` |
| platform | 176952 | `e922dd027500b80f3a454eb04103a32ffe7846820ab9ff3ad47befc077333555` |
| layout | 169332 | `9a57be0724a67641ca9049b9e9c4df307b755490419bccd2bd5bef9acf427f86` |
| memory | 169748 | `7c8eb158c1e6c75fca9fa7e87d1de3d21f3cf04ad8bb12725edc926b5e3724d2` |

已知 RO 的1,441B 內容獨立比對相等；136B initializer 只核 metadata／whole-source 與整檔 artifact 身分，未單獨選取、解碼或 hash payload。initializer 內容相等仍屬被保留的 parent producer claim，不冒稱本次獨立 payload 證明。所有 ROM 間接呼叫／count units、stack lookup extent、callback invocation、raw return／所有權與實體時間等限制延續原 code contract；不會因 compiled bytes 相同而宣稱執行成功。

歷史來源固定為 R73 409files／267inputs、manifest `7956f1cc337a2fb23bbb9a1e77f3abafd4fc8a56c667973536573fe628b77d37`，以 R74/prior-product manifest 與已封 R73 source／ELF 身分核對。最終 receipt 的 live destination snapshot 只記錄封存當下身分，不替本次 stage 審查宣稱完成 destination 驗證或把較早 producer 重標成本輪。

`auditor.py` 僅以靜態 host Python 讀 metadata／code，產生 `review.json`；已存在時拒絕覆寫。`--seal` 檢查所有 guard，寫出 final-audit 後立即 readback。四檔封存後停止此目錄寫入。
