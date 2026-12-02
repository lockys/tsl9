# 第五候選：未批准的可重播靜態 survey

**沒有交付 C continuation model、oracle、mutants 或 host executable guard。** 這次沒有完成選段可證明性的分析；不能據此認定整個範圍不存在可建模區段。以下是一個待調查候選，不是單入口、可達性或可獨立替換的證明。

## 實際檢視

原 BIN：`firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，長 76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。沿用基址 0x8000；候選 `[0x14a40,0x14a56)` 對應檔案 `[0xca40,0xca56)`。它不與 `[0x1441c,0x1443e)`、`[0x14774,0x147ae)`、`[0x14800,0x14812)`、`[0x149fc,0x14a1e)`、`[0x14a96,0x14a9e)` 重疊。

以下是固定 bytes 的離線線性反組譯，非執行追蹤：

```
14a40 9375f90f  andi a1,s2,255
14a44 2285      mv a0,s0
14a46 ef40df8a  jal ra,92f2
14a4a 631705e4  bne a0,zero,14098
14a4e 9305400a  addi a1,zero,164
14a52 6ff02ff5  j 141a4
```

交叉檢視命令（只讀，不執行 BIN）：`C:\Users\locky\Tools\radare2\bin\r2.exe -q -a riscv -b 32 -m 0x8000 -c "pd 6 @ 0x14a40" <BIN>`。腳本固定逐條 bytes，自行解析 `14a4a` 的 B-format opcode、funct3、兩個 register、位移及 branch PC；其餘反組譯目前僅為工具輸出，**未**逐欄位獨立驗證，不能當成完成的解碼。

此外，腳本將範圍內 source 中 1008 條匹配的原址 `.byte` 註記逐條與 BIN 核對；來源 `experiments/tsl9-v4160-startup/src/gatt_ingress_native.c` 全檔 SHA-256 `b0ce97f95bb7f88e0c7ad2d76c46d6c6303176612c2b12ffa7e02df7b2092c08`。這只是文字 inventory；不保證註記完整、preprocessor 活躍、無重複或 CFG 正確，不能作執行證據。

## 阻礙與後續所需證據

此候選含外部呼叫 `0x92f2`，其返回值、clobber、對 shared frame／所指物件的讀寫及是否正常返回，尚未建立可接受的 callback/抽象邊界；branch 使用呼叫後的 a0。需明確區分保留的 register、s0/s2 的來源與有效性、frame alias、read-only、callee 副作用及 fault/中斷假設，並定義 observable result 和停止於兩個外部 edge 的限制。也可以進一步尋找不含呼叫的候選；本 survey 未窮盡所有候選。

還需從固定 bytes 逐欄解出全部 register、immediate、兩個跳轉 PC，建立非同構 dataflow oracle，對有界邊界輸入窮舉，實際編譯 register/offset/branch/signedness mutants 並匹配精確錯因，可信 host executable guard 前後檢查，快照所有來源及檢驗工具，分別驗證 C11/C++17 與 Python `-B`、`-O`。沒有這些不能聲稱已證明局部模型，也不能把可能的 callback 假設當成已知 target 事實。

## 重播

```
python -B experiments/v4160-opaque-fifth-c-model/survey.py
python -B -O experiments/v4160-opaque-fifth-c-model/survey.py
```

成功執行 survey 會輸出 JSON `status: partial-not-approved`、`passed: false` 並刻意 exit 1；輸入不符時輸出 stderr JSON `status: error` 並 exit 1。兩者須依 JSON 區分。腳本在讀取前後核對 BIN 和 source 快照；不建立 host executable，故沒有可套用的 executable guard。SHA 不防 TOCTOU 或惡意並行修改。沒有執行或模擬 target，沒有 ISA differential、全域等價或原位編譯主張；沒有修改 src、舊 run、硬體或韌體。
