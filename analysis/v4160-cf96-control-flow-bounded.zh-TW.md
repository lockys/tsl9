# V4.1.60 `0xcf96` 有界靜態控制流

參考 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`：76,800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，假設映像基址 `0x8000`。既有 `analysis/settings-state-inputs-2026-10-25/evidence.json` 將函式記為 `[0xcf96, 0xd048)`；54 筆記錄、178 bytes 的參考一致性可用 `experiments/v4160-cf96-window-anchor/verify.py` 檢查。該檢查不解碼指令，也不獨立證明函式邊界。

以下是依固定 bytes 和既有指令記錄作的人工靜態推導，不是執行結果。設 `record` 為入口 `a0`，`M` 為名義位址 `0x2000bf44` 的 byte，`B` 為名義位址 `0x2000bf45` 的 byte，`S` 為 `gp+228` 的 byte；若入口 `gp=0x20004000`，則 S 名義位址為 `0x200040e4`。這些不是 owner、型別或硬體可達性證據。

1. `0xcf98` 先保存 `s0` 到 stack；`0xcf9c..0xcfac` 以當時實際載入的 `record[5]` byte 右移五位得到 n，與 M 比較。stack slot 若與 `record[5]` 別名，保存操作可能影響該 byte。相等跳 `0xcff4`；不等先在 `0xcfb4` 寫 M，再讀 S。
2. `0xcfbc..0xcfc4` 的 `((S-1)&255)<=3` 恰好選 S 的 1..4。若 S 為 1..4 且 `n` 亦為 1..4，`0xcfdc` 呼叫 `0xe220(n+62,1,0)`；若 S 不在 1..4 且 `n==1`，`0xd036` 和 `0xd03a` 依序呼叫 `0xcc54`、`0xbce0`。`0xcc54` 呼叫時 `a0=1`；`0xbce0` 的 `a0` 取決於前者返回時留下的值。
3. 僅初始 M 不等 n 的路徑到達 `0xcfe0`：重新讀 M，將當時的 byte 寫 S，接著在 `0xcff0` 呼叫 `0x13c4e`。若之前沒有呼叫 provider，該呼叫的 `a0=n`；否則取決於前面 provider 留下的值。
4. `0xcff4` 載入當時的 `record[7]` 並呼叫 `0xa00c`，返回後 `0xcffc` **重新讀取** `record[7]`，再於 `0xd004` 讀 B。相等則跳 `0xd040` 恢復並返回；不等則於 `0xd010` 寫 B，重新讀 M，M 為 4 才呼叫 `0xf9ec`，此時 `a0` 是第二次載入的 `record[7]` byte。
5. 不等路徑在 `0xd026..0xd02a` 恢復 stack frame 後，`0xd02c` 尾跳 `0x13c4e`；若跳過 `0xf9ec`，尾跳的 `a0` 是第二次載入的 `record[7]` byte；若呼叫過，則取決於 provider 返回時的值。第一次普通呼叫及最後尾跳可各自發生，也可都不發生。

要依上述順序推導後續步驟，必須假設相關記憶體可存取，且經過的 provider 正常返回並維持所需 `sp`、`s0`、`gp`、返回控制流及保存的 stack slot。這些性質尚未由本分析證實。記憶體別名、provider、非同步寫入或異常可能改變重新讀取的值；不可把 M、B 或 `record[7]` 假設為入口快照。這也不證明完整 CFG、私有 ABI、provider 語義、純 C 等價或完整 BIN 驗收。
