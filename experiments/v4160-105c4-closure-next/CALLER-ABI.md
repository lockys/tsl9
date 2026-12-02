# 0x105c4：受限的間接 caller ABI 證據

## 更正前提

原 BIN 中沒有已識別的「JAL 0x105c4」：既有 `v4160-105c4-callers-bounded-next/scan.py` 對所有 byte offset 的 JAL、RV32 C.JAL raw pattern 掃描皆為零（本次重新執行）。這不是全部間接引用或可達性的證明。兩筆 owner relocation 是**取 callback 位址**，不是直接呼叫；不將 source 的 register-bound inline asm 或 `void` prototype 當作真 C ABI 證明。

既有證據中，原位 `10944` 把入口 a0 複製到 a1，`1094c` AUIPC/ADDI 取 105c4 至 a0，`10956` JAL 到 1083c。另一條 `10bde` 把 s0 移至 a4，`10be4` AUIPC/ADDI 取 105c4 至 a3，經 `10bf6`、`10bbe` 轉到 107c6；s0 代表更早入口指標仍須假設前一外部呼叫正常返回並保留之。這些上游片段本次**未由新模型連續執行**，兩條路徑可達性未證。

## 可執行的較窄窗口

`caller_abi_probe.py` 直接從 hash 固定的原 BIN 讀取以下指令，有限解碼 C.ADDI、C.MV、C.SWSP、C.JALR、C.BEQZ；未知 encoding、越界、未映射或未對齊寫入均停止，不跳過。call 目標、return PC、參數及 branch 結果均檢查。每個窗口在分支決定後**立即停止**，不模擬其目標區塊或外部呼叫。

| 原位 | 機碼與意義 |
|---|---|
| 1083c..10846 | `4111 aa87 2e85 22c4 06c6 8297`：sp-=16；a5=a0；a0=a1；保存 s0/ra；C.JALR a5，ra=10848。條件入口 a0=105c4，a1=指標。 |
| 10848..1084a | `2a84 11cd`：s0=a0；C.BEQZ a0，零至 10866，非零至 1084c。 |
| 107c6..107d6 | `0111 22cc 2a84 3a85 26ca 06ce 2ec6 b284 8296`：sp-=32；保存 s0；s0=a0；a0=a4；保存 s1/ra/a1；s1=a2；C.JALR a3，ra=107d8。條件入口 a3=105c4，a4=指標。 |
| 107d8 | `05cd`：C.BEQZ a0，零至 10810，非零至 107da。 |

合成 RAM：入口 sp=4000，3fc0..3fff 可寫且對齊，輸入指標 5000、單獨映射 5003 為受測 byte；明確假設 stack 不與輸入 alias，並不代表實際記憶體配置。其餘未初始化寄存器以三組不同確定性非零數值填入，非「對所有任意值」的證明；入口必要寄存器按表覆寫。leaf 模型以相同記憶體執行 BIN 12-byte leaf，檢查唯一讀取及回傳；模型用獨立 return sentinel 驗證 leaf return，caller 另驗證 C.JALR 寫入的實際 ra。leaf 的 a0 結果代入 caller 繼續執行；未宣稱模擬了其他 leaf 寄存器的完整 caller 狀態。

每條窗口、每組初值遍歷全部 256 byte，與由 `v4160-new-leaf-turn/leaf.c` 真正 host C11 函式簽名編譯執行的結果比較。host 使用有效四 byte 陣列，並非在 host 解引用合成 RV32 位址；此比較是離線語義證據，不證原 firmware C 型別、完整 calling convention、物件布局、實際記憶體或硬體行為。上游前綴、其他分支、外部呼叫、完整系統和整合均未建模。

## 負例與重播

測試在記憶體副本修改實際 C.MV 的來源暫存器，以及兩個實際 C.BEQZ 的測試暫存器；這些仍是可解碼的指令，分別被 call contract 或 branch mismatch 拒絕。另外以未知 encoding 檢查 fail-closed。不是所有變造或所有 alias 的覆蓋。

```
python -B experiments/v4160-105c4-callers-bounded-next/scan.py
python -B experiments/v4160-105c4-closure-next/test_caller_abi_probe.py
python -O -B experiments/v4160-105c4-closure-next/test_caller_abi_probe.py
```

普通與 `-O` 各三項測試通過。需要既有 Windows MSVC 環境及 `test_leaf_semantics.py` 指定的路徑；編譯只在臨時目錄執行。未修改既有檔或 BIN、未連接設備。
