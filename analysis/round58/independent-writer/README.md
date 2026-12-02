# R58 critical provider writer：獨立靜態證據

本包的來源基線為實際 **R57，319 files／225 C/H/PS inputs**，manifest `f62bb982ff840bfeb212910ce1dcf40ddc482df941ec219a67844cc0c0b55c45`。未修改產品或舊封存，未執行／模擬原始或重建 target，未連網或接觸硬體。最初問題只看現有 26 native sources；新公開 reference 支持必要擴充後，父流程明確核准原始 code `19736..1986A` 與 `18E5A..18E78` 共 338 bytes。沒有讀取其他 callee、initialized data、version／identity 內容或 opaque payload。

## 關鍵結論

**GP+384 的具體 writer 已找到。** [prefix-evidence.json](prefix-evidence.json) 獨立讀取指定 `19736..19744` 的 14 bytes，逐欄解碼五條 RV32/RVC 指令：

1. `19736`：`a5 = 20000000`。
2. `1973A`：從 `20000008` 讀 4-byte word 到 `a5`。
3. `1973C`：`SP -= 96`。
4. `1973E`：將 `s0` 寫到新 SP+88；不改 `a5` 或 GP。
5. `19740`：將同一個 `a5` word 寫到 GP+384。

兩次存取之間沒有 ROM／外部呼叫；若進入時 GP=`20004000`，目的地就是 `20004180`。**這證明 RAM8→GP384 的搬移路徑，沒有證明 RAM8 的值、建立者、callability、ROM 實體或 ABI。** R57 的「RAM8 只有 synthetic control」是當時 26 native source 範圍的正確觀察，本輪新 admission 已新增原始 writer 證據；不改寫舊封存。

RAM0／RAM4 的 writer 仍未在限定來源或這兩個新增函式中確認。ROM `40000`、外部／未重建函式及未知傳入／載入指標仍可能提供它們，不能用本輪陰性 search 排除。

## 651 個未解析 store 的實際深化

[writer-evidence.json](writer-evidence.json) 的新 recognizer 精確重現舊範圍：26 sources、247 asm blocks、831 store sites＝180 legacy-resolved＋651 legacy-unresolved。新增 SP、`mv/add/addi`、AUIPC/LO、原 numeric symbol 及 linker `la` 的有限地址式後，原 651 分為：

| 分類 | 數量 | 能說明與不能說明的事 |
|---|---:|---|
| stack-relative expression | 426 | 找到相對 entry SP 的位置；77 筆跨 opaque call、155 筆跨 label/branch，保留 caveat。不是實體 SP／stack capacity／不可 alias 的證明。 |
| original numeric symbol／linker-relative | 109 | 107 筆來自既有 numeric identities，2 筆為 reset copy/zero 的 linker 地址。只用原值作條件式分析，未替新版 final link 綁地址或配置 storage。 |
| base 仍未知 | 116 | 包括 raw argument、loaded pointer、動態索引或 unsupported expression；沒有補上猜測值。 |

舊 26 sources 的固定地址式沒有得到 GP384、RAM0、RAM4 的 store 或 partial-overlap candidate。這只界定該 recognizer 的結果；它不是 CFG、callee-saved retention 或實際 provider 的排除證據。`startup_clock.c` 的 native C volatile-write callback 是參數化 memory provider，並不在 inline-asm 的 831 筆 store 清單；其實體呼叫／參數限制也不能靠這份清單證明。

尚未解出的 116 筆主要分布於 `8518` raw destination writer（19）、`18ACC` parameterized CAN capture（16）、`19944` raw copy（12）、`18804` CAN registers（10）、mailbox `189F8`（8）、timer schedule（8）；完整各函式數量及 source line 均在 JSON。這些需要現有 caller 的 raw base／索引條件或 provider 證據，不能一概視為不會碰到 critical cells。

另外確認：reset 的 zero loop 若使用原 Runtime BSS `[20004088,2000C950)` 綁定並正常執行，會把 GP384 清零；這是 **conditional zero initialization**，不產生可呼叫的 provider pointer。RAM0／RAM4 不在該原範圍。LLE 的 indirect callback 會收到 `a1=GP+384`，這是地址交付證據，也沒有證明 callback 會再寫該位置。

## 完整 HAL 與 helper 的限定 contract

