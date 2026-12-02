# V4.1.60 `0x2000beeb`：owner 與重置的有界證據

全程離線、只讀 BIN、未執行或模擬 target；新程式只用 Python 標準函式庫。以下是靜態指令與 source 模型，非觀察到的 RAM 或硬體狀態。

## 身分及 source

BIN `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` 長 76800 (`0x12c00`)，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，假設 offset 0 映射 `0x8000`，半開範圍 `[0x8000,0x1ac00)`。`verify.py` 對全檔及 source、origin、兩份 manifest 分別固定 hash，並核對 manifest 的 destination、origin、無 replacements、startup-data/runtime-reset profile；hash 不證明作者、工具或二進位由該 C 產生。

`src/native/startup/reset_data.c` 定義 `uint32_t tsl9_runtime_reset_ram[8790]`，置於 `.bss.tsl9_reset_ram`；其註解明言 RAM 是 nominal ELF allocation，不是硬體證明。總長 35160 (`0x8958`) bytes。以原始 BIN GP `0x20004000` 作**名義放置**時，carrier 為 `[0x20004000,0x2000c958)`；目的地 offset `0x7eeb`，為 index 8122 的 word `0x2000bee8` 之 byte offset 3。範圍推導依 32-bit word，並非 source 單獨證明的實際連結配置。

在這份重建中 data unit 擁有整個 carrier；**這個重建中的 owner 不代表原始韌體的 owner**，亦未證明 `0x2000beeb` 的原始符號、型別或語義 owner。`experiments/v4160-b0b0-formal-carrier-link/verify.py` 的獨立試驗將 `.ram` 人工放在 `0x20004000`，並以 `destination = tsl9_runtime_reset_ram + 0x7eeb` 建 section alias；那是連結試驗選定的別名，不能反推原始韌體資料符號、C 子物件型別、正式 linker 配置、native ABI 或硬體可寫性。該試驗自身整體狀態為 `INCOMPLETE_FAIL_CLOSED`。

## 原始 BIN 的 reset direct evidence

精確固定 `[0x186aa,0x186f8)`、`[0xb0b0,0xb0ba)` 和 `[0xae98,0xaebc)` 原始視窗。前者由 r2 6.2.4 唯讀反組譯；verifier 獨立解碼四個 AUIPC/ADDI endpoint，但不是完整指令解碼器：

- `0x186aa` 設 GP=`0x20004000`；`0x186b2` 設 SP=`0x20010000`；`0x186ba` 設 source=`0x1ab60`。`0x186c2` 至 `0x186da` 的無號條件與 word loop 將 128 bytes 複製至 `[0x20004000,0x20004080)`。
- `0x186de` 起建立 zero start `0x20004080`；`0x186e2` 的 AUIPC/ADDI 建立 exclusive end `0x2000c958`。`0x186ea` guard、`0x186ee: sw zero,0(a0)`、`0x186f2` 加 4、`0x186f4` 無號向後 branch 建立四 byte 步進清零區間 `[0x20004080,0x2000c958)`。目的地落在 `0x2000bee8` 這次 word store 的第四 byte；它距 zero start `0x7e68`，是零基第 8090 次 store。
- 因此，**若**從該入口正常順序執行、記憶體存取成功且無中斷或干擾，該 word store 將該 byte 設為 0；這不是實際執行、可寫性、後續狀態或重置時序的證明。

`src/native/startup/reset_ports.c` 的 GP 綁 carrier，`reset_memory.c` 模型複製 128 bytes 然後用 word loop 清至 `0x2000c958`；它依 live GP，且其 manifest scope 明確標示 diagnostic、不是完整 BIN。不要將 source 模型等同 BIN 的逐指令實作。

## 其他局部 writer 與受限 caller 機會

