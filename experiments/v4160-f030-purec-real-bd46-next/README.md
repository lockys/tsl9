# F030 純 C / real BD46 離線後續實驗

**結論：沒有找到符合原址 18 bytes 或 F030 私有機器狀態 ABI 的純 C leaf。** 這裡的兩個無 inline asm、無 opaque、標準 C/C++ 程式是有界假說，不是已證可替換的 owner。`completed` 表示實驗與負向檢查完成，**不是** byte-equivalence 成功。

## 證據及邊界

BIN base 假設 `0x8000`；`0xf030..0xf038 = 23059400efc03fd1`。依 instruction 解碼是 `sb s1,10(s0)`；`jal ra,0xbd46`，回傳地址 `0xf038`。spec 的 F030+4 明列 type 17 `R_RISCV_JAL` 及 target，formal owner 同樣明寫該 relocation。前塊 F016 保存 s0/s1/ra、`sb a1,9(s0)`、把當時的 a0 複製到 s1，呼叫 EE9A 後才到 F030；不能把 F030 當成以 a0/a1 接收 base/value 的一般函式。BD46 的 real owner 是 `auipc a0,0x20000; addi a0,a0,0x1cb; ret`，原址把 `0x2000bf11` 置於 a0；它不消耗 a1。F038 隨後使用 a0 寫 byte，然後恢復原 stack/saved registers、設置 a1 等並跳走。這是靜態指令及 formal owner 足跡，不是硬體行為或 RAM owner 證明。EE9A 的副作用及 private ABI 未在本次證明。

`leaf.c` 只建模抽象 store，純 C leaf；它沒有對 BD46 的呼叫 relocation，GC 連同 provider 丟棄，所以**不是完整 F030**。`candidate.c` 以顯式 base/value 參數建模 store，然後呼叫 real BD46；它在 C 原始碼層不是 leaf，僅是比較用的 state-adapter 假說。兩者的 C ABI 輸入與原始 s0/s1 不同；`void` 宣告也不表達 provider 的機器 a0 結果。標準 C 不提供以原有 s0/s1、現存 stack/ra 及指定 PC continuation 作入口的機制；因此這些候選不能視為原始 ABI 等價，亦不能據此改 formal owner。

## 實際重播結果

Windows NDK clang 18.0.2 / LLD，formal `queue-consumer-a0-a5` 的 C11、C++17 兩種完全相同；完整 provider 用原檔及 formal profile 編譯，檢查真實 GLOBAL FUNC ET_REL 定義及無 provider 內 relocation。C 額外的隔離旗標 `--no-default-config -nostdinc`（provider 還有 `-isystem` 和 `-H`）不是 manifest profile。LLD 選區使用 `--gc-sections --no-relax --discard-all`、F030 entry、固定 provider `0xbd46`、caller `0xf030`；沒有 ABS fake、`--defsym` 或忽略 unresolved。只解析選中子圖。

| 候選 / profile | caller ET_REL | final caller @ F030 | 結果 |
|---|---|---|---|
| store leaf / formal | `2305b5008280`，無 call relocation | provider 不可達且被 GC | 僅 store，非完整圖 |
| adapter / formal | `2305b5001703000067000300`；+4 type 19 `R_RISCV_CALL_PLT` -> undefined BD46，addend 0 | `2305b50017d3ffff670023d1` | 12 bytes，非原始 8；解得 target `0xbd46`，JALR rd=0 |
| adapter / nonformal，移除全部 `-ffixed-x*` | 同 formal | 同 formal | 固定暫存器不是此尾呼叫生成差異的唯一原因 |
| adapter / nonformal，`-fno-optimize-sibling-calls` 並移除 `-ffixed-x1/-ffixed-x2` | `411106c62305b50097000000e7800000b24041018280`；+8 type 19 | `411106c62305b50097d0ffffe780e0d0b24041018280` | 22 bytes；target `0xbd46`、JALR rd=1，含 frame/return，不是原址序列 |

