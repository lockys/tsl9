# TX 有界模型：獨立指令引擎可用性檢查

本次只讀檢查，未安裝套件、下載資源或刷寫。結論：在下列已檢查環境中，沒有找到可用的獨立 RISC-V 執行引擎；因此**沒有進行指令級執行、暫存器／記憶體／事件比較，或實際指令 bytes 突變控制**。不能把現有人工模型的通過結果當作獨立驗證。

## 檢查範圍

- Windows 目前 PATH：`qemu-riscv32`、`qemu-system-riscv32`、`spike`、`renode`、`gdb-multiarch` 均未找到；`where.exe` 亦未找到前三個的可執行檔。`C:\Program Files\qemu`、`C:\msys64\usr\bin`、`C:\tools\qemu`、`C:\Program Files\Renode` 不存在。
- Windows 當前 Python（Hermes venv）、Python 3.14，以及 uv 的 Python 3.11.15、3.12.13：`importlib.util.find_spec` 對 `unicorn`、`qiling`、`riscemu`、`angr` 均為空。
- 已註冊 WSL Debian：PATH 未找到 `qemu-riscv32`、`qemu-system-riscv32`、`spike`、`renode`；預設 `python3` 未找到上述四個模組；常見 `/usr/bin`、`/usr/local/bin` QEMU 路徑及 `/usr/lib/*/libunicorn*` 未找到相關檔案，`dpkg-query` 未列出所查 QEMU/Unicorn 套件。
- WSL 另列出 `podman-machine-default`，未啟動或檢查其環境；亦未窮舉其他虛擬環境、非 PATH 位置或所有可能的模擬器。因此這是上述環境的可用性結果，並非機器上絕不存在引擎的證明。

## 現有模型回歸

`python -m unittest discover -s experiments/tsl9-tx-loop-behavior -p 'test_*.py' -v`：6 項通過，包括固定視窗驗證、重疊、預算及模型層 checksum 突變。此突變改的是 Python 模型而非候選機器指令，不能證明指令級控制有效。模型範圍、固定影像及限制見同目錄 `README.md` 和 `compare.py`。

## 後續可重現的驗證條件

若有可信且已安裝、支援目標 RV32 壓縮指令的獨立引擎，應從 `compare.py` 指定的兩個影像檢驗大小與視窗 SHA-256 後，直接載入 `[0x8b0a,0x8b6c)` bytes；以相同初始暫存器、預映射記憶體及現有測試狀態執行，各自停在尾跳前，對照有序讀寫事件、最終記憶體與可比較的暫存器。須處理兩版不同 PC／控制流與引擎記憶體 hook 語義，設指令預算並拒絕缺頁；另對候選實際指令 bytes 做可執行的受控突變，確認至少一個測例偵測到差異。還應逐版與人工模型核對，不能只比較兩個實際影像彼此。

即使未來上述比較通過，也僅涵蓋所選有界狀態與一般記憶體假設；不涵蓋例外、MMIO 副作用、中斷、DMA、尾跳目標、完整 TX 或硬體，不能作為刷寫安全證明。
