# v4.1.60 `0xB372`／`0xB390`：變更偵測訊框處理器

`change_detect.c`（僅離線結構化描述）。兩個變更偵測訊框處理器：各自從訊框取出欄位、與已存副本比較，若有變更則更新副本並觸發限流刷新 `0x13C4E`，否則返回。

- `0xB372`（型別 818）：監看 `frame[8]`，對照 RAM `0x2000BEF4` 的已存位元組。
- `0xB390`（型別 524）：監看 `A=((frame[4]&7)<<8)|frame[3]` 與 `B=((frame[8]&3)<<8)|frame[7]`，對照 `0x2000BEF8`／`0x2000BEFA` 的已存半字。

`test.py`：以 `rv.py` 從各入口執行原始指令（`0x13C4E` 設為邊界，預置 epilogue 返回位址），隨機化訊框與已存值並偏置相等情形，與獨立模型比對共 40,000 組：相等則不變返回、變更則更新副本並刷新皆相符（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對。僅離線靜態分析。

```sh
python -I experiments/v4160-b372-change-detect-readable/test.py
```
