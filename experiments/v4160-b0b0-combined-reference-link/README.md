# B0B0 combined reference-address link（離線診斷）

此實驗只驗選定 68 個窗口，**不是完整 firmware、provider 實現、資料 ownership、ABI、行為或可執行性證明**。19 個 ABS 是診斷用地址 witness，不提供任何實體 code/data。沒有組完整 BIN、填補間隙、執行目標／loader／ISA 模擬、連網、使用硬體、燒錄或安裝。

## 地址與依賴

18 個名稱與地址是 **pinned spec 的假設**：從 `controls` 和 `PC_relative_pairs` 的 `target` / `target_PC` 按完整名稱取得，不從 suffix 猜。並未獨立 decode 所有 51 controls 和 11 pairs 的原 BIN 指令。spec 雜湊和 window 雜湊只固定規格及 bytes，不獨立證實這些 target_PC。驗重名衝突、名稱與地址一對一、spec undefined 精確 18 名，以及 combined SHN_UNDEF 精確等於這 18 名加 `destination`；拒絕弱符號、重複、意外或未引用 undefined。

第 19 個 `destination` 從 pinned 原始 BIN 的 b0b0 原始 10 bytes `97 17 00 20 a3 8d a7 e2 82 80` 提取：`auipc a5, 0x20001` 於 PC `0xb0b0`，接 `sb a0, -453(a5)`，因此 `(0xb0b0 + 0x20001000 - 0x1c5) mod 2^32 = 0x2000beeb`。檢查 opcode、寄存器、立即數及 return；只是 store 的 reference destination，不代表資料 owner。

- 必須有本機未提交依賴 `experiments/v4160-b0b0-combined-strict-link/verify.py` SHA-256 `b064147def4b10a016108c834174720572708a9ac11941863c32502827cfb1c1`、`experiments/v4160-b0b0-partial-relink/verify.py` SHA-256 `06ab4325eedafdb07524d649e06fbe6a95297f2b78636b5f29b5502005f3f33f`；**clean main 尚不可重播**。前者 pin 載入 partial 和已提交 layout verifier `experiments/v4160-record-helper-layout-map/verify.py` SHA-256 `4099afa2be9ec699119c5e67a31bdd75b0cd6017642889c1848b778bb4183b5c`。後續 split、comment guard、RELA guard、ELF reader、flags 等沿其既有 pin 載入並執行已核雜湊的 bytes；詳細範圍見 strict README。manifest 只檢相關欄位、非全檔 pin。
- layout 驗 spec SHA-256 `f658349a73f7b246cbb037fc32185afbd12773cf2fa1f924eafbf6687a081d44`、source `deebd11bf4d9f852eade96fb581004ae2edbbbc14e3fbd11c5811bcd64e9e2f6`、BIN `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` 和每個 spec 原位窗口 hash、bounds/重疊與 source inventory。
- EXE 前後逐次 hash：Clang `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`；LLD `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`。共享函式庫、系統環境、Python runtime 並未 pin，前後檢查不排除 TOCTOU；臨時目錄非安全沙箱。

## 流程及限制

C11 / C++17 各獨立編譯 original、split、leaf，再 `ld.lld -r --no-relax` 建 baseline、combined、leaf_partial。hash-pinned partial verifier 比較 selected facts；它不是完整 object/ABI 等價認證。若單一模式失敗則記錄實際 stderr 並仍嘗試另一模式（共同前置失敗則兩者均不能開始）。

### Parser 前的 bounded gate

所有交給 pinned ELF parser 的 `original.o`、`split.o`、`leaf.o`、`baseline.o`、`combined.o`、`leaf_partial.o` 和 `final.elf` 都先讀成單一不可變 bytes 快照；三個 compiler objects 在交給 LLD 前檢查；在 parser **讀取任何 section 前**先直接檢查快照的 ELF32 little-endian header、RISC-V machine、ET_REL/ET_EXEC、version、header 和 section/program header table 的大小及檔案範圍。拒絕 extended section count/index 等此實驗未支援的表示。嚴格拒絕所有 SHT_DYNSYM（包括非 alloc 或零長度），因 pinned parser 不讀其符號；也拒絕所有 SHT_RELR（19，包括零長度），因 pinned parser 不解析它；檢查唯一 SHT_SYMTAB、entry size 16、非空且整除；`e_shstrndx` 和 symtab `sh_link` 都必須是有界非零 index，指向真正 SHT_STRTAB，不接受 SHT_NOBITS 或其他 type；兩表非空、內容 file-backed 且有界，首尾為 NUL。兩個角色允許合法指向同一個 SHT_STRTAB，並不要求檔案只有兩個 string table。唯一 symtab 的第 0 項必須是 16 bytes 全零的 null symbol；其餘所有 `SHN_UNDEF` 均須是有界、非空、NUL 結尾的名稱，且 value、size、other 為零，binding 限 global/weak，type 限 NOTYPE/OBJECT/FUNC。這是保守子集；named weak 在此基本 gate 雖可通過，combined 和 final 的原有檢查仍拒絕 weak。由此 combined 的 19 項是除 null 以外的**全部** undefined，final 除 null 外無 undefined。

