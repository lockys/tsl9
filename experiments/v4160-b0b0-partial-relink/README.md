# B0B0 隔離 partial relink（有限靜態重播）

`.comment` 守衛已抽為 `experiments/v4160-b0b0-comment-guard/guard.py`，`verify.py` 在呼叫時檢查其 SHA-256 `1ed50f0219e7784df57dae3c5d180bf788a83c5bb5cf680c047bd8ae66ab610c`，直接執行已讀且通過 hash 的 bytes；缺失或不匹配即失敗。先前抽出 `.comment` 守衛並更新上游 relocation 順序與 section-boundary 檢查後，曾執行下述完整離線 replay。使用者回報 relocation 守衛抽為外部 pinned 實作後，本機 C 與 C++ 的 unit-split 和 partial-relink replay 在一般及 `-O` 模式均通過；暫存 ELF 已刪除。這是本機結果，不能宣稱未提交實驗及依賴在 clean main 可用或可重播。

上一版 C11 真實重播在 `retained function/allocated-section/relocation/symbol facts differ` 失敗；C++ 與最後的獨立 final link stage 尚未進入。當時的診斷顯示 baseline 與 combined 的保留函式、allocated sections、RELA、relocation symbol facts 和 globals 相同，但 combined 的 local symbols 多一個 `('mapping', 'd', '.comment', 0, 0, 0)`。這不是完整等價證明；當時暫存物件已清除，無獨立 ELF 收據。

主程序回報後續 C11 真實重播在 `unexpected or invalid .comment symbol` 失敗：baseline、combined、leaf_partial 各有一個空名 local SECTION bookkeeping symbol，mapping 分別有 1、2、1 筆。此為外部診斷回報，並非本次修訂的重播結果，也不證符號來源或語義。

主程序另回報 C11 partial-link `compare` 已通過，隨後 final link 因 `/DISCARD/ : { *(*) }` 嘗試丟棄 `.shstrtab` 而報錯；C++ 與 final 檢查未通過。這是外部回報，非完整等價證明。

先前版本移除過廣的 discard 後，在 pinned 工具鏈重新執行，C11 與 C++17 的部分連結選定 facts 及獨立 leaf 原址 bytes 檢查均通過：

```text
c: partial-link selected facts match
c: final leaf reference bytes match
cpp: partial-link selected facts match
cpp: final leaf reference bytes match
Local static witness only; no ABI, behavior, integration or firmware equivalence established.
```

使用者回報抽取後一般及 `-O` 純 Python 合成測試，guard、unit-split、partial-relink 分別各 5、25、30 項通過；其後修訂的獨立 guard suite 在兩種模式各 7 項通過。最後的 leaf link 不包含 combined unit，並不能視為合併後原址或完整 firmware 驗收；暫存 ELF 均已清除。

本目錄不修改正式來源或其他實驗。重播若任何假設不符即失敗。絕不執行 ELF、模擬 ISA、訪問 target 或網路。

## 明確依賴與固定身分

- **未提交的前回合依賴**：`experiments/v4160-b0b0-record-unit-split/verify.py`，SHA-256 `f7675ad917980ed87cc69ba3c19e486d55698d23d4b86f854078803df8a4adb2`。本驗證器先讀取、雜湊後才執行同一份記憶體 bytes，不透過一般 import 或快取載入。若前回合檔案消失或改變即失敗；這不是自包含實驗。它提供 `split`、`manifest_check`、`facts` 與 `load_pinned`；其程式碼也是信任邊界的一部分。
- 前回合 `facts` 另依賴 `experiments/v4160-b0b0-rela-order-guard/guard.py`，SHA-256 `b21ed6d1909b2cd5b51642fdf3449f5b9ae59a20891ac1f8c28f08eb080045d8`；每次檢查均直接執行通過 hash 的同一份 bytes，缺失或不符即失敗。此額外依賴也是信任邊界。
- 前回合的 `manifest_check` 需要 `src/source-manifest.json` 中唯一 `record-helpers` unit、唯一來源項、`queue-consumer-a0-a5` profile，以及相同的 curated source `src/native/receive/record_helpers.c` 和 origin `experiments/tsl9-record-helpers/src/record_helpers.v1.c` SHA-256 `deebd11bf4d9f852eade96fb581004ae2edbbbc14e3fbd11c5811bcd64e9e2f6`；來源與 origin 的 bytes 必須相等。manifest 整檔並未 pin，只驗指定項及 unit。
- 透過前回合的 loader，使用 `scripts/verify-curated-source.py` SHA-256 `1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832` 的實際 `flags(unit, mode)`；使用 `analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py` SHA-256 `00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141` 解析 ELF。這些依賴均只認指定 bytes，不保證可信或完整。
- candidate 是 `experiments/v4160-b0b0-profile-compat/leaf.c` 的精確複本，SHA-256 `87e2f32124ff79e6e034845c0edb9ed33dc9b3dc96a491cf46eab279433a8884`。參考 BIN 為 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，長 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，base `0x8000`，比較 `[0xb0b0,0xb0ba)`。
- 必須由命令列分別指定**絕對路徑**：Clang SHA-256 `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`、ld.lld SHA-256 `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`。每次 subprocess 前後檢查 hash，每次 timeout 120 秒，非零退出即失敗。工具資源、系統函式庫、標頭等未固定；雜湊前後仍有 TOCTOU 風險，臨時目錄不是安全沙箱。

