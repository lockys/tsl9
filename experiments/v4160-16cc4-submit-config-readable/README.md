# v4.1.60 `0x16CC4`：提交配置

`submit_config.c`（僅離線結構化描述）。為 `which`（須為 1 或 2，否則返回）提交配置：清零 12 位元組緩衝並複製呼叫者來源最多 12 位元組，送出數個固定 I/O 序列（`send_poll(which,128)`、`io2(which,96/112,32)`），再對緩衝的 6 個半字各建構 4 位元組記錄 `{v>>3, (v<<5)&0xFF, 0, 0}`（`v=半字&0x7FF`）並以固定選擇位元組（`0x00/04/08/10/14/18`）經 `io_write_block`（`0x168DE`）送出，最後 `send_poll(which,0)` 與 `0x16858(which, arg4)`。被 `0x16DD4` 提交命令建構呼叫。

`test.py`：以 `rv.py` 從 `0x16CC4` 執行原始指令（fill／copy／`0x169DC`／`0x16A30`／`0x168DE`／`0x16858` 設為邊界），隨機化 `which`／來源／長度／arg4，與獨立模型比對 10,000 組：which 閘、fill／copy 長度、I/O 序列、6 筆記錄的選擇位元組與資料、收尾呼叫皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-16cc4-submit-config-readable/test.py
```
