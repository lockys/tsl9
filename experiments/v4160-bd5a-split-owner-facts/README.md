# BD5A owner split：離線觀察，未證等價

**結論：不可發佈 split/等價或跨 owner 可用的主張。** 本目錄可供審閱的結果僅是有界 ET_REL 觀察；probe 刻意以非零退出，並非 acceptance gate。未連結新 carrier/candidate、執行目標、模擬、安裝、連網或燒錄，未修改正式來源、其他實驗或 receipt。

## 重播與實際差異

`normal.json`、`optimized.json` 為本機 fresh replay 的完整觀察：輸入 hash、實際八次 compiler argv/include、object hash、每個 retained section 的欄位和 bytes、每個 ordered RELA 的原始 index 及語義 target、完整 symbols 和 addrsig raw/index/link，以及完整 actual carrier 的 BD5A incoming 和新編譯純 C ET_REL。兩種 Python 模式 C11/C++17 均得到以下結果；`-O` 是 Python 最佳化，**不是**更改 C profile。輸出中的臨時路徑不再存在。JSON 檔保存精確 raw diff，不把 raw index/link 的變化當成相等。

* 單純精確刪除 BD5A 一個完整定義；原 section `.text.tsl9_record_dispatch_provider_bd5a` type 1、flags 6、align 2、size 10，bytes `97070020a38ca71a8280`，對應 pinned BIN offset `0x3d5a`。split 沒有該 section 或 symbol；原 symbol index 132，GLOBAL FUNC `info=0x12`、size 10、owner 該 section。它不是在此 owner 中變成 UND；owner 原/split 均無指向 BD5A 的 incoming RELA。
* 每邊 100 個 retained 非結構型 sections，包括 99 type 1 和一個 RISC-V attributes section：名稱、type、flags、align、size、address、entsize、link、info 和 bytes 均相同。此比較排除 NULL、STRTAB、SYMTAB、RELA 和 `.llvm_addrsig`，後三者分開記錄；不聲稱完整 ELF bytes 相同。
* 各有 71 個 RELA section、79 筆 ordered entries。按 section、原順序、offset/type/addend 及 target 的 name/value/size/info/other/owner 比較無語義 diff；但 **71 個 RELA section 的 raw symbol index 或 sh_link 確實改變**，`rela_raw_index_or_link_diff` 不隱藏它們。這是指定兩物件的觀察，不證 link/relax 語義或同樣 target 必然有相同最終地址。
* 全部四種物件（original、split、carrier、candidate）均要求 ET_REL `e_entry == 0`，`.llvm_addrsig` 的 `sh_addr == 0`。`.llvm_addrsig` 非空：original type `0x6fff4c03`、flags `0x80000000`、align 1、size 174、sh_link 175，97 entries；split 相同 type/flags/align、size 171、sh_link 174，96 entries。**兩側 raw payload 和每一筆原始 ULEB/index 均記在 JSON**。原 index 132 的 BD5A entry 刪除；其餘 96 筆的 symbol 語義與順序相同，但索引和 raw bytes 有變。這僅是以最短 32-bit ULEB 解碼的受控物件觀察，不是格式規範或 ICF 等價證明。
* 完整 symtab 為 215 → 213 筆，除了消失的 GLOBAL FUNC、其 `$x.23` mapping symbol、暫存 source file symbol 名 `original.c` → `split.c` 外，後續 mapping symbols 的編號/名稱也發生變化；完整兩邊逐筆存檔。不要只看 symbol count。

## Actual carrier 與純 C：尚未結合

額外使用 `action_dispatch.c` 及其 pinned spec/manifest profile 真編譯完整 carrier，不是手造 caller。probe 分別對 C11/C++17 精確核對且只允許這三個 incoming RELA 指向 carrier 中 index 513 的 BD5A：`.text.tsl9_record_dispatch_block_15e5e` offset 18、`15e74` offset 12、`15e84` offset 12，均 type 17、addend 0；target 必須 name 精確、value/size/other 全為 0、GLOBAL UND NOTYPE（info `0x10`）。三處 source 各要求對應函式內唯一精確 `jal zero`、`norvc` 及 `.reloc ... R_RISCV_JAL`。BIN 偏移為 PC 減 `0x8000`，實際讀取各 word 並解碼 JAL opcode `0x6f`、rd `x0`、target PC `0xbd5a`：

| section / offset | PC | BIN offset | BIN word（little-endian bytes） | ET_REL placeholder |
|---|---:|---:|---|---|
| `15e5e` / 18 | `0x15e70` | `0xde70` | `6f50bfee` | `6f000000` |
| `15e74` / 12 | `0x15e80` | `0xde80` | `6f50bfed` | `6f000000` |
| `15e84` / 12 | `0x15e90` | `0xde90` | `6f50bfec` | `6f000000` |