在交給 parser 前，gate 亦檢查所有非 NOBITS section 的 file extent 與 ELF header、section header table、program header table 彼此沒有非空重疊（包括 string table 與其他 section／metadata）。即使重疊 bytes 相同也拒絕；零長度非 NOBITS offset 須有界。這是比一般 ELF 更保守的診斷子集，可能拒絕其他合法 ELF，並非全面 ELF 格式認證。通過後才把同一份快照交給 pinned parser，而不是重新開檔；原 parser 並未修改。後續 parser 和 final checks 仍負責各自的符號、指定類型 relocation 與 layout 檢查；此 gate 不證明 provider、ABI 或執行語義，也不消除工具及環境層的 TOCTOU。

最終 script 依 68 spec sections 原址 `KEEP`，僅增加經檢查的零長度 `.text` input placeholder 到第一 section，以避免 LLD 產生額外空 `.text` output；其他額外 input alloc 被拒。以 `--no-relax --error-limit=0 -T ...` 和明示 19 個 `--defsym`、`-e 0` link。`PHDRS { diagnostic PT_NULL; }` 和每個輸出 section 的 `:NONE` 防止 PT_LOAD；檢查 ELF entry 為 0、program header 邊界和無 PT_LOAD。即使如此 ELF 是臨時資料、**不得執行、載入或部署**。初次嘗試空 `PHDRS {}` 時本機 LLD 仍產生 PT_LOAD，兩模式因此正確失敗，沒有當作成功；改用顯式 PT_NULL 後才重跑。

對 final 檢查 ELF 類型，拒絕 SHT_REL（9）、SHT_RELA（4）、SHT_RELR（19）section（包含零長度）及 parser 報出的 relocation；另拒絕 undefined、weak、額外 alloc（包含空 section）、重複 section，並檢查 ABS witness、每個 section 的精確 address、size、type、flags 和 function symbol。這只涵蓋 REL／RELA／RELR 及 parser 已報出的 relocation，**不證明不存在其他未知或平台特定 relocation 格式**。所有非 null section 的 alignment 必須為正的 2 次冪，且 address 與 alignment 相容；這比通用 ELF 允許 `sh_addralign=0` 的規則更嚴格，本診斷刻意 fail-closed。檢查 ELF header、program header table、section header table 及所有非 NOBITS section（包括 strtab/symtab）的 file extent 邊界；任何非空 extent 彼此重疊都失敗，即使 bytes 相同。NOBITS 無 file extent；其他零長度 extent 不相交但其 offset 仍須在檔案邊界內。此保守規則可能拒絕其他合法 ELF 的重疊布局，不是通用 ELF 合法性判定。

逐 section 直接從 ELF 讀出實際 start/length 與 BIN 窗口逐 byte 比較，列 matched/mismatched/missing；過長 section 或位址不符也失敗，絕不把 holes 當 bytes。ELF parser 遇到截斷時的 `struct.error` 與其他模式內錯誤一樣記錄並嘗試另一模式；共享前置作業錯誤仍直接整體失敗。任一錯誤整體非零，不報等價。所有中間檔均置於唯一臨時目錄並清除；不覆寫已有檔案。

## 實際重播結果

本次 SHT_RELR gate 修正後重新實際離線編譯及 link，結果不由先前紀錄推算：C11 / C++17 各三個源均編譯、三次 partial link 和 selected facts 比較通過；19 個 witness 庫存吻合；final linker 各退出 0，stdout 與 stderr 均空；entry=0、無 PT_LOAD；alignment 和 file extent 檢查通過；最終 68 sections 的地址及長度與 spec 一致，每模式逐 byte **matched 910、mismatched 0、missing 0**；整體退出 0。這是 reference-only selected-window 結果，不是 firmware 等價。

