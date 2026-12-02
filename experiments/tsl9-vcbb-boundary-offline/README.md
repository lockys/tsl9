# V4.1.60：0x1a5d1 opaque 邊界的離線靜態證據

來源：`firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76,800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。此 decoded APP 載入基址按專案既有慣例為 `0x8000`；下列 PC 對應檔案偏移 `PC - 0x8000`。hash 固定本地輸入，不獨立證明來源真偽。

先前 `experiments/tsl9-carrier-table-inventory/README.md` 把 `1a5d1` 保留為 opaque，未依 bytes 判定用途。本次限定分析一個跨越既有 provider 邊界的小型資料片段，不改動既有來源或布局：

- 原始 `1a5cc..1a5d4` 為 `56 43 2d 42 42 78 00 00`，即 ASCII `VC-BBx` 後兩個零。現有 `src/native/receive/callback_prefix_data.c` 提供前五 bytes，`src/native/receive/opaque_allowed_gaps.c` 提供末三 bytes。
- 原始 `11bfe..11c10` 的指令是 `lw a5,0(s6)`、`li a2,5`、`mv a1,s5`、`auipc a0,0x9`、`addi a0,a0,-1594`、`jalr a5`。PC-relative 算式 `0x11c06 + 0x9000 - 1594 = 0x1a5cc`；它在間接呼叫時傳入此位址及數值 5。
- **推論而非實測：** 若該間接目標將 a2 視為 byte count，則五 bytes 是 `VC-BB`，排除 opaque 首 byte `x`；但靜態呼叫點本身不證明參數意義、目標行為或資料是否為字串。不能據此刪除 `x`、推定所有讀取範圍、變更布局或宣稱可燒錄。

重現：專案根目錄執行 `python -B -m unittest discover -s experiments/tsl9-vcbb-boundary-offline -p 'test_*.py' -v`。測試核對整個映像 hash、呼叫點與資料 bytes，從 AUIPC/ADDI 編碼計算位址，並以修改與截斷輸入作負向測試。負向例同時檢查完整映像 hash 門檻，以及繞過該門檻後的選定呼叫點／資料位元組比對；並非獨立驗證每個指令語意解碼分支。這是靜態位元組證據；沒有執行韌體、模擬器或硬體，也沒有解決間接呼叫目標。
