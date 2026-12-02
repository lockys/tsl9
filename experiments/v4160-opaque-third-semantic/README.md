# V4.1.60 0x14800 局部 continuation 語義

只模型化半開區間 `[0x14800,0x14812)`，不是函數入口或返回；不修改 src、原實驗、BIN，也不執行 target、模擬器或硬體。此前 1441c、149fc、14a96 片段均不涵蓋此段。

## 靜態證據

固定參考 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，長 76800 bytes，完整 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。以既有映射基址 0x8000，file offset `[0xc800,0xc812)`；實際 bytes 與獨立離線 RISC-V decode：

```
14800 83572400 lhu   a5,2(s0)
14804 0567     c.lui a4,1          # 0x1000
14806 6384e702 beq   a5,a4,1482e
1480a 0967     c.lui a4,2          # 0x2000
1480c 6386e702 beq   a5,a4,14838
14810 85ef     c.bnez a5,14848     # 否則 14812
```

離線交叉檢視：`C:\Users\locky\Tools\radare2\bin\r2.exe -q -a riscv -b 32 -m 0x8000 -c "pd 6 @ 0x14800" <BIN>`；驗證器另自 bytes 擷取 opcode、register 和 B/CB immediate、計算 branch target，並固定壓縮 LUI 指令字。不是從 src asm 推測 BIN。

## 合約

假設已進入共享 dispatcher frame，s0 是有效 RV32 位址，`s0+2` 上可完成一次對齊的 little-endian 16-bit load；沒有異常、非同步修改或 MMIO 讀副作用的模型。C 輸入是該次 load 的 16-bit 結果，不模擬指標、記憶體或 ABI。無 store、call。a5 被零擴展成 32 bit；a4 在第一個 equality 時為 0x1000，其他路徑為 0x2000。a5=0x1000、0x2000、非零其他、零分別到 0x1482e、0x14838、0x14848、0x14812。其餘寄存器與共享 frame 此段不修改，但模型不輸出或驗證它們。地址是跳轉/落入的 continuation，不代表執行續接或原函數的返回值。無法據此推定入口可達性、上游 s0 的有效性、下游語義或 runtime 行為。

C API 的 `a4`、`a5` 輸出必須指向兩個**不同、有效且可寫入**的 `uint32_t` 物件：兩個寄存器不是 alias。NULL 或兩指標相等時模型回傳非 continuation 的 0 且不寫入；其他無效指標無法安全偵測，仍違反前提。這個檢查是模型 API 行為，並非目標指令行為。

## 驗證

`python -B experiments/v4160-opaque-third-semantic/verify.py` 和 `python -O -B experiments/v4160-opaque-third-semantic/verify.py` 均實際通過。各以 C11 和 C++17 編譯本機合成測試，窮舉 65536 個 load 值，檢查 a4、a5、出口。三個實際編譯 mutants 分別反轉第一比較、改變第二常數、反轉零判斷；每個必須恰以 exit 1、空 stdout 和指定的完整 stderr `failure at 0` 被拒，crash/編譯失敗不算成功。編譯 stderr 必須空，使用獨立暫存來源快照、執行前後 host_executable 格式/架構檢查，以及結束時原來源與 BIN 快照比較。測試也檢查相等指標及各種 NULL 組合的拒絕。完整模型檢查成功時 stdout 最後一行為 JSON receipt，`model_checks_passed:true`、`passed:false`，並且仍以 exit 1 結束（overall 無條件不通過）；驗證器異常則 stderr 輸出 JSON `model_checks_passed:false`、`passed:false` 和 `error`，同樣 exit 1。不可只憑 exit code 區分兩者；測試程式本身通過才 exit 0。以 `python -B experiments/v4160-opaque-third-semantic/test_verify.py` 驗證正常、`-O` 和錯誤 receipt。正常與 Python `-O` 各執行全部模型及 mutants；這不是 target differential test、原位重建或 binary equality 證明。

驗證器固定 guard 與 compiler helper 的 SHA-256，讀取一次、驗證後直接執行該相同 bytes，最後再檢查磁碟快照；不經由 guard 動態載入 helper。Python 標準庫、compiler、工具鏈及其動態依賴、host 環境仍屬可信，未閉合或隔離，缺少或不符的固定 helper 會 fail closed。編譯器選取前即將 TMP、TEMP、TMPDIR 設為臨時目錄，編譯與測試 subprocess 的環境也覆蓋三者；這不是 OS sandbox，不能保證工具使用其他路徑，也不能防止並行攻擊或 TOCTOU。stderr 僅將 CRLF 轉成 LF 後與完整預期 bytes 比較；不正規化單獨 CR 或其他內容。來源以 bytes 快照、原樣寫入暫存並在結尾逐 byte 比對；只有 mutant 修改時才以 UTF-8 解碼及編碼。獨立暫存 fixture 測試 LF→CRLF 改動會被拒絕；測試攔截而仍實際執行編譯器，檢查傳給 C/C++ 編譯 `subprocess.run` 的環境 kwargs 中三個暫存環境變數，並非由 compiler child 觀察。測試在編譯完成後以合成 RISC-V ELF header 替換產物，確認真實 guard 明確拒絕且未啟動假檔；另以真實 host 產物確認執行後改動會被拒絕。NULL/alias 檢查覆蓋 0、1、0x1000、0x2000、0xffff。
