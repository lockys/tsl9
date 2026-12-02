# ID2580 BOOT：OTA page／256-byte helper 與保留區靜態證據表

本表只適用留存 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2580-V1.0.00-decoded.bin`，12,288 bytes，SHA-256 `650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb`。PC `0x1000` 是分析基址，非實測載入位址。ID2966 APP 是另一下載項目，兩者配對、installed 版本均未證。所有區間均為半開。

## page 到實際數值請求

假設 GATT W active、長度 1026、讀取有效、必要呼叫均正常返回；這些不是實機觀察。來源指令及逐 byte 核對詳見 [頁碼範圍](../boot2580-w-range-2026-11-01/README.md)與[擦寫鏈](../boot2580-w-erase-2026-11-01/README.md)。

| 原 PC | 靜態證據／數值結果 |
|---|---|
| `2210..2240` | page 兩 bytes big-endian；`D=((0x20020+page)<<10) mod 2^32`，unsigned guard 對 u16 恰允許 0..95。 |
| `2260..2274 → 20e6` | 每 page 按序請求 `D+0, +0x100, +0x200, +0x300`；各次須先前呼叫返回。source 是 `(payload+2) mod 2^32` 向下對齊 4，再加相同 offset，可能回繞；未對齊時有條件複製，provider 效果未知。 |
| `2108 → 3016`, `3020/3028` | 各目的向下對齊 256 後寫 address register `0x40022014`，發 erase 控制請求；W 四地址原已對齊。**不等於已知 256-byte 實體擦除範圍**。 |
| `2110 → 3044`, `306c..3084` | 各目的向下對齊 256，條件式 64 次 4-byte store：數值範圍 `[D+offset,D+offset+0x100)`。poll 可能不返回；wrapper 未以 erase 返回碼攔阻 program。 |
| `2282..229c` | 逐 word 比較 destination 與 live source，不等靜默返回；全部相等才請求空 W 回覆。不是持久化或整體映像驗證。 |

| page | 四個 helper 數值起點 | word store 聯集 |
|---|---|---|
| 0 | `08008000, 08008100, 08008200, 08008300` | `[08008000,08008400)` |
| 74（75 頁 APP 最後頁） | `0801a800, 0801a900, 0801aa00, 0801ab00` | `[0801a800,0801ac00)` |
| 75（首個 APP 範圍外頁） | `0801ac00, 0801ad00, 0801ae00, 0801af00` | `[0801ac00,0801b000)` |
| 95 | `0801fc00, 0801fd00, 0801fe00, 0801ff00` | `[0801fc00,08020000)` |
| 96、65535 | guard 拒絕 | 無 W helper 請求 |

所有允許頁的數值 word store 聯集 `[0x08008000,0x08020000)`；最後 byte `0x0801ffff`。這不表示全部頁在一次 session 必定被送出或執行。

## 保留／佔用衝突：只比較數值

下表 APP、root、BOOT、resident 低地址與 W 高地址**不同數值座標**。表中換成 `0x08000000+低地址` 只是明示的比較假設，不是已證 alias；即使數值不重疊，實體 alias、較大擦除粒度、保護及其他路徑仍可能造成衝突。

| 對象與來源 | 比較區間／假設 | W 的結果與界限 |
|---|---|---|
| ID2966 V4.1.60 名目 APP，75×1024，見 [保留稽核](../../experiments/tsl9-ota-preservation-audit/README.md) | 假設低地址 `[8000,1ac00)` 平移成 `[08008000,0801ac00)` | page 0..74 重疊；74 末端恰吻合。只證數學，不證實際為同一 Flash。 |
| APP 後段，佔用未知 | 同一假設下 `[0801ac00,08020000)` | page 75..95 數值全部落入；**不是已確認空白或可用的保留區**。若該範圍有資料則存在數值衝突。 |
| root 與候選 BOOT carrier，見 [BOOT 契約](../tsl9-ota-image-contract-2026-10-21/boot-contract/README.md) | 假設 `[0,1000)`、`[1000,4000)` 分別平移為 `[08000000,08001000)`、`[08001000,08004000)` | W 數值不重疊；不能證實體保留。`[4000,8000)` 亦非 W 數值觸及，佔用未知。 |
| resident 入口 `40000`，見 [配置](../ch32v208-layout-offline/README.md) | 假設入口點平移為 `08040000` | W 數值不觸及該點；resident 的實際範圍、類型及 alias 未知，不能推導整個 resident 安全。 |
| BOOT metadata，見 [BOOT 契約](../tsl9-ota-image-contract-2026-10-21/boot-contract/README.md) | 數值 `08077b00`；另一條路徑的 256-byte program `[08077b00,08077c00)` | W 數值不重疊；metadata 路徑本身仍請求寫入，僅 8 bytes 局部初始化，餘 248 bytes 未知。 |
| APP 設定來源候選，見 [初始化](../main-initializers-2026-10-24/README.md) | 來源點 `08077500..08077a00`，最末長度 112；包絡 `[08077500,08077a70)` | W 數值不重疊包絡；這些是候選來源參數，並非完整設定分區或已證實體儲存。 |
| resident SNV 配置候選，見 [resident startup](../resident-startup-2026-10-25/README.md) | 數值點 `08077c00` | W 不觸及該點；大小、實體位置及所有權未知。 |

其他命令、metadata 及未知所有權不能以 W 的比較排除。erase 幾何、地址映射／alias、保護、控制器狀態、裝置配置與掉電恢復均未證；不提供刷寫准入結論。

## 可重現正負測試

```sh
python -B analysis/boot2580-ota-page-conflicts/check.py
python -B analysis/boot2580-w-range-2026-11-01/check.py
python -B analysis/boot2580-w-erase-2026-11-01/check.py
```

新 checker 固定整份 BOOT hash、既有指令窗口及完整 listing hash／逐指令 bytes；窮舉所有 65536 page 與每個接受頁四個 helper，測 74/75/95/96、半開邊界及上述區間／點。負例含 active、長度、非法 page、指令窗口各點突變與無重疊邊界。來源 listing 是既有反組譯結果，byte/hash 核對不是獨立 ISA 解碼，page 算術模型亦非執行器。缺檔或 hash 不符即失敗。僅離線讀檔／host 測試；未連設備、發封包或刷寫。