`0xb0b0: 97 17 00 20 a3 8d a7 e2 82 80` 靜態為 AUIPC x15、SB x10,-453(x15)、ret，SB 位址 `0xb0b0 + 0x20001000 - 453 = 0x2000beeb`。另外發現固定局部窗口 `[0xae98,0xaebc)`：`0xae9e` 的 AUIPC 和 `0xaea2` 的 LBU 也算出該位址；`0xaeb4: 97 17 00 20 a3 8b 07 02` 為 AUIPC x15、`sb zero,55(x15)`，相同目標。r2 解讀窗口：由 `0xae98` 順序進入時，該處條件分支若不跳走，`0xaea6` 又依載入值為零而跳過 store；若不跳過、記憶體存取正常且無干擾，`0xaeb8` 寫入零。其他入口、可達性與正常執行均未證明。

對全 BIN 每個 2-byte 對齊位置，獨立嘗試 **相鄰** 32-bit AUIPC/LUI 與同一非零 base register 的 SB/SH/SW；只列有效位址覆蓋該 byte 的 raw 候選：`0xaeb4`（地址 `0x2000beeb`、寬 1、rs2=x0）、`0xb0b0`（同址、寬 1、rs2=x10）。同樣掃描相鄰 AUIPC/LUI + JALR（目標清最低位後為 `0xb0b0`）無候選。這包括資料與指令重疊位置，**不證明候選皆可達，也不涵蓋非相鄰位址生成、壓縮 store/jump、間接值、其他映像等**；reset loop 也是非相鄰 base 來源的實例，不能從此 raw scan 漏掉便認為不存在。

另可參考 `experiments/v4160-b0b0-raw-callers/README.md` 對 JAL/C.J/C.JAL 的 raw 搜尋：四個 JAL 候選 `0x102e6`、`0x16272`、`0x16282`、`0x16292`；及 `experiments/v4160-b0b0-direct-edge-evidence/README.md` 中的局部上下文。這些均不是完整 caller/writer、CFG 或 native ABI。

## 重播與測試

從 repo 根目錄，Python 3 標準函式庫：

```text
python -B experiments/v4160-beeb-owner-evidence-next/verify.py
python -B -O experiments/v4160-beeb-owner-evidence-next/verify.py
python -B experiments/v4160-beeb-owner-evidence-next/test_verify.py
python -B -O experiments/v4160-beeb-owner-evidence-next/test_verify.py
```

verifier 自行核對 pin、視窗、兩個 writer 和 load 位址、錯誤 PC、carrier 首尾與 one-past、store 覆蓋邊界。測試不 import `verify.py`：讀取原始 bytes、核對固定 SHA-256 `5a6c762e1b65a828480bdf94b775e1e38ccdc155da30533f0ab3060180cddcfd` 後 compile/exec 同一份 bytes；日後修改 verifier 時須有意識地更新此 pin。測試在暫存副本建立 timestamp-and-size 相同但內容過時的 pyc，示範一般 import 會使用舊碼，而此 loader 使用新 source；normal 與 `-O` 分別檢查各自的 cache，並測試 hash 不匹配時拒絕載入。只在暫存副本建立 cache。

測試另逐 byte 突變各窗口、逐長度截斷、變異整體 BIN、錯 register/位址、合成 JALR 低位清除、掃描邊界及精確實檔候選。reviewer 合成例 `b7c7002083c7b7ee` 為 `LUI x15,0x2000c; LBU x15,-277(x15)`，結果 `0x2000beeb`；亦檢查負 immediate 的符號延伸和錯誤位移。使用 `unittest` 檢查與明確 exception，無可被 `-O` 刪去的 `assert`。掃描依賴模型與固定 BIN；合成例子不是 target 執行證據。

獨立人工反組譯使用既存 `C:\Users\locky\Tools\radare2\bin\r2.exe`（唯讀）：`-n -a riscv -b 32 -m 0x8000 -q`，分別 `pd 28 @ 0x186aa`、`pd 32 @ 0xae84`、`pd 3 @ 0xb0b0`；verifier 不依賴 r2。
