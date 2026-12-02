# v4.1.60：af96 的呼叫邊界

離線有限解碼；BIN offset 0 映射 `0x8000`、RV32 小端。原始 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` 長 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。`inspect` pin 全檔；`decode` 從真 bytes 解出並逐欄位驗證以下所有指令。

| PC | bytes | 指令及結果 |
|---|---|---|
| afa0 | 17 07 00 00 | auipc a4,0；a4=afa0 |
| afa4 | 13 07 27 b5 | addi a4,a4,-1198；a4=aaf2 |
| afa8 | 93 06 90 09 | addi a3,zero,153 |
| afac | 33 36 c0 00 | sltu a2,zero,a2 |
| afb0 | 97 15 00 20 | auipc a1,0x20001 |
| afb4 | 93 85 35 f3 | addi a1,a1,-205；a1=2000bee3 |
| afb8 | 17 15 00 20 | auipc a0,0x20001 |
| afbc | 13 05 c5 f2 | addi a0,a0,-212；a0=2000bee4 |
| afc0 | ef f0 9f b4 | jal ra,ab08；ra=afc4 |

執行 jal 的連結和目標計算後即停止，PC 為 `ab08`，**不取指、不執行、不模擬 provider**。參數完整為 a0=2000bee4、a1=2000bee3、a2=進入此段時是否非零、a3=99、a4=aaf2；其他未寫暫存器保留。前段 `af84` 從 `(s0+3) mod 2^32` 讀 byte，右移四位與 `2000bee7` 的完整 byte 比較；相等跳往 `aff6`，不進入本段；不等時寫入該高四位並以 3 遮罩後進入 `afa0`。測試接用既有 `writer_af96.py` 的已 pin 前段解碼，窮舉來源及舊值 256×256；該前段本身並非獨立於本實驗的新解碼。

## 與既有 C 的精確對照及限制

`experiments/tsl9-input-state-decoders/src/input_state_decoders.v1.c` 的 `tsl9_input_state_decoders_block_af96`：先以 `auipc a5,0x20001` 寫 `(a5 + 0xffffff51)` 的 byte，再將 a2 與 3 相 AND；`afa0` 的 AUIPC/ADDI 配對由 `R_RISCV_PCREL_HI20/LO12_I` 重定位到 `tsl9_input_state_decoders_entry_aaf2`，相當於上表 a4；接著 a3=0x99、a2=(a2!=0)，a1 的 `0xffffff33` 和 a0 的 `0xffffff2c` 分別代表 -205/-212，最後 `R_RISCV_JAL` 指向 `tsl9_input_state_decoders_provider_ab08`。這些等價依賴連結配置把符號放在原位；C 的 PORT inline assembly、固定暫存器及 relocation/unreachable 接口不能作一般 host 函式單獨呼叫。此測試**沒有編譯或執行該 C、沒有測試其重定位或實際連結**；比較對象是獨立手寫的算術 oracle，不聲稱測到 C。

串接測試以獨立公式核對兩分支的完整記憶體映射（含未觸及的哨兵）、所有讀寫事件及順序，以及前段 PC、a2、a5；不等分支再核對呼叫邊界全部暫存器和 PC。負向控制直接將已解碼的 `sb` 換成不寫記憶體的指令，確認完整結果及具體寫入 trace 斷言都會拒絕；這不是對固件本身的變造測試。呼叫段模型不接受記憶體，因此記憶體及 trace 的觀測止於前段，呼叫段的已驗證指令均不存取記憶體。

在本目錄執行：

```text
python -B -m unittest -v test_call_afc0
python -B -O -m unittest -v test_call_afc0
```

另測每條指令每一 bit 的單獨變造（直接調 decoder，而非靠 hash）、逐指令截斷、全檔 hash、全部相關暫存器及其餘暫存器保留、連結位址，以及以假想的統一 PC 位移覆蓋 32-bit 地址回繞；位移只是算術測試，不證明固件可重定位。oracle 和解碼器仍可能共享理解錯誤；模型不涵蓋 provider、異常、中斷、設備或真實執行，也不證明區段可達。
