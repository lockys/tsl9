# 0x167a6 既有 C candidates：host 差分

執行 `test_existing_candidates.py`：在 Windows x64 上以 MSVC 14.44.35207 實際編譯、連結及載入兩份原有 `candidate.c`，各使用 `/std:c11` 和 `/std:c++17`、`/W4 /WX`。測試將原始 source 文字放入暫存 translation unit，附加匯出 wrapper，並引用原有 header；沒有修改原 source。C++ wrapper 使用 C linkage。暫存 DLL 是 host 測試程式，不是 firmware。編譯器及 SDK 路徑在腳本中固定於本機安裝；不保證其他主機可執行，亦不驗證工具來源。未使用 DevCmd 腳本。

每個 candidate 對照各自既有 `verify.py` 的 `model`，同一 synthetic world 狀態初始化，完整比較有序 slot snapshot、讀取位址與值、callback 內的 slot/byte 寫入、dispatch 參數，以及最終 slot 與完整有限記憶體。第一 loop 的 key callback 改 slot 與當前 value，callee 改 slot 與後續表；dual loop 的 low callback 改 slot、high callback 清除已讀 flag，第一 callee 改第二 slot 與後續表。多處重複命中含最後項；dual 有效項的 high 分別測試 `2`、`3`、`0x82`、`0x83`，涵蓋第 9 bit 為 0/1、無關高位及相應 key 命中與不命中；另測試 32-bit 超出 key 寬度和最高值。synthetic byte address 用 `(base + offset) & 0xffffffff`，包含跨 `0xffffffff` 的讀寫；opaque snapshot 只是數值 token，不解引用 host 指標。此 wrap 是回調世界的投影，不能推論原 C 執行真實 32-bit pointer arithmetic。

負控制為真實編譯的暫存 mutant：first-loop 將完整 event 比較改成 `uint8_t` 比較，event 263 與 key 7 對原模型不命中而 mutant dispatch；dual 分別錯誤固定第 9 bit 為 1（high=2、event=5），以及錯誤將無關 high 位計入 key（high=0x82、event=5；high=0x83、event=261），模型命中而 mutant 不 dispatch。C11 與 C++17 均由同一 trace/state 差分拒絕；不修改原始 candidate。

2026-11 本機執行以下兩個命令均通過（各 2 unittest；內含兩候選、兩語言、兩種地址配置及多組 event）：

```text
python -B experiments/v4160-167a6-full-offline/test_existing_candidates.py
python -B -O experiments/v4160-167a6-full-offline/test_existing_candidates.py
```

`-O` 指 Python 最佳化，不是 compiler 最佳化測試。比較範圍只限 callbacks 暴露的觀察及有限成功合成記憶體、正常返回的 call；不是原始指令執行、ISA 模擬、target differential、ABI 或硬體證明，也不證明所有輸入。兩個既有 Python oracle 與 C 可能共享同樣誤解；原始 image/hash 的獨立靜態證據見各候選 README 和本目錄 README。測試無設備、網路或 BIN 寫入。
