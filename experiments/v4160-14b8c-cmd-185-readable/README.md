# v4.1.60 `0x14B8C`：opcode 185 處理器（4 路 frame[0] 分支）

`cmd_185.c`（僅離線結構化描述）。第二層 opcode 185 的處理器（須 `val>1`；其他 `frame[0]` 無動作）。各分支皆先呼叫 `0x17B92()`：

- `frame[0]==0`：`arm_message3(id, frame[1], 0)`（`0x13740`）。
- `frame[0]==1`：若 `0x17B92()==0` 回覆 `send_byte(id, 185, 255)`；否則須 `val==258` 且 `frame[257]==90`（否則 `send_byte_189(id, 0)`）；再把 256 位元組預設 `frame+2` 存入 `*(gp+104)`（`frame[1]!=0`，並 `0x13052` 傳送）或 `*(gp+100)`（`frame[1]==0`，並 `0x12F48`）；排程 `0x960E`（延遲 100）；`arm_message3(id, frame[1], 0)`。
- `frame[0]==2`：若 `0x17B92()==0` 回覆 185/255；否則須 `frame[2]<=35`；再 `0x1798A(frame[1])` 並回覆 `send_byte(id, 187, 1)`。
- `frame[0]==3`：重建預設（`frame[1]!=0` → `0x13084`，否則 `0x12F7A`）；排程 `0x960E`；`arm_message3(id, frame[1], 0)`。

`test.py`：以 `rv.py` 從 `0x14B8C` 執行原始指令（12 個 provider 設為邊界，預置 epilogue 返回位址），隨機化 id／訊框／值／`0x17B92` 回傳並偏置哨符，與獨立模型比對 20,000 組：四分支的完整事件序列、值閘／哨符檢查、256 位元組預設儲存內容皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-14b8c-cmd-185-readable/test.py
```
