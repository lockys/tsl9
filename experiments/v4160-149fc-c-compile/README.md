# 149fc：語義 C 原位編譯對照（離線）

獨立延續 `experiments/v4160-149fc-semantic`，**未得到原 34 bytes**。這是一次具體編譯器／選項／C 表達式的嘗試，不是所有 C 或編譯器均不可能的證明。`candidate.c` 無 inline asm、指令或 byte 注入；linker script 僅指定地址，沒有提供機器碼。完整 `.candidate` 均由 C 編譯器產生，而非截取某個看似匹配的內部子序列。

## 假設與限制

* RV32IMAC、ILP32、little endian，`0x149fc..0x14a1e` 半開區間，34 bytes；BIN base `0x8000`，file offset `0xc9fc`，SHA-256 固定於 verifier。`callee=0xb6f4`、`continuation=0x1411a` 為絕對連結地址，並非實作；兩者均不被執行。
* 原段是既有 dispatcher frame 的中間入口：`s0` 已含 byte 指標、`sp`/`ra` 與保存暫存器屬於外層，不能當獨立函式呼叫。原段第一次 volatile byte 為 1..5 時以 a0 呼叫 callee，假設它正常返回並按 ABI 保存 s0；之後重新讀取 byte 至 a2，a1=0xa2，a0 為首次讀取值或 callee 返回值，跳至 continuation。callee 可以改變該 byte。未證實 callee 或 continuation 的完整行為。
* C 嘗試以標準 ABI 的 `a0` 傳入指標，向外部函式傳 a0/a1/a2；編譯器自行建立 frame 並在尾呼叫前還原。這只是該分支輸入輸出語義的獨立函式近似，**不是**與原中途入口相容的 drop-in 程式碼；特別是輸入暫存器、stack/frame、ra 及其他暫存器可觀察狀態均不保證相同。連結後 48/56 bytes 超出原區間，不能覆寫映像。

## 重現

本機 Android NDK clang 18.0.2 / LLD，Python 3；傳入包含 clang、llvm-objcopy、llvm-objdump 的 LLVM bin 目錄：

```
python -B experiments/v4160-149fc-c-compile/verify.py --tool-dir "C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin"
```

也可使用其他 LLVM，但輸出可能不同。verifier 在系統暫存目錄編譯 `-Os -ffreestanding -fno-pic -fno-stack-protector -march=rv32imac -mabi=ilp32`，將 section 定址 `0x149fc`，分別連結 `--no-relax` 與預設 relaxation，取出**整個** section，列出反組譯、hex、長度、原區間內同地址逐 byte 差異及精確比對結果。每次連結均檢查 section 與 candidate 符號地址，從機器碼解碼 JAL 或 AUIPC/JALR 的呼叫和尾跳目的地；若編譯器產生其他形式則拒絕，而非假設成功。它檢查原 BIN hash 和 34 bytes，且以明確例外而非 assert 報錯。成功執行 verifier 表示實驗與負測試完成，不表示 bytes 匹配。

本機結果：不 relax 為 56 bytes，原前 34 個位置僅 1 byte 相同；relax 為 48 bytes，同樣 1/34。relax 使外部呼叫與尾跳各由 AUIPC/JALR 縮為 JAL/J，仍多出 14 bytes。不同位置比較不是指令對齊或語義相似度指標。完整 bytes 與每個差異由 verifier 輸出。

結構原因：標準 C 函式入口收到的是 a0 而非既有 s0，因此編譯器須建立 frame、保存 ra/s0、搬移指標並在尾跳前還原；原碼借用外層 frame，無這些指令。編譯器亦選 a1/a2 做比較暫存，而原碼選 a5/a4，故即使刪去 frame bytes 也不能視為原碼。非 relax 另有長呼叫序列。這些是本次觀察，不是 C 無法於更完整的 dispatcher 中生成相同 code 的證明。

負測試：改動原 BIN 一 byte 被 hash/基準拒絕；基準一 byte、長度縮短及增長都被嚴格 equality 拒絕；兩種連結模式下分別將 callee 由 `0xb6f4` 改為 `0xb6f8`、continuation 由 `0x1411a` 改為 `0x1411e`，重新連結並解碼驗證改址後的目的地與另一個未變的目的地。前一實驗的 host 全輸入及語義反例可獨立執行；本 verifier 不執行原韌體、產出之 RISC-V 程式或硬體，也不聲稱完整 dispatcher 或完整 BIN 一致。