## 預定實驗

每個 C11、C++17 模式：複製 original unit、移除唯一完整 target 定義得到 split、複製 candidate。original 和 split 使用 manifest 的實際 profile flags；candidate 使用相同語言與 profile flags，再加 `-mcmodel=medany -fno-pic -ffixed-x11 -ffixed-x12 -ffixed-x13 -ffixed-x14`。三份分別編譯。**兩邊**各使用同一 linker `-r --no-relax`：baseline 是 original.o；combined 是 split.o + leaf.o，降低單邊 linker 重編索引造成的誤報。另以同一 linker、相同選項將 leaf.o 單獨 partial link 成 leaf_partial.o，作獨立對照。

以 parser 檢查兩邊函式集合均等於來源集合，baseline、combined、leaf.o 和 leaf_partial.o 的 target 名稱在各自整個 symbol table 僅出現一次，且是 default-visible strong function、獨立 10-byte section。檢查 baseline target 沒有 relocation；對 combined、leaf.o 和 leaf_partial.o 分別檢查 candidate target 恰有 `R_RISCV_PCREL_HI20`（23，offset 0，addend 0）指向唯一 undefined strong NOTYPE `destination`；`R_RISCV_PCREL_LO12_S`（25，offset 4，addend 0）指向該 target section 中 offset 0 的 local NOTYPE HI anchor，且必須是 symbol table 中的同一個 symbol。`destination` 不得由其他 section 引用。combined、leaf.o 和 leaf_partial.o 的未定位 target 10 bytes 須完全相同，防止 partial link 修改 opcode。只有完成以上檢查之後，才從保留項比較排除 target section 及這個明確例外的 undefined symbol；target 本體不是被當成不存在。

由於前回合 `facts` 會排除 target 中的 local symbols，本實驗先獨立作 fail-closed 檢查：baseline 的 target 只允許一個以內、空名且 value/size/other 均為零的 local SECTION symbol，以及前回合 `mapping_kind` 認可、`other=0`、offset 在 `[0,10]` 的 mapping labels；candidate 的 combined、leaf.o 和 leaf_partial.o 同樣如此，但可另外存在且僅存在 LO relocation 精確指向的那個 HI anchor，不能拿 mapping label 充當 anchor。任何其他 target local alias（即使多邊都有）或額外 global/weak 定義都拒絕。mapping labels 不可被 relocation 引用；四邊以 kind、offset、info、other 的多重集合嚴格比較（只忽略編號後綴），因此位移、種類或數量差異均失敗。SECTION symbol 存在與否不作跨物件比較；這是明示的 linker bookkeeping 例外。此 policy 過於嚴格時可能拒絕有效的 linker 產物，不會自行放寬。

