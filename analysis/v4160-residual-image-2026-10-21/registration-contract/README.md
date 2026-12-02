# ID2966 registration：原始位址、候選欄位與未閉契約

本目錄只做離線靜態取證。`contract.json` 固定原始 ID2966、current638 ELF、四個實際 HI／own-LOW 引用、原始指令與候選 SDK；三個原 canonical 符號仍為真正 UND，沒有產生 provider、BIN 或硬體適用性結論。

| 原位址／觀察片段 | 實際 caller 與名義 slot | 可證內容／候選解釋 |
|---|---|---|
| `19DE0`，12B | `887A/887E → 8884`，`401A4` | 原 words 為 `[8B90, 0, 85C8]`。`a0` 保持原 role-event entry 值、`a1=0`、`a2=19DE0`。候選 `GAPRole_PeripheralStartDevice` 的 role callbacks；不是 GATT read/auth callbacks。|
| `19DEC`，13B | `8DB4/8DB8 → 8DC2`、`8EE8/8EEC → 8EF6`，`40174` | `a0=306`、`a1=13`、`a2=19DEC`。13B 可完整解析成三個 AD-like TLV；呼叫者宣告長度為 13，後面三個零不納入片段。|
| `19DFC`，12B | `8FBC/8FC0 → 8FCC`，`40130` | 原 words 為 `[0, 888C, 0]`。`a0=GP`、`a1=4`、`a2=16`、`a3=19DFC`。候選 GATT service callbacks 的 write slot 指向 `888C`。|

SDK jump table 的候選基址是 `40034`，計算為 `40034 + 4 × JT index`；三個 slot 分別對到 JT92、JT80、JT63。`candidate-layout.c` 以保存的 V1.40 header，在 RV32 C11／C++17 各完成 16 個 layout assertions 的 syntax-only 檢查。這只核對候選 header 的布局，不能證實目標 resident ROM 的程式、讀取長度、保留指標方式或 callback ABI。

`8B6E` 是另一個 wrapper：將 incoming `a0` 的低 byte 放在 `SP+15`，以 `a0=305`、`a1=1`、`a2=SP+15` 呼叫 slot `40174`。它沒有物化 `19DE0`。角色事件 `8884` 呼叫後忽略 slot status，回傳原事件 word XOR 8；`8FCC` 的回傳也沒有在下一個 opaque call 前檢查。

reset `186AA..18734` 從 `1AB60` 複製 128B 到 `GP=20004000`：32 次 `LW/SW`、每次遞增 4。actual ELF 的 initializer 是唯一的原始 128B RO OBJECT。其前 64B 可按候選 16B stride 解出四筆 attribute，UUID pointer 為 `4000C / 40012 / 1AB44 / 40018`；第三筆的原始兩個 UUID bytes 是 `F1 FF`。這是複製剛完成的快照。reset 後在 `18730` 先轉交 `40000`，到 `8FCC` 之前也有多個 opaque calls，因此沒有證明 registration 當下這些 RAM 欄位仍保持初始化值。

current638 全部已捕獲 code 中，限定「32-bit STORE、base register 為 GP、immediate 0..63」的掃描沒有命中。這不是全生命週期 writer 排除：reset 的 `186D2 SW t0,0(a1)` 本身就是別名寫入反例；其他 register-derived aliases、copy destination、resident、IRQ 與未知動態入口均未閉合。不能由此將 RAM attributes 換成不可變 RO 快照。

三組 record 在 current638 都沒有已配置 storage；沒有證明原始 object extent 或 ROM 實際 read domain。若下一步加入私人 observed-byte carrier，必須分開 12B／13B／12B，保留三個 canonical UND；callback words 的數值或未來 symbolic relocation 需另行核對，不能靠同 VA 或 header 關閉 ABI。AD 的 13B 是 caller-declared 範圍，也不是對未知 ROM 過讀／保留行為的排除證明。

重播（只讀原始資料；r2 僅 disassemble；clang 僅 syntax-only，不執行 RV32）：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B './apk-analysis/tsl9-v4160-residual-image-2026-10-21/registration-contract/prove-registration.py' --check
```

`--check` 會重算固定 source／ELF／raw views／候選 layout 並逐 byte 比對 `contract.json`。五個 raw views 合計 1218B；它們是有界原碼視窗，沒有宣稱原 C 函式完整 extent。`seal.json` 固定本目錄四個檔案；核心 proof freeze 後不再變動。其他未捕獲執行、未知 caller/alias/IRQ ordering、原 ROM callback 調用及實體適用性仍未證實。
