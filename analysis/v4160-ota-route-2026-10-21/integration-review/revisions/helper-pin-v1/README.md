# ID2966 OTA 執行片段獨立整合審查

本審查只讀原始 ID2966 bytes、producer 實際物件與 ROOT 實際整合 ELF。結論為靜態 artifact PASS，無 blocking finding；不代表原 resident ROM、C／callback／IRQ ABI、實體硬體或 OTA 已驗證。沒有執行、模擬或傳送原韌體，也沒有產生 BIN。

權威 ROOT 收據為 `data-anchor-extension-674b00a38c9f45b1a783ca47e4a38b4a/verification.json`，SHA-256 `e6fa3ef7ea0fc3263a4f9c41659a0936cde86f9cc3aadf501c3e1f3b6f523325`。C11 與 C++17 的 actual object 同為 `6455814675aebf489f29e326521d0caa07b580055ce652e4a0c1ca2052f344e8`，numeric witness 同為 `6d18ca23fbd0a298ac9531377fcc208ab096ea3584dcf99680f1432864f674e1`。

| 核對 | 結果 |
| --- | --- |
| 舊配置 | 614 個 section 的 bytes、type、flags、alignment 全保留 |
| 舊符號 | 793 allocated globals、4049 full allocated locals 的 section-relative metadata 與 multiplicity 全保留 |
| 新配置 | 900B code、6 sections、7 個 private NOTYPE／size 0，無新 RO／RAM／FUNC |
| Relocation | 舊 7238 筆 semantic Counter 加新 70 筆，總 7308；含 own-HI／LOW_I 與所有控制轉移 |
| 目前整合 | 620 allocations、63222B code、3676B RO、801 globals、4099 full locals |
| 原義務 | 31 UND 全保留：30 materialized-only、1 ROM；strict link 失敗且無輸出 ELF |
| 負例 | 每語言 18 份實際變造 ELF，共 36 份，全部由獨立 gate 拒絕 |

`__tsl9v4160_existing_code_13b4c` 是舊 `.text.tsl9v4160.conditional_runtime_13b4c` 的 section-relative NOTYPE／size 0 view，offset 0；舊 90B 沒有重複配置。原始 CFG `graphs[entry=0x13E98]` 的 `0x13B4C` 指令為 `7971`（`addi sp,sp,-48`），不是先前口述的 13CDC owner。審查實際核對 CFG hash、原指令 boundary、舊 storage hash 與 ELF symbol fields。

所有 900B 以原始指令重新分割，逐個 root 重算可達 successor，不以 enclosing span 或第一個 RET 截斷。新 4 組 AUIPC／own-LOW_I、62 個直接控制 relocation、10 個 GP-relative 存取皆由原 bits 重新解碼。新增 4 個 indirect calls、2 個 indirect tails、8 個 returns；目前全 code 共 248 calls、65 tails、519 returns。這些動態目的／ABI 仍未閉合，不能把 code storage capture 當 canonical provider。

`review.json` 的 `current_anchor_ingress`、`local_read_domains`、`conditional_ota_handler` 全綁目前 object／witness hash。從目前所有已捕獲 code 重算 direct／linear／materialized 入邊，並核 534 個 relative expressions 與 32 個已知 self-PC／linked-return edges，未見 1AB58、10630 或 CB32 local-read guard bypass；16 個已知有限 dispatch domain 不變。`read_domain_10630` 另列同一重算結果。這只涵蓋目前已知入邊；未知 ROM、任意動態入口、alias、writer lifetime 與 IRQ ordering 仍未知。

舊 26 個 actual source／layout／verifier／spec 檔案逐檔 hash 保持。新收據的 manifest 保留舊共同 25 筆，以 OTA spec 取代其中一筆 stage-spec 記錄，再加入四個新 module input，成為 30 筆；保留在磁碟的舊 spec 也獨立驗 hash 未變。

Producer v1 的 standalone 結果沒有當成 ROOT 成功。首次 frozen-engine ROOT integration 因 view 缺 `elf_type` 欄位而失敗；v2 以一致的 `type=0`／`elf_type=0` schema、重新編譯收據與實際 ELF 接受。v1 與其失敗記錄保持封存；本審查只接受 `native-v2` 最終 artifact。審查的舊 reader 對 hash 欄位拼法不同，僅在記憶體將本輪 `section_sha256` 明確映射為 `existing_section_sha256`，原 receipt 未修改。

重播使用 `audit.py --check`，只讀重算並逐 byte 比對 `review.json`；不呼叫 producer、ROOT verifier 或任何 ELF entry。`pins.json` 固定被重用的前輪獨立 parser／guard checker 及其同目錄 transitive imports。歷史分析工具與收據保留 W 絕對路徑，本 archive 不保證搬至另一 workspace 能直接執行；本次沒有寫入 D。`baseline-readback.json` 是本輪先行讀回的舊 artifact 摘要，完整比較以 `review.json` 與 checker 為準。

封存收據為 `final-audit.json`；其中列出本目錄各 member 的 SHA-256。封存後停止寫入。
