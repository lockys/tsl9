# v4.1.60 批次 2（`0x8248..0x82D2`）可讀 C

`leaves.c` 還原四段：
- `8248`：邊緣觸發閘門。`pos` 在 `[lo,hi]` 且旗標為 0 → 設旗標、呼叫 `0xD052`，回傳 4 時尾呼叫 `0x167A6(arg)`；`pos` 超出範圍且旗標非 0 → 清旗標。
- `828c`：RAM 位元組 ≥ 4；`829e`：回傳 RAM 位元組。
- `82a8`：經 `*(0x4004C)` provider 尾呼叫，長度固定 12，來源／目的依 `dir` 在「table+idx×12」與 `buf` 間交換。

`rv.py` 是可重用的最小 RV32 直譯器（讀已驗證的 `linear.asm`，以 `stops` 設呼叫邊界）；`test.py` 以隨機狀態比對 C 語意，10,540 次比較全部一致（`verification.json`）。callee 不執行，只核對進入邊界的暫存器與記憶體。

限制：`leaves.c` 未經 C 編譯器編譯；`0xD052`、`0x167A6`、provider 的語意未由本批證實；欄位名稱為推測。`0x82D2` 起的大函式（含迴圈與 `0x8A56` 呼叫）留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-leaf-batch2-readable/test.py
```