前回合 `facts` 以 section 名和符號語義而非 linker indexes 比較保留函式 bytes、所有其他 SHF_ALLOC section、RELA 的 owner/offset/type/addend/符號，以及保留的 named local/global 符號與 relocation 指向符號的屬性。前回合 `facts` 先檢查所有 relocation sections（含空 section 和 target 的 section）：owner section index 必須有效且非零，同一 owner index 最多一個 relocation section，不依 section 名稱判斷，以免 parser 攤平後隱藏 composition 邊界。parser 僅接受 SHT_RELA（type 4），拒絕 SHT_REL（type 9），`facts` 亦拒絕 type 9；合法空 relocation section 不要求兩邊都有。每筆保留 RELA 與其 symbol metadata 配對，不排序，依 parser 讀取的完整順序逐項比較，包括跨 owner／offset 的順序及 duplicates；target section 依既有規則排除並獨立檢查。即使 `-r` linker 只重排不同 site 也會失敗，不能忽略或視為等價；使用者回報外部 guard 抽取後的本機 partial link 比較已通過；不同工具鏈或環境仍不能假定會通過。僅允許其有限的未被引用 mapping-label 數字後綴正規化；若非 target 內容引用 target，會保守拒絕而不是推測等價。

**partial-link 後的絕對 mapping 限定對照**：主程序回報 baseline 有一個未引用的 `$d.69`，combined 有 `$d.68` 和 `$d.2`，均為 local NOTYPE、`SHN_ABS`（`0xfff1`）、value/size/info/other 均為 0；leaf.o 沒有此類項目。先前簡單要求 baseline 和 combined 數量相同而失敗。另回報兩個 partial-link 輸出的 `.comment` 159 bytes 與 `.riscv.attributes` 52 bytes 一樣；這些是外部回報，並非本次修訂的重播結果，也不作為映射歸因的充分證據。

此 checker 對 baseline、combined、leaf_partial.o 只接受名稱完整符合 `$d.[0-9]+`、以上欄位均相同且不被任何 relocation 以 symbol 物件 identity 引用的項目，按 `('d', SHN_ABS, 0, 0, 0)` 作多重集合、只忽略數字後綴；leaf.o 若有此類項目則失敗。檢查 `combined = baseline + leaf_partial` 的多重集合，而非假設額外項目數量。只有這些檢驗過的 symbol 從傳給 `facts` 的 symbol list 排除；其他 mapping label 的特殊或無效 index 均 fail closed。

主程序回報新 replay 的唯一 leaf/leaf_partial retained 差異是 leaf 中 `.riscv.attributes` offset 0 的 local `$d.N`，對照為 leaf_partial 的上述絕對 mapping；兩側 `.riscv.attributes` 的 type `1879048195`、flags 0、size 52、alignment 1，bytes SHA-256 `f2bd85b0ab58609a20dbdef6cc6e3f2dd1a34cdcb554580710aa3819cd24ad71` 相同，`.comment` type 1、size 159、flags 48 及 bytes 亦相同。這些均為外部回報，並非本次修訂的重播結果。

僅在 **leaf.o 對 leaf_partial.o** 的比較，允許投影 leaf 中完整符合 `$d.[0-9]+`、local NOTYPE、size/value/other 均 0、位於非空 `.riscv.attributes` 且不被任何 relocation 以物件 identity 引用的 symbol。投影前要求兩側各有唯一 attributes section：type `0x70000003`、flags/address/link/info/entry_size 均 0、alignment 1、size 非零；比較上述 metadata 和全部 bytes（不比較 linker 可重編的 section index、檔案 offset 或 name offset）。這是逐次兩側直接比較，不將回報的 52 bytes 或 SHA 寫成 pin。來源 mapping 多重集合的數量必須等於 leaf_partial 合法未引用 SHN_ABS `$d.N` 多重集合數量，僅排除符合的來源 symbols；其他 local/global symbols 仍由 `facts` 照原規則比較。此 attributes 例外本身不檢查 leaf.o 的 `.comment` bytes。

**受限 `.comment` 對照**：僅針對由同一 pinned lld、相同 `-r --no-relax` 產生的 baseline、combined、leaf_partial，各自必須恰有唯一且非空的 SHT_PROGBITS（type 1）`.comment`，其 type、flags、size、alignment、address、link、info、entry_size 與完整原始 bytes 三方逐項相等；SHT_NOBITS 即使三方相同也拒絕，避免將 parser 的檔案切片誤當 section bytes。不比較可變的 section index、檔案 offset 或 name offset，其餘目前觀察到的值亦不 pin 為常數。長度不符、缺失或重名均拒絕。

這三份物件中，每份須恰有一個指向其 `.comment` 的 local STT_SECTION bookkeeping symbol，其 `name=''`、`value=0`、`size=0`、`info=3`、`other=0`，且不被任何 relocation 以 symbol identity 引用；缺少、多個或欄位不符均拒絕。此 symbol 保留在傳入 `facts` 的列表中，前回合 `facts` 對此類 section bookkeeping 符號仍按原規則處理。