三個完整 carrier section bytes 亦逐 byte 對照 pinned BIN 同一區間，唯 relocation word 必須為 `6f000000`；JSON 保留兩側完整 bytes、word、opcode、rd、PC、BIN offset 和 source line。ET_REL placeholder 的解碼 target 是自身 PC，非已連結 target。這是 **action_dispatch 一個物件內**的實際未定義引用；`src/native/receive/record_field_helpers.c` 亦有 BD5A caller（`ed74`），本次未編譯或納入 incoming inventory，不能由這三筆推論全部 callers。不能把它當作 owner split 的 FUNC→UND 轉換，也不能據此斷言連結後 target metadata 或 ABI。

已驗證過的獨立 `experiments/v4160-bd5a-symbolic-c/candidate.c` 此次亦在兩語言重新編譯，明確使用 medany、固定 x11–x14（**不是原 owner profile**）；probe 鎖定未連結 `.leaf` 的 10 bytes `970700002380a7008280`、section metadata 和全部兩筆 RELA：offset 0 type 23 HI20 對 GLOBAL UND NOTYPE `record_flag_bd5a`，offset 4 type 25 LO12_S 對 `.leaf` local `.Lpcrel_hi0`，addend 均 0，並核對 target metadata 及 `candidate` FUNC。該實驗曾對人工 ABS witness 和原址有界匹配；此次沒有重跑其 link，不把既往結果冒充本次新證據。

下一步的**設想，不是已完成的驗證**：先制定並驗證符號映射：candidate 定義的是 `candidate`，carrier 和其他 caller 引用的是 `tsl9_record_dispatch_provider_bd5a`；兩者名稱不同，直接連結不會自動解析，必須明確且可驗證地映射，並檢查 symbol type、ABI 及所有 unresolved/duplicate 定義。接著保留完整 carrier 及其 owner provenance，制定不盲目 discard 任何 reference 的 selected-section/link 規則，並另行納入 `record_field_helpers` 等其他 caller；在隔離環境以 pinned linker/no-relax 把真正 carrier 和新純 C candidate 放到原址，逐一驗證三個 action_dispatch 呼叫位置及其他已識別 caller、linked bytes 與 BIN、所有符號/relocation、布局/重疊和 undefined；對目標資料地址 `0x2000bf13`、leaf/caller 位置和錯誤 target 作獨立負對照。人工 ABS witness 只能測編碼，不能證明真實 data owner、RAM 狀態或別名；仍要獨立證明 calling convention、寄存器/clobber、堆疊、控制流、跨 owner data 與整體 image。未完成前不能將這個設想稱為可發佈實作。

## 方法、重播、限制

使用 `probe.py` 中的 SHA-256 固定 BIN、正式 owner 與 carrier、兩者各自真實 origin source、兩個 spec、兩個 manifest、reader、純 C source、NDK Clang 和 `stdint.h`；實際讀取並逐 byte 比對 origin 與 curated，核對 manifest origin 路徑、origin/curated hash、build manifest、spec 與 profile/flags。實際由同一 source bytes 建立 original 和 split 暫存副本，僅刪除一次精確函式；兩語言編譯完整單元。額外加 `--no-default-config` 和 `-H` 以禁止 Clang 預設 config 並核對真正 include trace；這兩項不是原 spec flags。記錄的 Python/OS/DLL 不固定，hash pin 不代表供應鏈可信；假設執行期間無並行替換。ELF reader 僅針對受控 Clang ELF，不是惡意 ELF 的完整驗證器；不覆蓋所有結構性 metadata 或 linker 行為。

Windows、已有相同 pinned 輸入及工具，從 repo root 執行：

```powershell
$py = 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe'
& $py -B experiments/v4160-bd5a-split-owner-facts/probe.py
& $py -B -O experiments/v4160-bd5a-split-owner-facts/probe.py
& $py -B experiments/v4160-bd5a-split-owner-facts/test_probe.py
& $py -B -O experiments/v4160-bd5a-split-owner-facts/test_probe.py
```

本機前兩項都 exit 1（輸出 observation 後拒絕未證等價），後兩項各 16 tests、exit 0、無 skip，log 在本目錄。測試 runner 預先比對明列的 16 個完整 test ID set，執行時記錄 `startTest` ID multiset，要求各一次、testsRun 16、成功且無 skip；負例自測 empty、missing、duplicate 和 skip 的拒絕。對三處 C/C++ raw ELF 將 `6f000000` 改成 `ef000000`（JAL rd=x1），要求以 rd 檢查拒絕，並逐 byte 變異完整 section；source 的缺失、重複和 `jal ra` 亦拒絕。測試 fresh 編譯；對兩個 origin 各測缺失與更動，對 C/C++ 各自以 raw ELF 變異 carrier 每一 incoming 的 offset/type/symbol/addend/section 及 target metadata，candidate 的每個 leaf byte、section/RELA 欄位和 target metadata，以及各物件的 e_entry/addrsig sh_addr，均要求拒絕。另對原/split 單側變異 header、retained section flag/byte、RELA type/addend/order、relocation target symbol metadata、addrsig payload/link/size，要求解析拒絕或觀察差異。這些有限負例不證 parser 完備，也不證最終 ELF 或跨 owner ABI。工具缺失、hash、include、編譯或 parser 不符均非零；即使觀察符合，probe 仍非零，不得將測試通過誤讀為 split 等價。
