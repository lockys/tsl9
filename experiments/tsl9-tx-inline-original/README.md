# TX 可讀 inline asm 原位探測（失敗結果，離線）

結論：此工具鏈的直接寫法**未能 byte-exact 重建**，不可作產品來源或執行。這不證明其他寫法或工具鏈不可能。獨立於候選，未修改候選、未生成完整映像、未刷寫。

選取標示原廠 decoded TX `[0x8a6a,0x8a82)`：第一個 gate 的直落基本塊及後續 gate；含外部分支到 `0x8a96`、內部標籤 `0x8a7a`。此標籤代表要保留的位址，不聲稱已證明外部存在到該處的來向。`block.c` 以裸函式及可讀 RISC-V 指令描述，不含 byte/incbin；裸函式不是標準 C 函式，不能當普通函式呼叫，且末端落入其他原碼，本探測不是完整控制流程。

Android NDK 27.1.12297006 clang 18，RV32IMAC、`-mno-relax`、LLD `--no-relax`，固定鏈結 `0x8a6a`，`tx_reject=0x8a96`。C11 和 C++17 結果均為 32 bytes，參考為 24 bytes，兩者不等；實驗內部標籤變成 `0x8a7e` 而非 `0x8a7a`。LLVM 把每個指向外部符號的條件分支展開為反向條件分支加 JAL；物件有兩個 `R_RISCV_JAL` 而非預期的條件分支 relocation。符號連結後的位址以及 byte 比對因此均不保留。這不是簡單把語義等同於原始佈局即可解決的問題。

兩語言各自將 `addi -2` 改為 `-3`，或將 linker target 從 `0x8a96` 改為 `0x8a98`，均令輸出改變；這只證明此失敗實驗對選定 mutation 敏感，**不是**通過 byte-exact reconstruction 的 mutation 測試。固定整個參考 TX 視窗 SHA-256 驗證本機輸入與既有紀錄一致，但未認證原廠簽章；檔案長度、relocation 類型與位置標籤亦有檢查。使用系統暫存目錄，結束自動刪除；程式成功退出代表預期失敗現象重現，並非重建成功。

重現（PowerShell）：

```powershell
$llvm = "$env:LOCALAPPDATA/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin"
$ref = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
python experiments/tsl9-tx-inline-original/verify.py --tool-dir $llvm --reference $ref
```

## 固定相對標籤續探

`fixed.c` 用 assembler 的 `.set .Lreject, . + 44`，位置固定在 `0x8a6a`，不使用原始機器碼。NDK clang 18 在 C11、C++17 均仍展開為反向條件分支加 JAL：各 32 bytes，不等於 24-byte 參考，gate 在 `0x8a7e`。物件及連結後 ELF 均無 relocation；因此這不是 `R_RISCV_BRANCH` 解法。驗證器獨立解碼兩條條件分支（分別跳到 `0x8a7e`、`0x8a8a`）與兩條 JAL（均跳到 `0x8a96`），不是僅相信標籤或反組譯字串。相對值改成 46 後兩條 JAL 均跳 `0x8a98`，`addi -2` 改 `-3` 也改變輸出；兩語言均測試。這些是失敗探測的 mutation 測試，並非匹配成功。因為沒有 relocation，改變連結位置會一併移動目標，不能當作外部符號綁定；裸函式及 fallthrough 仍不可執行。

使用上面相同 `$llvm`、`$ref` 執行：

```powershell
python experiments/tsl9-tx-inline-original/verify-fixed.py --tool-dir $llvm --reference $ref
```

## 同 section 實體前向標籤續探

