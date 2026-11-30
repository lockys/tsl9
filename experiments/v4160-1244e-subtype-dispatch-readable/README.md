# v4.1.60 `0x1244E`：封包子類型分派

`subtype_dispatch.c`（僅離線結構化描述）。這是 inbound 封包處理（`0x119C8` 負號路徑）在配對到 slot 後、依 `packet[4]` 的路由：

- `1` → `0x1227E`（命令處理 1）。
- `9` → `0x12468`（命令處理 9）。
- `11` → `0x121BC`（命令處理 11）。
- `19` → `conn_manage(idx, 1)`（`0x10EB2`）。
- `27`／`29` → `0x11A40`（字串配對命令解析，即「KRemote」／「Insta360 GPS Remote」路徑）。
- 其他 → 無動作。

處理完後由呼叫端走共同出口（`+300`、`+104`）。類型 1／9／11／27／29 的處理本體屬後續批次。

`test.py`：以 `rv.py` 從 `0x119C8` 執行原始指令（配對 slot 使流程抵達分派；四個 inline 處理入口為終點標記，`conn_manage`／+300／+104／+108 為邊界），與獨立 Python 模型比對 200,000 組、`packet[4]` 全 256 值覆蓋：類型 19 與未知類型驗證完整出口（呼叫序列與引數），其餘類型確認以正確 slot 索引抵達各自處理入口（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；類型 1／9／11／27／29 的處理本體屬後續批次。僅離線靜態分析。

```sh
python -I experiments/v4160-1244e-subtype-dispatch-readable/test.py
```
