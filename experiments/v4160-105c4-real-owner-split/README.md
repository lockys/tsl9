# 105c4 real owner split：未閉合，fail closed

只在本目錄的臨時目錄產生來源與 ELF 副本；不修改正式來源、manifest、spec 或其他實驗。不執行或模擬 target，不使用網路、git、安裝或硬體。`verify.py` 無論觀測是否完成都回報 `passed:false`、退出 1；`complete:true` 僅代表本次資料收集和所列負例完成，**不是等價或整合批准**。

## 方法與重播

```text
python -B experiments/v4160-105c4-real-owner-split/verify.py
python -B -O experiments/v4160-105c4-real-owner-split/verify.py
```

`-O` 是 Python 優化，編譯器仍為 `-Oz`。輸出 JSON；本機兩次收據分別為 `normal.json`、`optimized.json`。所有臨時檔會清理，收據僅有整個 ELF 的 hash 和本地 reader 萃取的欄位，**沒有完整 ELF bytes**；無法對這些已刪除的 ELF 獨立重讀、驗證 hash 或重新解析。不能把本地 reader 的結果當作獨立驗證。

腳本固定 formal owner、origin、spec、原 build receipt、reference BIN、candidate leaf（SHA-256 `e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff`）、stdint 和工具 hash，並檢查 source manifest 與 build manifest 中的 owner/profile；manifest 整檔只記錄 hash，不是固定 provenance。C、C++ 分別將 build manifest 的完整有序 profile flags 與 receipt、實際 owner/split 及 candidate flags 精確比較並輸出完整差異（不假設語義等價）。目前 receipt 兩套均精確相符，但 owner/split 多了 `-nostdinc -isystem <臨時快照路徑>`，candidate 缺少多項 flags 且另有 `-fno-pic`；兩套語言的實際 flags 均不完全相符，**均為 blocker**。負例額外使用 `-DNEGATIVE`；命令完整列於收據。

原 unit 與 split unit 以 receipt flags 加上述 include flags 編譯。split 只替換唯一精確的 105c4 定義為原形式宣告，不改其他函式；leaf 為 pinned `v4160-new-leaf-turn/leaf.c` 的 bytes 副本，僅以巨集將 `leaf` 名字綁定正式 symbol，採該實驗的 candidate flags。只有這一個 leaf，沒有刪其他定義。C11 和 C++17 各自編譯 original、split、leaf、`==5` 負例；用 `ld.lld -r --no-relax` 產生 original-linked 與 split+leaf combined，後者的 script 將 `.leaf` 導向原目標 section 名。

兩側檢查 ET_REL/RISC-V/RVC flags、目標唯一 GLOBAL FUNC 的完整 metadata，original unit、leaf、兩個 partial link 的目標 section 均比較 hash-pinned BIN 原址 12 bytes。這不是 final 原位 executable link。所有 allocated sections、section 內 symbols 和 undefined symbols、**全部按實際表順序**的 RELA（包含 symbol name、section、value、size、info、other）有明確差異；未選的非 allocated sections 的完整 metadata 和 payload 也列入報告及差異，不跳過。全 symbol table、原始索引、每筆 relocation 和所有 section 在 `objects` 中保留。selected section 的 `sh_link` 和 `sh_info` 以原始數值納入差異；不將不同索引自動視為語義等價。section 自身索引和 file offset 本身不是 selected-facts 等價依據；symbols 和 section 的順序沒有被靜默正規化，另提供按 section 名排序的觀察。

對每一輸入及 partial-link ELF，解析 `.llvm_addrsig` 的 metadata、原 bytes、每個 ULEB32 index、完整 symbol；比較原 input 對 output 和 split+leaf 對 combined 的 index 對應。output 的 `sh_link=0` 時，對 output 唯一 symtab 的查找**僅供診斷**，不能作語義解析或證明 remap；此情況固定 `addrsig_closed:false`。所有非選 section 未作語義等價證明。

## 本機結果

兩種語言、一般與 `-O` 均收集完成並按設計 exit 1。原、candidate 和 partial link 的目標 bytes 均為 `034535007115133515008280`；真正編譯的 `==5` ELF 為 `034535006d15133515008280`，被 byte check 拒絕。以實際 combined ELF bytes 分別變更 selected section payload、其 section header 的 `sh_link` 和 `sh_info`、目標 symbol `other`、RELA addend、RELA 排序，以及截斷 addrsig ULEB；每次由同一 reader 重新解析，前者由相應差異檢出，截斷由 parser 拒絕。這些是有限負例，不是任意惡意 ELF 的完整測試。

每種語言 original-linked/combined 均有 115 筆有序 RELA；選定的全序向量及其目標 metadata 在此投影下無差異。包含兩筆對 105c4 的 incoming HI20：`10944+8` 和 `10bde+6`，type 23、addend 0；完整向量亦保留其他 control 和 LO12 entries。不代表全 firmware incoming 完備或呼叫可達性。依 section 名比較 selected section metadata/bytes 無差異，但 section 實際順序有目標 section 移位；selected symbol 序列有 mapping labels 重編號、section bookkeeping 和 target 順序差異，未將其當成已證明無害。每側 94 個 non-alloc sections 均完整列出，未選區也有原始差異。

兩個 linked outputs 的 `.llvm_addrsig.sh_link` 均為 0。original input 112 項、split input 111 項、leaf input 1 項，combined 112 項；combined 尾項 index 5 在 leaf input 指向 target，在 output 唯一 symtab 的**暫定**查找則指向 `$x.3`。這不是可用的 remap 證明。原 input 對 linked output 也有暫定對應差異，詳細逐項見 JSON。addrsig、未選 metadata、symbol 順序及跨 unit ABI 等未閉合，故不可推斷更新可行。

本地 parser 和 mutation guard 為受限檢查，不是通用安全 ELF parser。`python -B experiments/v4160-105c4-real-owner-split/test_verify.py` 另測兩語言 manifest profile 變更及 leaf pin 負例。工具檔 hash 在執行前後檢查，但工具路徑／檔案身分未固定，檢查與執行之間有 TOCTOU；路徑中的 symlink、junction／reparse point（link）未驗，亦未固定動態依賴或工作環境，不能證明執行的就是被雜湊的 bytes。工具 hash 不認證供應鏈或宿主。partial link 僅為局部觀察，**最終 link 未驗**。BIN hash 是身分錨點，不是原廠認證。私人寄存器 ABI、指標有效性、全部 external incoming、最終配置、韌體和硬體行為均未證明。
