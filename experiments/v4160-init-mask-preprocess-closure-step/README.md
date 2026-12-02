# init-mask `stdint.h` closure step — 未閉合

`audit.py` pin 既有 preprocess proof，重用 inventory/model 驗證及只讀本機觀察；C11、C++17 分開列出 manifest profile，但兩者的實際 `stdint.h` 鏈、driver resource dir、有效 target、predefined macros 均為 null，絕不將字面候選當作實際 include 鏈。輸出 `local_observation.resource_literal_graph.files` 含候選 headers 絕對位置、SHA-256、大小；`literal_edges` 包含所有條件分支、未解 operand 和候選，並非編譯器解析。compiler hash / NDK metadata 是本機觀察，不是歷史或獨立認證。讀取不具原子性。

**不呼叫 clang**：尚無獨立確認的 compiler/resource bytes、完整 argv、driver config/response file 抑制、環境白名單、固定 include sandbox 與防並行替換證據，不能先冒險對未知 include 搜尋或 macro 環境呼叫 `-E -dM` 再宣稱閉合。profile 的 `--target=riscv32-unknown-elf` 和 `-ffreestanding` 是 manifest 證據，非 driver 實際輸出；無法證明 host-test branch 不可達。無 fallback、無臨時 source、無 object、無 target/ISA/硬體執行。未建立 unique temp 因為沒有任何預處理嘗試；未來若補齊上述前提才可使用獨佔唯一 temp 與嚴格白名單。這個步驟恆為 `passed:false`、exit 1，不是完成 closure。

注入 snapshot 僅供負向測試，不宣稱通過 inventory。測試真實 model tree 的記憶體 source/header/manifest mutations，並測 normal / `-O` CLI、惡意 argv 拒絕及不呼叫 process。

```
python -B experiments/v4160-init-mask-preprocess-closure-step/audit.py
python -B experiments/v4160-init-mask-preprocess-closure-step/test_audit.py
python -O -B experiments/v4160-init-mask-preprocess-closure-step/test_audit.py
```
