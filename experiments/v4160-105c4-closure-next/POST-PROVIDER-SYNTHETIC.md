# 0x9124 provider 後：合成正常返回的有限追蹤

`post_provider_probe.py` 接受呼叫點 0x91b4 或 0x922e、**返回之後**完整 32 registers 和 byte-addressed synthetic RAM；PC 分別從 0x91b6 或 0x9230 開始。這是假設 provider 正常跳到對應續點後注入的狀態，不執行 provider、也不推斷其保持任何暫存器或 RAM。包括 ra、sp、gp 和所有 saved registers 均由輸入指定；x0 必須為零。可將 `entry9124_probe.run(..., follow=True)` 的首次呼叫快照複製後，先自行施加任意 synthetic provider 效果。第一個 JALR 前停下，target 清 bit 0，trace 包含每條指令的 PC、解碼、執行前後全部 registers，events 按序記憶體讀寫；停點 JALR 不執行，其 register 為執行前狀態。

觀察（限模型及可映射輸入）：

* 0x91b6 起使用 live s1/s2 計算 slot，gp+166 讀 byte 後，依序以 live s0 的低 byte 寫 slot+0、以 live s4 寫 slot+8。live s3 用於 32-bit wrapping 乘 1000 再除 625；a1 為 `(1 << (s1 & 31)) & 0xffff`。所有存取同一 RAM 字節表，故先讀後寫與 alias 重要。
* 0x91e8 判斷 **完整 s0**：零時 0x922e 間接呼叫目標載自 [0x40058]；非零時從 live sp 恢復 s0、ra、s1、s2、s3、s4，再從 [0x4022c] 讀取目標，在 0x91fc 的 `jr t1` 前停止。即使 s0=256 寫入低 byte 為零，仍走非零路徑；它是 tail 間接跳轉，不應誤稱 return。
* 0x9230 的原始 `sltiu a0,a0,1` 將 provider 返回後 live a0 轉成是否為零。接著依 live sp 載入 ra/s0/s1/s2/s3/s4，sp 加 32，0x9242 return 前停止；return 目標取剛載入的 ra，不取注入時的 ra。RAM 可與 stack、slot、provider 指標重疊。

完整 SHA-256、ROM 基址與長度沿用 `entry9124_probe.py`。`run` 嚴格驗證原 BIN；`_execute` 僅供測試傳入對 in-memory mutant 重算的 digest，並非信任來源驗證。指令從 bytes 解碼，有限白名單外、未知編碼、未映射、未對齊、ROM 寫入與步數超限均 fail closed；不模型 MMIO、硬體例外、provider 內部、其他 PC 或所有可能的指令。分支若因任意寄存器或 mutant 指向白名單外即停錯。不能從合成結果宣稱實機 provider 行為；也尚無獨立 host C 投影或差分 oracle。

執行（在本目錄）：`PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_post_provider_probe`，以及 `python -O -m unittest -v test_post_provider_probe`。兩者各 5 tests 通過；涵蓋原先 probe 的首次呼叫接續、全寬 s0、讀寫順序、slot/stack/ra alias、換 sp、修改 ra、返回值、重算 digest 的 sltiu mutant、未知編碼與未映射。這些是手工預期驗證，非獨立模擬器差分。
