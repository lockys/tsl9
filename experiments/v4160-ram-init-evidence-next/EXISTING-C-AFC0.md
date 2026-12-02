# 既有 C 的 AF96 → AFC0 離線執行

## 方法與結果

`test_existing_c_afc0.py` 以 NDK Clang 18 和該單元 `spec-v1.json` 的既有 RV32 `-Oz` profile，**各自真編譯整份未修改的** `experiments/tsl9-input-state-decoders/src/input_state_decoders.v1.c`，C11 和 C++17 都成功。用 LLD GC 僅連結 `tsl9_input_state_decoders_block_af96`，將該 section 放在 `0xaf96`，並以絕對符號將 literal 和呼叫分別綁到 `0xaaf2`、`0xab08`；關閉 relax。這些符號是測試邊界替身，不是 provider 實作。編譯、連結與 mutant 均在臨時目錄，不改原 C、BIN 或正式 source。

執行的是連結後實際產生的 RV32 指令 bytes，使用測試內有限 RV32I/C interpreter；取指須有完整 2 或 4 bytes，不認識的 opcode 立即失敗，僅接受 PC `0xafc0`、rd=ra 的終止 JAL。截斷指令及其他位置或 rd 的 JAL 均有負向測試。這不是 native 主機呼叫，也不是完整 RISC-V 模擬器。既有介面是無參數、`noreturn`、綁定實體暫存器的 private region，不能當成普通 C 函式用 ctypes 呼叫。測試從入口提供 a2，攔截 JAL 後停在 provider 入口，沒有 provider 返回事件；這裡的 call event 僅是 PC、目標與 RA，不宣稱執行或驗證返回。

參考路徑由 SHA-256 pinned BIN 經 `writer_af96.inspect/run` 與 `call_afc0.inspect/run` 串接，而非手寫 oracle。先比較 writer 的記憶體及其第三個事件（store）與編譯區塊的 store，再比較呼叫點、目標及 ra、a0–a5。writer 兩筆讀取由參考路徑處理，編譯的 AF96 區塊本身不讀 source，因此不假裝比較它們。記憶體包含無關哨兵；相等分支不進入 AF96，僅執行參考 writer，不聲稱 C 驗證該分支。

- 非 alias 的 source byte × 舊目的 byte 全部 65,536 組，其中 65,280 組進入 C 區塊；其餘 256 組取相等分支。
- source 與 destination 同址時全部 256 個值，其中 255 個進入編譯區塊、0 取相等分支；以及四個 source 位址 32 位環繞例子。alias 經 writer 前置讀取後才將原始 byte 的高 nibble 送入編譯區塊。
- 直接入口 a2 全部 0–255，另加 `0x100`、`0x80000000`、`0xffffffff`；比較 store 的低 byte、`a2 & 3` 後非零化及其餘呼叫暫存器和呼叫位置。非 byte 的完整 32 位輸入未窮舉。
- 實際編譯 C11/C++17 mutant：僅把 a3 的 `0x99` 改成 `0x98`，兩者皆直接執行與 base 相同的 reference 比較，並驗證 a3 差異遭拒。這只證明該項差異可偵測，非全面 mutation coverage。

## 限度

不追蹤或比較其他入口暫存器及其保留、s0、sp、gp、CSR、特權模式、中斷、例外、時間、總線、volatile 裝置行為、並行競態；不模擬失敗讀寫。編譯區塊入口 a2 是原始 source byte 的高 nibble；參考 writer 執行 store 及 `andi` 後輸出的 a2 已遮罩為高 nibble `& 3`，供 reference call 使用。前置段並非編譯執行 `block_af84`。相等分支的真 C 與 caller 連通性未驗證。此 linker 配置只覆蓋原始位址，未驗證 relocations 在其他 delta 的行為。未執行 `0xab08` provider、callback 或其返回值和副作用；不證明真實 RAM 初始化、ABI、設備或硬體等價。

## 重跑

Windows 上使用腳本中的 NDK 工具絕對路徑及既有 Python。腳本依既有 `spec-v1.json` 校驗 clang、LLD 和原始 source 的 SHA-256；manifest 本身未在此獨立 pin，且未校驗工具依賴、Python、完整 headers 或編譯環境的身分，因此不宣稱完整工具鏈與 headers 已固定：

```text
python -B experiments/v4160-ram-init-evidence-next/test_existing_c_afc0.py
python -B -O experiments/v4160-ram-init-evidence-next/test_existing_c_afc0.py
```

本次各 4 tests 通過；`-O` 是 Python 最佳化模式，C/C++ 兩者皆使用既有 `-Oz`。未接設備、未提交。
