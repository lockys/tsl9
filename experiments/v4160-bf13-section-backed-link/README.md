# BF13 section-backed 局部連結見證

**結果：局部靜態連結通過；不是原始資料 owner、完整 ABI 或 RAM 同步證明。** `__tsl9v4160_ram` 是既有 reconstruction 的人工 address-model carrier，並非從原 firmware 還原出的真實資料宣告。沒有執行 target、模擬、燒錄、安裝或網路。兩個 leaf 是獨立純 C；startup reconstruction 本身含既有 inline asm，並未聲稱它是純 C。

## 先前靜態檢查

- `experiments/tsl9-v4160-startup/src/startup.c` 定義 `uint8_t __tsl9v4160_ram[35160]`，alignment 4，放在 `.bss.tsl9v4160.ram`；`layout/component.ld` 將其 NOLOAD 放 `0x20004000`，並 assert size 35160 (`0x8958`)。
- 原 BIN 基址模型 `0x8000`，`0x186aa` 的 `auipc gp,0x1ffec`、`0x186ae` 的 `addi gp,gp,-1706` 求得 `0x20004000`；`0x186c2` 起複製 128 bytes 到 gp，`0x186de` 起從 gp+128 清零至 `0x2000c958`。`0x20004000 + 0x7f13 = 0x2000bf13`，在此推定清零區之內。這是 reset 地址／範圍的靜態對應，不是實際執行或 owner 證明。
- 初次離線反組譯使用 tool-index 的 `C:\Users\locky\Tools\radare2\bin\r2.exe`（當時 SHA-256 `cf307a66636960527e1511d00d2be6484b3b45929bf49f3d0923b24b13e17e58`），命令 `r2.exe -q -a riscv -b 32 -m 0x8000 -c "s 0x186aa; pd 24" <pinned BIN>`。可重播的 probe 不依賴 r2：它直接核對原指令 bytes、地址算式和完整 138-byte reset。

## 見證與驗證範圍

`probe.py` 驗證 hash 後快照**完整** `startup.c`、`startup.h`，以 C11/C++17 各自編譯完整 ET_REL，再對每份使用 LLD `-r --no-relax --gc-sections -u __tsl9v4160_ram`。完整 reset section 138 bytes 與原 BIN 相等，14 個 relocation 的 section、offset、type、target、addend 均核對；每個 target 另核對 parsed symtab 的 section、value、size、binding/type（info）與 visibility/other，包括 null symbol 與全部 LO anchor 的 reset section 和偏移。擷取前後 RAM section 的 type=NOBITS、flags=WA、size=35160、align=4 及其他列出的 section metadata 相等；其非 SECTION 成員 symbol 的 name/value/size/info/other 相等，RAM section 無 relocation。GC 結果只有一個 alloc RAM section、沒有 relocation/undefined，並檢查 GLOBAL OBJECT carrier、gp 和 bss_end。重建 source 自帶未使用的 ABS `__tsl9v4160_sp_address`；它不是本實驗的 code 或 data 主 witness。

兩份原有候選 source 分別完整編譯成獨立 ET_REL，使用既有正確 `-D` 函式／資料符號映射；檢查 10-byte 原始 section、GLOBAL FUNC、唯一 undefined `record_flag_bf13`、HI20 和各自 LO12_S/LO12_I 的 anchor、symbol、offset、type、addend。setter profile 固定 x11–x14；getter 不固定；兩者使用 medany、`-mno-relax -Oz`。兩個 profile 的機器碼相符不證明跨呼叫 ABI。

最終 link 使用固定原始 PC `0xbd5a`、`0xbd64`，及 `0x20004000` 的 NOBITS；linker script 在 RAM output section 內設定 `record_flag_bf13 = __tsl9v4160_ram + 0x7f13`。最終檢查 alias 的 section index 是 RAM section 而**不是 SHN_ABS**，carrier 是 GLOBAL OBJECT 且仍在該 NOBITS；僅有兩個 leaf 與一個 RAM alloc section、無 PT_LOAD、無 undefined、無 relocation、無額外 global。原 BIN 原址各 10 bytes 均逐 byte 一致：

| leaf | BIN / linked bytes |
|---|---|
| BD5A | `97070020a38ca71a8280` |
| BD64 | `170500200345f51a8280` |

