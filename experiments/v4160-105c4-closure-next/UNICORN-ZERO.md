# 離線 Unicorn 探針：未完成獨立驗證

**結論：沒有獨立 RV32IC 執行或 256 byte 比對；不得視為通過。** 這裡只有 fail-closed 可用性探針和它的測試，不是模擬器或 differential executor。原 BIN 使用 `outer_input_probe.py` 所列的本地檔案；執行探針前檢查長度 76800 和 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。不修改 BIN 或 source。

## 本機診斷

- `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe`，Python 3.11.15：`importlib.util.find_spec('unicorn')` 為 `None`，因此 Unicorn 版本不存在，探針回報 `UNAVAILABLE`，退出碼 1。
- PATH 的另一 Python `C:\Users\locky\AppData\Local\Python\pythoncore-3.14-64\python.exe`，Python 3.14.4：同樣找不到 `unicorn`。
- PATH 搜尋 `qemu-riscv32` 和 `qemu-system-riscv32` 未找到；repo 依名稱搜尋 `*unicorn*`、`*qemu*riscv*`（新增本探針前）未找到。這不是全系統窮舉，repo 既有手寫有限模型亦不是獨立 ISA 模擬器。未安裝或連接設備。
- 即使將來 import 成功，探針僅回報版本及 `INCOMPLETE`、退出碼 1，不會假裝已執行或比較。缺少 Unicorn 自身與其相依套件、BIN 錯誤均不會被當作成功。

## 能力邊界

未執行任何原始指令：因此沒有證明任何 RV32I 或 C 指令受支援，也沒有觀察到具體不支援的指令；不能把未知當作支援或拒絕。未比較每步 PC、register、記憶體讀寫，未驗證 256 byte 或原模型的路徑負例。測試中的負例僅針對探針的 hash、工具缺失及相依失敗；獨立執行測試明確 skip。

未建立 ROM/RAM 映射或硬體模型；無法驗證存取權限、對齊、MMIO、時序、中斷、外設、真實路徑可達性或設備行為。後續實作必須從同一初始狀態使用原始指令完整追蹤至 `continuous_zero.py` 的相同停止邊界，並明確拒絕未知指令/存取後，才可宣稱對應的有限差分證據。

## 重現

在本目錄執行，下列 Python 應指向上述實際解譯器；環境設定避免產生 bytecode：

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_unicorn_zero
PYTHONDONTWRITEBYTECODE=1 python -O -m unittest -v test_unicorn_zero
PYTHONDONTWRITEBYTECODE=1 python unicorn_zero.py
```

本次正常及 `-O` 各 5 項：4 成功、1 真實 skip；探針 `UNAVAILABLE`、退出碼 1。這些成功僅驗證探針行為，不是執行模型正確性的證明。