以下列出兩模式實際逐項結果。每項 `start:length` 的 matched 等於 length，mismatched=0、missing=0；名稱對應該 start 的 spec section。單位為 bytes，地址為十六進位：

```text
a6aa:10 a6b4:24 a6cc:10 a6d6:2 b0b0:10 b572:18 b594:8 b59c:2 b59e:12 b5aa:10
de82:12 de8e:16 de9e:2 ef76:12 ef82:2 ef84:6 ef8a:22 efa0:6 efa6:6 efac:8
efb4:10 efbe:48 efee:10 eff8:22 f00e:8 f016:26 f030:8 f038:32 f058:2 f05a:20
f06e:10 f078:4 f07c:16 f08c:16 f09c:20 f47e:18 f490:2 f492:8 f49a:2 f49c:6
f4a2:14 f4b0:18 f4c2:6 f4c8:6 f4ce:2 f4d0:14 f4de:40 f506:18 f518:22 f52e:24
f546:22 f55c:22 f572:6 f578:16 f588:34 f5aa:6 f5b0:14 f5be:10 f5c8:16 f5d8:24
f5f0:18 f602:22 f618:8 f620:16 18218:16 18228:2 1822a:4 1822e:4
```

中間另一次嚴格拒絕 final 零長度 `.text`：兩模式 linker exit 0、stderr 空、各 910/0/0，但 verifier 均報 `extra allocated sections: ['.text']`、整體 exit 1；之後改 script 消費已檢查為零長度的 input placeholder，並保留拒絕一切額外 final alloc。上方為修改後實際重跑。

## 命令

執行過的 Python：`C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe`，3.11.15，EXE SHA-256 `adccb8817dc234c555a7cd465fd0f99b05e0238a395c3778a89c3e55e8a45e2f`；本實驗沒有自我 pin Python 或其 DLL。以下從 repo root 執行：

```powershell
$py = 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe'
& $py -I -S -B experiments/v4160-b0b0-combined-reference-link/test_verify.py
& $py -I -S -B -O experiments/v4160-b0b0-combined-reference-link/test_verify.py
& $py -I -S -B experiments/v4160-b0b0-combined-reference-link/verify.py --clang 'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe' --lld 'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\ld.lld.exe'
```

合成測試 normal 和 `-O` 均實際執行，各 26 tests OK。新增真正 hash-pinned parser 變造 ELF，包含零長度及非零長度 SHT_RELR：舊 parser 忽略它，gate 在 parser 前拒絕；final 直接檢查也拒絕。既有變造 ELF 包含非 alloc、零長度及非零長度 SHT_DYNSYM：舊 parser 均忽略其符號，gate 在 parser 前拒絕。既有真正 hash-pinned parser 變造 ELF：額外 unnamed global/weak/local undefined（包括非零 st_name 指向空字串），以及 null symbol 各欄位非零，舊 parser 均可讀但 gate 拒絕；另驗命名 undefined 正例與不合理欄位負例。既有實體暫存 ELF 測試同樣使用真正 hash-pinned parser：正例可讀；分別把 section-name、symbol-name table 改為 NOBITS，證明舊 parser 仍會讀其 file bytes，但 gate 在呼叫 parser 前拒絕。另測試 string table 與 section、symtab、ELF header、program header table、section header table 重疊；變造檔能被舊 parser 讀取，gate 先行拒絕。也測試無效 index/type、缺少或重複 symtab、界外、截斷、缺 boundary NUL，及讀檔快照不重開。

其餘覆蓋不合法/不相容 alignment、相同 bytes 的 section 與 section/strtab/symtab 重疊、ELF/program/section header 重疊、越界、相鄰及 NOBITS，以及真實 pinned parser 對截斷資料產生 `struct.error` 時兩模式繼續與整體失敗；還有 spec target 衝突、缺失/重名、地址衝突、未預期/重複/弱 undefined、script injection、entry/PT_LOAD、缺少/額外/重複 section、地址/size/bytes mismatch、剩餘 REL／RELA／RELR、ABS 不符。測試不取代真正 link。每次重播輸出所有實際 section 明細、witness 與 linker 原始 stderr；若另存，應獨佔建立新檔，勿覆寫。
