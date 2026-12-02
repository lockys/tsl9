R73 實作獨立唯讀審查通過，`findings=[]`、`target_ready=false`。本包與先前六檔 callback 契約分開；原封存沒有修改。審查對象為 workspace stage 的實際 C/C++ ET_REL，沒有重編譯、連結或執行 target，也沒有讀取新的原始 BIN、canonical、initialized data、ROM/provider 內容。

`auditor.py` 選讀 ELF header／symbol／relocation／code 與既有已准入的唯讀表。輸入及工具的精確路徑、整檔 SHA、產物 bytes 和兩語結果在 `review.json`；封存清單在 `final-audit.json`。新 30 個本體以 `callback-direct-closure-code.json` 的已保留 2,064 bytes／708 指令核對，原三個 callbacks 的 rows 亦與先前 capture 完全相同。

| 實際獨立核對 | C 與 C++ 結果 |
|---|---|
| 新本體 | 30 個，2,064 bytes／708 指令，原非 relocation 位元逐位一致 |
| Direct transfers | 68 × R_RISCV_JAL(17)，1 × R_RISCV_RVC_JUMP(45)；63 個 rd1、6 個 rd0，寬度及 rd 原位元均保留 |
| PC pairs | 20 × HI20(23)，19 × LO12_I(24)，1 × LO12_S(25)；每個 LO 精確指向自己的 HI；symbol＋signed addend 等於原 target |
| 新 unit | 109 relocations、32 UND、12,948 bytes；SHA `0668579b7aed87d42fa91509b37c3591d608b46257e53807f0b06faa70fe6d04` |
| 平台 | 35 components、316 physical bodies、367 FUNC names、1,949 relocations、202 UND |
| 公開／hidden 類型 | **101 個 public FUNC＋1 個既有 vector OBJECT＝102 個 public symbols**；51 個 strong hidden FUNC aliases。`review.json` 的 `public_exports=101` 是 FUNC 計數 |
| 舊保存 | 286 physical／330 FUNC names／44 hidden aliases、1,441 bytes 既有 RO 均相等；vector 82 槽／62 個 R32 引用保存 |
| 舊 component | 34 個中 28 個 raw SHA 不變；其餘 6 個僅增加共體 alias metadata |
| Memory layer | 原 38 bindings 與其型別／offset／size 原樣，164 actual UND；strict-final diagnostic 與 ELF 的 UND 集合精確一致 |

七個 alias 均為 STB_GLOBAL／STV_HIDDEN／STT_FUNC，與既有 target 的 section、value、size 相同，沒有複製指令。包含 `8294` 的 owner 已在實際 raw component 證實為 **target_dispatch_layout.c**。其他 owner 為 ble_service_events、can_transmit（兩個 alias）、init_check、mode_setup、rf_timer。六個 C 容器的完整 R72 前綴各自逐 byte 保存，尾部只增加 alias declarations；每個前綴的 bytes／SHA 可對回 R73/prior-product 的 R72 manifest。

負 addend 沒有被當作新配置或獨立 struct：例如 `B574/B578` 的 SB 用 `__tsl9_feature_state_bf18 - 12` 指向原 `0x2000BF0C`，I 型另有 −6、−11、−9、−4 等。S 型 mask 只移除 instruction 的 immediate [31:25]／[11:7]，保留 rs2、rs1、funct3、opcode；I 型只移除 immediate [31:20]。除此及 JAL 的立即數外，其餘位元全保留。20 個舊引用由 U 改為真實同名 FUNC D，其他舊 relocation 的正規化 target／type／site 全保存。

UND 不是單純集合縮減：舊 218 項消除 17 個已定義函式義務，新增 **9E8E address-only** 義務，所以平台剩 202；memory 由 180 變 164。A27A/A27E 只證明形成 9E8E 位址，不能由此稱它是 callback、可呼叫函式或推定其 ABI；本次沒有讀取它的內容。callback 地址閉合與 ROM 實際呼叫、回傳成功、所有權、硬體時間單位及可燒錄狀態均不同。

兩語 platform SHA 相同：`0ae556747365edf1aac4d63076421b3226b4a2d12060933c09915f24d3052a37`（153,056 bytes）；layout `010f70a50d6a3be2807027c0210b73a56f0e1c1c83dd43e92438dc0e470b2f02`（147,052）；memory `5441bd0f8283758e8c17275c9b4a587fdd7bb1ff641b3400611943c3a94fefd7`（147,468）。這些是整檔不透明身分。

136B initializer 僅核 section metadata、來源與整檔產物身分；沒有單獨選取、解碼或 hash 其 payload。因此其內容相等只是被保留的 producer claim，不列為本次獨立 payload 比較。Host 兩語 2,540 checks／0 failures 也是已存在收據；本次只核收據與 executable SHA，沒有執行 host suite。任何其實不完整的 LO anchor、錯誤 S/I form、addend、rd、branch、alias owner、舊 body 或 UND diagnostic 集合都會使本審查 assertion 失敗。

獨立 checker 曾在寫出 review 前遇到三個過強或錯誤前提：要求 memory JSON 全相等（實際四個 producer／schema／UND 欄位必須變更）、猜測 vector input section 名稱、假定新 UND 必為舊集合的子集。均只修正本包 checker，改以精確 contract 欄位、保留 layout 原 section 名稱、17−1 的實際集合等式核對；沒有變更父 source、oracle 或 native 產物。具體更正保留在 `review.json/checker_corrections`。

歷史 producer 固定為 R72：403 files／264 inputs、manifest `1a4aec9ab80b05e4715f1fa09a66d464c98c5a0293116958da8c7a6632a98751`，變動來源綁 R73/prior-product。封存時 destination 身分只是另外記錄的當下 snapshot，不能替代本次 stage 稽核或將舊 producer 重標為 R73。可重現命令為以已記錄 Python 執行 `auditor.py`，它只寫新包的 review；已有 review 時會拒絕覆寫。`--seal` 一次核 guard、寫 final-audit 並 readback，之後停止本目錄寫入。