`local.c` 在同一 section 內使用真正的 `.Lreject` 標籤，而非 `.set` 或外部絕對符號；從區塊起點以 `.org .Lstart + 44, 0` 將目標放在原址 `0x8a96`。零填充僅是測試用佔位，覆蓋的相鄰區域不是原始程式，不得執行或用於產品。實際以 `0x8a6a` 鏈結後，C11、C++17 仍各生成 32 bytes 指令而非原始 24 bytes；gate 是 `0x8a7e` 而不是 `0x8a7a`。兩條 JAL 均經獨立解碼指向 `0x8a96`；物件與連結 ELF 均無 relocation，因此不能證明外部符號綁定或 linker 可重定位分支。這次探測同樣**失敗**，不是 byte-exact 重建。

`verify-local.py` 驗證符號、零填充、目標、無 relocation、參考視窗摘要及原址 byte 比對；兩種語言的指令及目標偏移 mutation 均改變比較範圍，截短及篡改參考也被拒絕。mutation 只驗證失敗探測的敏感性，不代表成功重建。使用上述 `$llvm`、`$ref` 執行：

```powershell
python experiments/tsl9-tx-inline-original/verify-local.py --tool-dir $llvm --reference $ref
```

## 參考指令校正與 `.insn` 離線續探

前述失敗探測的兩個目標 `0x8a96` 是正確的：直接以 LLVM 反組譯參考視窗，`0x8a76` 為 `bne a4,a0,0x8a96`（+32），`0x8a7e` 為 `beq a4,a5,0x8a96`（+24），兩者均為四位元組 B 型，並非 compressed branch。C.BEQZ/C.BNEZ 只能比較 x8–x15 與零，位移為 -256 至 +254；即使 a4/a5 均在壓縮暫存器集合，這兩次比較的另一運算元不是零。B 型位移為 -4096 至 +4094；這兩個目標均在範圍內。

另一個實際後向跳躍是 `0x8b6a` 的兩位元組 `c.j 0x8b0a`，位移 -96；C.J 範圍為 -2048 至 +2046，因此也沒有超出範圍。它不在前述獨立 gate section 中，不能解釋 gate 探測的展開。既有說明中將原因歸於必須取得 `R_RISCV_BRANCH` 過於狹窄：尚未證明 LLVM 內部展開原因，也不能由此推定 linker 或後向目標超距。

`verify-section.py` 以 NDK clang 18 的 `-march=rv32imac_zicsr`、`.option rvc`、`-mno-relax` 和 `--no-relax` 重建兩個**獨立**原位 section。前向 section 在 `0x8a6a` 使用 `.insn b 0x63, 1, a4, a0, .Lreject` 和 `.insn b 0x63, 0, a4, a5, .Lreject`，固定 20 bytes 測試佔位，實體目標為 `0x8a96`；C11、C++17 均與參考 `[0x8a6a,0x8a82)` 的 24 bytes 相同，gate 位於 `0x8a7a`。後向 section 在 `0x8b0a` 放標籤，在 `0x8b6a` 以 `.insn cj 1, 5, .Lloop` 得到與參考相同的 C.J。`.insn` 數值是可讀的 ISA opcode/funct 欄位，不是原始機器碼 bytes。兩 section 均使用非原程式零佔位，絕不可執行。

同樣選項下，將後向 `.insn cj` 換成一般 `c.j` 仍輸出四位元組 JAL；顯式 RVC 選項受接受且其他指令及 `.insn cj` 均可產生 16 位元組，不能概括說 LLVM 不支援 RVC。物件沒有 relocation，結果不是外部符號綁定或 linker relaxation 的證明。兩語言均測指令立即數、前向距離及後向距離 mutation 並確認相關 bytes 改變；參考視窗摘要及長度固定。先前 `verify-local.py` 另測截短及變造參考。重現：

```powershell
python experiments/tsl9-tx-inline-original/verify-section.py --tool-dir $llvm --reference $ref
```

這只證明兩個互不連續的局部片段原位匹配，不包含中間程式、完整控制流程、所有入口、跨 section relocation、ABI 或目標執行；未產生完整映像，未刷寫，不可視為可開機或可刷寫證據。