不是整個 firmware 的 final ELF；此 final link 沒有 `--gc-sections`，不能假設未來 final GC 會保留 carrier、alias 或 leaf。上面的 GC 僅指獨立的 carrier 擷取步驟。本目錄 `elf.py` 起初從未提交的 `experiments/v4160-bd5a-bd64-toggle-gc-link/elf.py` 逐位元複製，現已補強 symtab 連結的字串表及 section-name 字串表類型檢查，**不再與原副本逐位元相同**。目前 SHA-256 pin 為 `25a6280fa39c973318d90e47ffc12bbc8fc8068ab68f8c0bdda999d89b35a981`；probe 讀取本目錄副本，驗證該 pin 後直接執行所讀 bytes，不再讀取來源路徑。這是 bounded reader，不是任意不可信 ELF 的完整安全驗證器；未證明 GC addrsig 的一般 linker 語義，亦未證明原資料的初始化值、物理 SRAM 或執行狀態。

## 測試與重播

各語言正例 1 個、負例 **19+6=25 個**。原有 14 個強制負例：RAM base +`0x1000`、offset +1、缺 provider、重複 carrier、額外實際 object；對**實際 ELF 原始 bytes**改寫 section type、leaf code、program header PT_LOAD、alias SHN_ABS、各 leaf 的 relocation addend 和 symbol index、carrier size。另有 3 個 reset anchor raw symtab bytes 負例（value、section index、type），重新 parse 並要求確切 `full reset target attributes at 60`；前後均重跑未修改的正例 gate。另測 raw `-I` 注入與環境 include 注入的 trace 拒絕；環境負例的攻擊控制刻意移除 `-nostdinc` 和指定 `-isystem`，實際命令在污染及清理後環境均須通過 trace。錯 base/offset 的兩個 leaf 都必須與 BIN 不同；額外 object 成功 link 後由 verifier 拒絕，缺 provider/重複 carrier 由 linker 拒絕。新增 6 個負例分別針對真實 GC carrier ET_REL 和 final ET_EXEC 各自修改 raw bytes：symtab 的 `sh_link` 所指 section type、section-name string table type，以及將原 local symbol 改名為現有 `__tsl9v4160_sp_address` 並偽造 global binding。每例以獨立隔離 Python subprocess 執行 reader 和對應 gate，要求非零 exit 且最後診斷精確匹配（分別為 `symbol string table type`、`section name string table type`、`GC globals`／`unexpected final globals`）；各組修改前後均重跑原 ELF 正例。global names 用 multiset 比較，所有允許 global 的 value、size、info、other、section 亦受檢查。測試全部內嵌 probe 的明確矩陣，使用 exception 而非 Python `assert`，無 skip，probe CLI 拒絕所有參數，wrapper 檢查完整名稱集合及新增例子的確切原因。

```powershell
$py = 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe'
& $py -I -B experiments/v4160-bf13-section-backed-link/test_cli.py 0
& $py -I -B -O experiments/v4160-bf13-section-backed-link/test_cli.py 1
```

`-I` 忽略包括 `PYTHONOPTIMIZE` 在內的 Python 環境變數；wrapper 以 exception 精確檢查自身 `sys.flags.optimize` 等於指定的 0 或 1，並以相同隔離 flags 執行 probe，精確檢查 JSON 的 `python_optimize`、exit、stderr 和矩陣後，將原始 stdout 以 UUID 檔名及 exclusive-create 寫入 receipt。這是 probe 的 runtime 自我報告，不是獨立驗證執行環境的證明。

補強後兩模式各自執行的輸出（wrapper 均 exit 0；每次 2 正例、50 負例，兩份 receipt 路徑不同且未覆蓋）：

```text
PASS python_optimize=0 exit=0 languages=c11,c++17 negatives_per_language=25
receipt=normal-opt-751a72d763fd445dbd2781d8bcfea52b.json sha256=23f7fc3746ad9d2538bb944c07958d93bda7bce6e2deec2b776a40bbb64e8e51
probe_sha256_observed=27815d6554b6a2f20cd83fe0c87fd790609e2db77de259002930142b88bb5872
PASS python_optimize=1 exit=0 languages=c11,c++17 negatives_per_language=25
receipt=optimized-opt-9ef8445b694b450e8cf54e3d5604fc2b.json sha256=2977c670fa4996dfed3e23f3476be4a777477cbcf079bd3da141cbadd080c0af
probe_sha256_observed=27815d6554b6a2f20cd83fe0c87fd790609e2db77de259002930142b88bb5872
```

