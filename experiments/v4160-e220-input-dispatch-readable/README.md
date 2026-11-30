# v4.1.60 `0xE220..0xEBAC`：輸入分派函式（5 張跳躍表）

`input_dispatch.c`（僅離線結構化描述；callee 以位址索引的呼叫表示，順序即原始順序）：

- `0xE220` `input_dispatch(id, count, phase)`：`phase` 0..4 經 ROM `0x1A13C` 跳躍表選擇處理段，其餘直接返回。
- phase 0（`0xE246`）：鎖存 `0x8202()` 到 `GP+262`；`0xB664()` 為真時設 `GP+269`，且 `count==1` 走 ROM `0x1A150`（id 43..72）；`0xB6A8()` 為真時設 `GP+270` 並走替代對應（事件 50..57、`0x101DE`、`0x180F0` 位元遮罩），否則走一般對應（id 8/68、9..12、56、61、69）。之後依 id 鎖存 `0xD052()` 到 `GP+267`、id 13/58/59/63/76 呼叫 `0xADB8(0)`、`0xA6AA`、`0xAAA0`，id 63..66 處理 `GP+263` 與事件 110..113，id 77..79 發事件，最後視 `cfg[0]` bit4 呼叫 `0xD668`，並對 id 1..16、60、61、68、69 尾呼叫 `0x171DE`。
- phase 1（`0xEB3A`）：尾呼叫 `0x155D0(255)`。
- phase 2（`0xE67E`）：依 `GP+354` 分兩種前置條件；再於 `0xB6A8()` 為假且 `GP+270==0` 時，依 `count` 1／2（ROM `0x1A1C8`，id 5..87）／3 把 id 對應到事件碼；最後清除 `GP+269`、`GP+270`。
- phase 3（`0xE94C`）：`0xB664()` 為假且 `GP+269==0` 時，依 `count`（ROM `0x1A314`，1..10）：1、2（ROM `0x1A33C`，id 14..74）對應事件碼；`count` 4／6／10 且 `id==2` 為三個維護序列。清除兩個旗標；id 60、61 再呼叫 `0x171DE`、`0x9FC8`。
- phase 4（`0xEB4C`）：`0x155D0(255)`；id 56、68、55 各有後續動作。

`test.py`：以 `rv.py` 執行原始指令（載入真實 ROM 跳躍表 `0x1A13C..0x1A430`，全部 callee 為邊界 stub），與獨立的表格式 Python 模型比對 150,000 組隨機（phase、id、count、旗標、cfg、getter 回傳）：完整呼叫序列與引數、`GP+262/263/267/268/269/270` 最終值皆一致（`verification.json`）。另以文字比對確認 C 檔各 `switch` 的 `case → event／呼叫引數` 與模型表格相同。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；`id`、`count` 以 8 位元值測試（原始碼以整個暫存器比較，呼叫端傳入的是位元組）。事件碼與 id 的實際意義尚未命名。僅離線靜態分析。

```sh
python -I experiments/v4160-e220-input-dispatch-readable/test.py
```