[hal-contract.json](hal-contract.json) 對核准的 338-byte raw code 與父候選 metadata 逐指令對齊，獨立解碼 control edges／AUIPC pairs；共 **106＋12 instructions、6 pairs、2 JAL rd1、3 failure self-loops**。

- 完整 HAL 為 `19736..1986A`，96-byte frame，最後還原 RA／s0 後執行兩個 MMIO stores，再 SP+=96／RET。`1975C`、`19834`、`19844` 的 failure loops 均保留。
- 六個 pair targets 為 `1A7A0` address-only version reference、`2000418C` numeric heap reference、`194EE/19512/19544` opaque callback-address references，以及現有 `1950C` 共體 callback。沒有讀這些地址的內容或追加 callback body。
- ROM slot `4003C`、`40048`、`400A4` 均維持 fresh load／原始結果 gate。`40048` 的 raw `a2=64` 沒有升格為已證 64-byte clear ABI。
- `19808` 對 `18CAA` 的呼叫維持 opaque；後面的明確六次 byte loop 從 SP+8..13 複製到 SP+40..45。只記 code 的 source/destination／長度，未讀取身份值或重建 identity reader。
- `2000418C` 與 raw halfword `0x7000` 的條件 byte-unit endpoint 是 `2000B18C`，恰與現有 BLE state original base 相同；參數單位、allocation、ownership、capacity 都未因此成立。
- `18E5A..18E78` 的兩個分支是 fresh W32 RMW `40021014`：a1 非零時 OR raw a0，為零時 AND bitwise-NOT(raw a0)。它不是由本段可證的 IRQ priority 設定。HAL 以 `(a0=64,a1=1)` 呼叫它。

這讓 GP384 的依賴更精確地縮為 **RAM8 的來源與有效性＋進入時 GP／stack／ROM contract**；沒有消除 RAM0／RAM4、ROM handoff 或最終 linker／實體硬體缺口，也尚不構成可燒錄 BIN。

## 獨立 native 建置與封存

父 C/H／最後修正的 verifier 已凍結後，三檔 exact-copy 到本包 `model-root/experiments/tsl9-contract-model`，在自己的 build 跑 C11／C++17 unit producer。兩語各 actual exit0／2256 bytes，SHA256 都是 `f53fac06b21cf6282eeda7b3390282f6e75eca49467ce7f7088bc01b6f58dc9f`。沒有在父 stage 或 destination build 執行命令。

[native-audit.json](native-audit.json) 再以獨立 ELF parser 核對一個 public entry、7 個 UND、14 個真 reloc（2×type17、6×type23、6×type24）、兩個原始本體的非重定位 bytes，以及每個 LO 對自己的 HI anchor。`1950C` 是 UND 形式的現有 shared alias 引用，unit 沒有複製它的本體。三個 failure loops、GP cache、96-byte frame、六次 byte copy、raw64 operand、ROM 結果 gates 及最後 MMIO 順序都由完整非重定位 byte equality 覆蓋。兩語都沒有 allocated writable section，也不是 ET_EXEC／BIN。

父最初 GREEN receipt 的 generic 統計曾誤列 4 jumps／2 pairs，後來僅 verifier 統計欄位修成實際 2／6；本包使用最後 verifier，沒有把舊統計當證據。父 RED metadata 的兩個失敗本體也只讀保存其來源 hash；沒有冒稱本包重跑了 RED。

`audit_writers.py` 只讀已交付來源；`audit_prefix.py` 只讀明確 14-byte 子窗口；`audit_hal_contract.py` 只讀兩個核准 code ranges。這兩個初始 code-only passes 的完整映像身分來自固定 metadata；後續依父明確要求，另將 76800-byte fixed Runtime **opaque exact-copy／hash** 到自己的 model-root 供 native verifier 使用。沒有解碼額外原始函式、initialized data、version／identity 或 opaque payload；該 raw copy 和 generated build objects 不列為交付的 non-generated files，但 hash 受收據保護。

`final_audit.py` 不重跑 producer，核 live R57 全部 319 members、固定三 source、所有 metadata／工具／物件 hashes，以及本包 16 個 non-generated files 後一次寫入 [final-audit.json](final-audit.json)。封存 phase 為 **R57 live，R58 尚未 product-copy**；封存後不再修改本包。
