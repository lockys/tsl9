# V1.31 startup sparse copy host 模型

`scripts/v131_sparse_startup_copy.py` 是獨立的固定範圍資料效果模型，不呼叫 connected interpreter 或其 helper。它使用明確的 address-to-byte source 和 destination map；不存在的來源 byte 不補零，回報 `missing-source`、第一個缺失位址和已完成 word 數，保留此前寫入。模型假設一次 word 讀取完整後才寫入四個 byte；這是 host fail-closed 規則，不是實體 fault 的預測。目的 map 是合成狀態，不推論 RAM 初值或存取權限。

根據 [靜態來源證據](rf-copy-helper-provenance.zh-TW.md)，第一段以 inclusive last-word 從 `0x402b0` 複製 2,957 words 到 `0x20000040`；`0x405a2..0x405db` 對應 `0x20000332..0x2000036b`。測試對 checksum 解析及身分固定的 sparse HEX 執行模型，將實際複製出的 58 bytes 與 interpreter `BODY` 比較，並另測第一段缺 byte 時停止及 word 不寫入。這支持 connected interpreter 的 mapping 假設，並非證明實際 startup、後續無覆寫或呼叫可達。

第二段獨立從 `0x6eaa4` 到 `0x20002e70`，inclusive 最後目的 word `0x20002ef8`。固定 HEX 缺 `0x6eb2c..0x6eb2f`，模型完成 34 words 後在最後 word 停止；測試分別保留四個缺 byte 中的一個，確認各自 fault。第一段成功與第二段缺 source 是不同結果；缺記錄不代表實體 flash 未寫入或硬體必 fault。沒有執行目標 runtime、推測實體 flash 內容或接觸硬體。

`scripts/rf_tx_connected_interpreter.py` 的 `run(state, code, source)` 先依序執行兩段 copy，將第一段產生的 RAM 直接用作 helper 身分 mapping；任一段缺 byte 便回傳 host `halted`、copy 名稱、缺失位址、已完成 word 數及部分 startup RAM，完全不執行 RF。固定 HEX 因第二段缺 byte 而停下，並非硬體 fault 判斷。僅供獨立 provenance 診斷的 `run_isolated_provenance(state, code, helper_mapping)` 明確繞過 startup 完整性，仍強制檢查 helper 的 58 bytes；正常 `run` 無 override。補齊缺失 byte 只是假設性測試，不能視作真實 flash 證據；RF 資料 memory 仍是呼叫者提供的獨立合成狀態。

```sh
python -B -m unittest discover -s tests -p test_v131_sparse_startup_copy.py -v
python -B -m unittest discover -s tests -p test_rf_tx_connected_interpreter.py -v
```
