# v4.1.60 `0x11A96..0x11B84`：KRemote 裝置識別與命令解析

`kremote_cmd.c`（僅離線結構化描述）。在「khid」標籤相符後進入的主命令解析：

- 以連線記錄 `+9` 的裝置名稱與 ROM 字串比對：
  - 非「KRemote」→ 離開。
  - 是「Insta360 GPS Remote」→ 進入 Insta360 分支（`0x11BFE`，後續批次）。
- 純 KRemote：要求 `packet[10]==9` 且命令前 7 位元組為 `FC EF FE 86 00 03 01`。
- 符合時計算 id = `(key[0]<<24)|(key[1]<<16)|(key[2]<<8)|((cmd[7]+cmd[8])&255)`（`key` 為 slot `+4` 起 6 位元組）；id 非 0 且暫存區未忙（`0x2000BFD3==0`）時，鎖存 id 至 `0x2000BFCC`、設忙旗標、清 `0x2000BFD0`／`0x2000BFD2`、呼叫 `0x11356(0)`；最後 `+88(*0x2000BFC8, 2, 480)`。

`test.py`：以 `rv.py` 從 `0x119C8` 驅動（控制 +60／0x838E 回傳使流程經 strmatch、khid 抵達 `0x11A96`），與獨立 Python 模型比對 200,000 組、三條路徑（notkremote／insta／kremote）覆蓋：呼叫序列與引數、暫存區 `0x2000BFCC/D0/D2/D3` 最終值一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；Insta360 分支本體屬後續批次。僅離線靜態分析。

```sh
python -I experiments/v4160-11a96-kremote-cmd-readable/test.py
```
