# V4.1.60：149fc dispatcher 分支的獨立 C 語義實驗

## 盤點與選取

目標是 `src` 中 C 編譯出逐位元組相同 BIN，尚未完成。`analysis/v4160-exclusion-inventory.md` 記錄 dispatcher 3,124 bytes 雖由片段編譯驗證，實際片段是 asm，另有4 bytes opaque provider；不等於 C 語義。`src/native/receive/ota_dispatch_149fc.inc` 即是 naked asm。`analysis/round82/README.md` 記錄另一產品路徑仍有 `__tsl9_opaque_address_19d10`、`__tsl9_rom_entry` 未解及最終配置問題；它與這個 dispatcher 候選路徑不能混為同一份 link 收據。既有 `experiments/tsl9-v4160-ota-handler` 是另一個 9c4a handler 的語義模型，不涵蓋本段。

選定半開區間 `149fc..14a1e`，其為共用 dispatcher frame 的 continuation，不是獨立原廠函式。此實驗只模型化到跳往 `1411a` 前的 a0/a1/a2，沒有改動 src 或接入 image builder。

## 原廠 BIN 靜態證據

輸入 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。採用已知載入基址 `0x8000`，位址 `149fc` 對應 file offset `c9fc`。本地離線命令：

```
C:\Users\locky\Tools\radare2\bin\r2.exe -q -a riscv -b 32 -m 0x8000 -c "pd 10 @ 0x149fc" firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin
```

原 bytes 與 decode（非產碼）：

```
149fc 03450400 lbu a0,0(s0)
14a00 1147     li a4,4
14a02 9307f5ff addi a5,a0,-1
14a06 93f7f70f andi a5,a5,255
14a0a 6364f700 bltu a4,a5,14a12
14a0e ef607fce jal ra,b6f4
14a12 03460400 lbu a2,0(s0)
14a16 9305200a li a1,162
14a1a 6ff00ff0 j 1411a
```

因此第一次 unsigned byte 的 1..5 才呼叫 `b6f4`；0 經減一及遮罩為255，6..255則大於4。無呼叫時 a0 保持首次讀值；有呼叫時 a0 是未知 callee 回傳。後續 a2 為 fresh load，即使 callee 改變該位址。語義模型以 callback 描述未知 callee，假設其返回且保存 s0 所指位址（通常 ABI 條件）；可由 callback 改變該 byte。這不證明 callee 實作、別名、非同步硬體作用或完整暫存器及 frame，亦不執行續接目標。`1411a` 會覆寫 a0，因此此處的 a0 僅是跳轉前的值，並非該續接後的結果。

## 驗證

`python -B experiments/v4160-149fc-semantic/verify.py` 在暫存目錄編譯並執行本機 C 測試（不是韌體或模擬器）。逐一測試256個輸入，包含0/1/5/6/255，每個輸入使用四組 callback 寫入值及返回值，涵蓋 0、等於輸入及 32-bit 全寬值，驗證呼叫次數、參數、返回值與 a1/a2。二次讀取僅透過合成 callback 修改 byte 後的結果觀察；不驗證無 callback 時的讀取次數。四個實際編譯的語義反例（排除5、納入0、用 a0 取代重讀、丟棄返回值）均須以錯誤碼 1 及各自預期的 failure at 訊息被拒絕，crash 不算成功。測試固定原 BIN SHA-256 及34個基準 bytes，並確認修改其中一 byte 被拒絕。亦可用 `PYTHONOPTIMIZE=1 python -B experiments/v4160-149fc-semantic/verify.py` 驗證最佳化模式；測試使用既有 host compiler 探測器，不修改它。

此 C 是有條件、局部的語義模型；測試是合成 host 測試，與原始指令靜態推導對照，並非執行原韌體的 differential test。**沒有證明 C 編譯結果與原34 bytes 相同，更沒有完成只用 src 的 bit-identical BIN**；連接配置、其他非語義片段及 providers 仍需處理。未執行韌體、模擬器或硬體。
