# v4.1.60 `0x119C8`（a1 負號路徑）：inbound 封包入口與 slot 配對

`packet_entry.c`（僅離線結構化描述）。`0x119C8` 依 `a1` 低 16 位元符號分兩路；本批還原負號那一路的入口段。

`conn_event_parse(flags)`：
- 以提供者 +108 取得封包（NULL 即回 `0x8000 ^ flags`）。
- 驗證 `packet[0] == 176`，否則 +104 釋放並回 `0x8000 ^ flags`。
- 取 `packet[2..3]` 為 16 位元 handle，與 3 筆 slot（RAM `0x2000BFEC`）的 handle 配對。
- 無相符：`+300(packet+8, packet[4])`、+104 釋放、回 `0x8000 ^ flags`。
- 有相符（slot 0／1／2）：進入以 `packet[4]` 為鍵的子類型分派（`0x1244E` 起的「KRemote」／「Insta360 GPS Remote」命令解析，屬後續批次）；分派後同樣走共同出口（+300、釋放、回傳）。

`test.py`：以 `rv.py` 從 `0x119C8` 執行原始指令（`a1` 符號位固定為 1；+108／+104／+300 為邊界，+108 回傳以控制；`0x1244E` 為終點標記），與獨立 Python 模型比對 200,000 組、六條路徑（null／badhdr／nomatch／match0-2）全部覆蓋：非分派路徑的呼叫序列與引數、回傳值一致；分派路徑確認以正確的 slot 索引與 `packet[4]` 到達分派點（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；分派點之後的子類型命令解析本體屬後續批次；提供者各槽語意為依角色推測。僅離線靜態分析。

```sh
python -I experiments/v4160-119c8neg-packet-entry-readable/test.py
```