除此之外，指向 `.comment` 的每個 symbol 均須為完整匹配 ASCII `$d.[0-9]+`、local NOTYPE（info 0）、value/size/other 皆 0，且不被任何 relocation 以 symbol identity 引用；其他符號（包括 global 或任意 alias）一律拒絕，而非依名稱一概忽略。只正規化數字後綴，依其餘全部限定欄位比較多重集合，要求 `combined = baseline + leaf_partial`，且 **leaf_partial 恰有一筆**；因此 combined 與 leaf_partial 同時多出一筆也不能通過。這是本地實驗的嚴格假設，而不是推導出的 linker 通則，若不符即停止而不猜測。

完成上述三方 section、symbol 與數量驗證後，才在 baseline/combined 的 `facts` symbol list 投影這些限定 mapping；其餘 retained facts 完整沿用前回合規則與既有明示例外，不能投影額外 global 或任意 alias。獨立的 leaf.o/leaf_partial `facts` 比較保留兩側 `.comment` symbols 按原規則比較，因為未 partial link 的 leaf.o 不屬於此例外；不檢查 leaf.o 的 `.comment` payload。此對照只觀察受限形狀和數量，不證明各 symbol 的來源身分或語義。

leaf.o 和 leaf_partial.o 除逐項檢查 target 形狀、bytes、兩個 relocation、anchor 與 mapping labels 外，還以前回合 `facts` 比較保留 allocated sections、非 target relocations、函式集合和其他 local/global symbols，包含 undefined `destination`；分類不同即停止，不猜測或額外排除。這僅是限定的同工具鏈對照，即使通過也不證明符號來源身份或語義、真實 runtime 地址或用途，不修改前回合驗證器。

除上面明確檢查的 sections 外，非 allocated section payload、file/section bookkeeping 符號並不作完整比較；前回合 `facts` 的有限正規化和排除仍然適用，這不是所有 metadata 的等價證明。baseline 與 candidate 的未定位 target bytes 刻意**不**相互比較：candidate HI/LO relocation 尚未實現，不能用它們判定原址 bytes。leaf.o、leaf_partial.o 與 combined 間的 bytes 對照只驗證 candidate 未定位 bytes 相同，不證最終原址值或行為。

每個模式的 partial-link `compare` 成功後立即報告 `partial-link selected facts match`；final 檢查成功才另外報告 final leaf reference bytes match。後者失敗不撤銷前者的有限觀測，也不代表整個模式通過。

最後另一個 linker script stage **只輸入 leaf.o**，以 `KEEP` 把 candidate section 固定到 `0xb0b0`，不納入 split 或其他 objects；`--no-relax --defsym=destination=0x2000beeb`。script 不丟棄其他 sections，包括 linker bookkeeping sections；final 檢查仍拒絕任何額外非空 allocated section、任何 named undefined symbol 或任何 relocation，檢查指定函式與 absolute destination，並將 10 bytes 和 hash-pinned BIN 的原址視窗比較。它不窮舉其他已定義 symbols、不比較所有 section metadata 或完整 binary。destination 是人工提供的 witness，不是已證明的正式資料 owner；此 final ELF 不代表 combined 的最終整合布局。

## 僅合成測試

在 repo 根目錄：

```text
python -I -S -B experiments/v4160-b0b0-partial-relink/test_verify.py
python -I -S -B -O experiments/v4160-b0b0-partial-relink/test_verify.py
```

這些測試載入 hash-pinned 前回合 Python，但只傳入合成物件，不讀 ELF、不呼叫工具、不執行 target。合成測試不能證明 parser 對真實 linker 產物的行為，也不能保證 linker script 可用。

## 離線重播

從 repo 根目錄，以明確絕對路徑提供匹配工具，例如：

```text
python -I -S -B experiments/v4160-b0b0-partial-relink/verify.py --clang "C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe" --lld "C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\ld.lld.exe"
```

所有複本和工具產物只存在本目錄底下自動清理的臨時資料夾；不生成收據。即使本次通過，也僅是限定環境下所列靜態觀測，不證 C 型別／private register ABI、行為、呼叫者、資料 ownership、實際硬體或整體 firmware 的等價性。leaf 宣告 `uint32_t(uint32_t)`，原本 private region 為 `void(void)`；同名不構成類型或 ABI 證明。
