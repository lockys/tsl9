# 七 leaf argv audit — blocked

這不是 argv audit 的完成品。Windows 上尚未實作並驗證能無損轉送參數的原生 executable wrapper；不能用 shell/batch 或重建的命令代替實際攔截。`diagnose.py` 永遠非零退出，僅對既有 `run-normal` 記錄的工具位置和四個保存物件檢查固定 SHA-256；工具位置來自舊紀錄，hash pin 是身分檢查而非信任根。舊物件不是本次構建的產物，亦非 byte-by-byte 新舊比較。

```sh
python -B experiments/v4160-seven-leaf-argv-audit/diagnose.py
python -O -B experiments/v4160-seven-leaf-argv-audit/diagnose.py
```

仍需實作：固定完整 source tree 和 verify script 的獨立 inventory、全新隔離 tmp copy、實際可執行 wrapper 轉呼 pin 工具並記錄 argv 和輸出、按 mode 與精確 unit path 比對 flags 和完整呼叫 inventory、同次構建四個最終 object 與 selected pins 的完整 bytes 比對，以及指定錯因的旗標／缺漏／重複負例（normal 和 `-O`）。現有七 leaf probe 的成功構建不構成本實驗的 argv 證據。未執行韌體或硬體。