所有 adapter 最終 provider 10 bytes 均為 `170500201305b51c8280`，完整對上 BIN；formal caller 前 8 bytes 只有 3 個同位置 byte 相同，長度亦不同，故 18 bytes 整體不相等。`CALL_PLT` 是真實 ET_REL relocation，不是人工製造 JAL。最終 AUIPC/JALR 的 immediate 與 register、目標皆實際解碼；在 formal build 它是 **rd=0 tail transfer**，不產生原本的 `ra=0xf038`。若以 F016 的前一 call 返回到 F030 的狀態作入口，BD46 的 ret 可能回到 F030，而非 F038；不能以這個 selected link 當作原始控制流。linker 被明確要求 `--no-relax`，且 formal `-mno-relax`；本次沒有證明換成 relax 後會出現什麼，也不能把非 formal flag 視為 private ABI 改善。

另外在 formal flags 上只加 `-fno-optimize-sibling-calls` 真實編譯失敗：clang 分別報 `Return address register required, but has been reserved` 與 `Stack pointer required, but has been reserved`；它們對應 formal 的 `-ffixed-x1/-ffixed-x2`。移除兩項後才得到上表的普通 non-tail ABI 產物。這說明本候選的非尾呼叫所需的 frame 與 formal 預留衝突，不證明所有可能的純 C 程式都不行。

## 檢查與重播

`verify.py` 離線實際編譯連結六個 adapter case 和兩個 leaf case。每個 adapter 解析真實 ET_REL relocation/符號；strict link 缺 provider 必須非零且診斷該 undefined；final 要求兩個 alloc section、符號非 ABS、無具名 undefined/動態或 relocation section、無 PT_LOAD，provider 全部 byte 比 BIN、caller 全部輸出且獨立對照 BIN。raw ELF 複本逐一變更 relocation type、把其 target 改為真正的 caller symbol，應拒絕；final symtab 注入無名 ABS、具名 ABS、具名 undefined 應拒絕；provider BIN byte、F030 BIN byte、provider 放錯地址均拒絕。錯地址測試是獨立 link 再拒絕，不是把錯址視為正確目標。`test_verify.py` 在暫存 clone 逐一修改兩個候選、前階段 verifier 及其六個固定 repo 輸入，確認 hash 拒絕且不輸出成功 JSON；不檢查工具或 header pin 的變異，也不攔截編譯呼叫。normal 和 `-O` 各 **3 tests 通過**，每模式均執行真實重播、上述變異和相對 NDK 路徑重播；若 NDK 與工作目錄在不同 Windows 磁碟，相對路徑測試會跳過。不是所有可能的 ELF mutation 皆已測試。

```powershell
$env:TSL9_NDK_BIN = 'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'
python -I -B experiments/v4160-f030-purec-real-bd46-next/test_verify.py
python -I -B -O experiments/v4160-f030-purec-real-bd46-next/test_verify.py
python -I -B experiments/v4160-f030-purec-real-bd46-next/verify.py
python -I -B -O experiments/v4160-f030-purec-real-bd46-next/verify.py
```

依賴本 repo 的前階段 `verify.py`（SHA-256 `d5862b157cc5bec9694f818a42306e9e1c4d4cb0c3289bc1414b3d407df6d10c`），其已 pin 的 BIN、spec、manifest、兩個 owner、ELF parser、clang、LLD、stdint header；前階段 README 列出完整 pin。另 pin `candidate.c` `27d4c49e6252e6bd47f7c8fd4d4a41f0827edad4fdeb43b7569d47b955b03800`、`leaf.c` `f9de8533f857df43e14126191ba0042c6eeb95872d596537a6f7a112ab1e48fc`。載入前階段 verifier 與 parser 均先 hash 並直接執行同一份 bytes；source 使用已檢查 bytes 複製至暫存區。工具、header 都由前階段 helper 檢查 hash，工具 stdin DEVNULL。Python、OS、DLL 及其他 resource 未 pin；hash 非信任來源保證，也不能排除 TOCTOU 或惡意工具。解析器不保證安全處理任意敵意 ELF；named undefined 檢查不包括無名 undefined，FILE ABS 允許。leaf 檢查連結後的 caller 位置、符號、bytes 和 alloc section 清單，並確認 provider section／符號不存在；另外以真實 final ELF 的 caller-byte 變異測試拒絕。其餘檢查仍較 adapter 簡單，不主張它通過完整雙 section 圖。

只做離線分析和 host 編譯/連結；無網路、安裝、Git、target 執行或模擬。未改其他既有檔案。沒有 REA 工具可用；以上為本地 parser/LLVM 證據，非 REA Evidence。