以下是補強前以本目錄 reader 執行的歷史輸出（wrapper 均 exit 0；各 2 正例、38 負例）：

```text
PASS python_optimize=0 exit=0 languages=c11,c++17 negatives_per_language=19
receipt=normal-opt-8c6b572cab2a4e0aaebcc871369981d1.json sha256=9dd87d99a8d943d10afc58990bb0196a01daae945db5dc0deee1a5118485e118
probe_sha256_observed=6ad4ccc85c8a680ba768db07a0289de51f6eb5a94e5e86793737b04452d41146
PASS python_optimize=1 exit=0 languages=c11,c++17 negatives_per_language=19
receipt=optimized-opt-cb24b567a4244cff87acd2f25be6a2ac.json sha256=34c3fe3fb353e27a8b91987d28a7b4f0760e5d3b9df1891542d6c76c935b238b
probe_sha256_observed=6ad4ccc85c8a680ba768db07a0289de51f6eb5a94e5e86793737b04452d41146
```

以下是改用本目錄副本**之前**的歷史輸出；其 receipt 記錄的是舊 reader 路徑及當時的 probe 路徑觀測 hash，不能當作目前版本的執行證據：

```text
PASS python_optimize=0 exit=0 languages=c11,c++17 negatives_per_language=19
receipt=normal-opt-2449de8ce10343f2afb5cb0033cef054.json sha256=2b358e955802dfeda780df83ef80820c79765ac99d2e9c18defa9bbb82b0e9e6
probe_sha256_observed=6849ee7996cd3c9b1bd2991f3385091a072705ee9e3096d929f094f65c35aa47
PASS python_optimize=1 exit=0 languages=c11,c++17 negatives_per_language=19
receipt=optimized-opt-6aab26c417794cf9b9f0ac2f10657ef1.json sha256=1fa65eb8b820a1d55d098ff1e05ca7776441e99bf3f288cc0cf28288ac6dba56
probe_sha256_observed=6849ee7996cd3c9b1bd2991f3385091a072705ee9e3096d929f094f65c35aa47
```

先前 `normal-p2-14d0be0fe0884aae8d624f11af9e834a.json` 和 `optimized-p2-eb19cd42c97a45c6a471a07f83138eed.json` 等舊 receipt 不含 `sys.flags.optimize`，**無法僅憑舊 receipt 獨立確認當時的 optimization level**，檔名或舊命令記錄也不能取代此證據。所有舊 receipt 保留為歷史記錄，不代表目前版本，絕不覆寫。每次只在本實驗下新建臨時目錄，成功後清除；`scratch/` 是最初完整 source/GC carrier 的人工檢視產物。`-B` 禁止寫 pyc；reader 從 hash 驗證過的 bytes 直接 `compile`/`exec`，不 import 本地 pyc。

source、header、layout、兩個 leaf、BIN、bounded reader、Clang、LLD 和 Clang 的 `stdint.h` 依腳本 SHA-256 檢查，不下載、不 fallback。每個 Clang 命令使用固定 resource-dir、`--no-default-config`、`-nostdinc` 和固定 `-isystem`；子程序環境採 allowlist，排除 `CPATH`、`C_INCLUDE_PATH`、`CPLUS_INCLUDE_PATH`、其他 include 變數及 Clang 的環境參數注入。`-H` 記錄實際 include trace，嚴格只允許預期 startup.h 和經 hash 檢查的 resource `stdint.h`，leaf 和 extra 不允許任何 header。`-H` 為編譯時觀測，不是安全 sandbox。

receipt 的 SHA-256 是 wrapper 寫出的原始 stdout bytes 的 hash；receipt 的 `pins` 是 probe 的自我報告，不是獨立的來源或執行環境證明。`probe_sha256_observed` **僅為執行時對腳本路徑讀取的觀測 hash**，不能證明 Python 實際載入或執行的 source bytes；路徑可能在載入後被替換。source/header 雖先驗 hash 再寫入快照，編譯器仍從快照路徑讀取，可能在驗證、寫入與編譯之間被替換；工具、resource header 與所有 runtime 路徑同樣存在檢查後替換（TOCTOU），`-H` 及再次 hash 也不能消除此風險。依賴本機在執行期間無並行替換；Python、OS、DLL 和其餘工具依賴未全 pin，hash 不保證供應鏈可信。
