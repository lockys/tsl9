# V4.1.60 局部有界 gp leaf 初篩

此處只有 survey，**沒有選出新 leaf，也沒有 pure-C 或 link proof**。不是已排除整個映像中的合格候選：此初篩只涵蓋原址 `[0x10000, 0x14000)`，且只搜尋半字對齊的「32-bit load、rs1=x3，後接 16-bit ret」六位元組形狀；不涵蓋 address leaf、其他長度或其他範圍。這個區段未逐一建立純 C 覆蓋圖，不能宣稱都是未含 pure-C 的原始區塊。

離線重播（從 repo 根目錄）：

```sh
python -B experiments/v4160-next-gp-leaf-proof/survey.py
python -O -B experiments/v4160-next-gp-leaf-proof/survey.py
```

腳本只讀 BIN、驗證完整長度 76800 與 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，以基址 `0x8000` 解析，輸出 JSON 並一律 `passed: false`、exit 1；錯誤亦 exit 1。每個候選以整個 BIN 的半字對齊位置掃描原始 JAL opcode、rd=x1 和解碼目標，但原始命中未驗證實際指令邊界或真實呼叫路徑，不當作真實 caller 的證明。

| 原址 | 完整六 bytes | 不選原因 |
|---|---|---|
| `0x10402` | `03d501058280` | 已有 `experiments/v4160-10402-pure-c/`，明確排除。 |
| `0x10408` | `03c521058280` | 已有 `experiments/v4160-10408-pure-c/`，不重複。 |

範圍與模式內沒有其他命中；這不是 6–14 bytes 的完整調查，也沒有證明不存在下一個可用 leaf。後續需擴展地址及指令形狀，交叉比對既有 pure-C 覆蓋，並從反組譯確認完整函式及至少一個真實 caller，才能選定新候選和開始要求的編譯／連結正負例。未證 ABI、live gp、RAM、relocation、linked ELF mapping 或 full image；未執行韌體或硬體。
