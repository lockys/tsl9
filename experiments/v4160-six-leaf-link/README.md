# Six-leaf link：未完成

本次先對既有 fixed snapshot 執行：

```sh
python -B experiments/v4160-six-leaf-aggregate/audit.py --work experiments/v4160-six-leaf-aggregate/run-01
```

退出碼為 0；C、C++ unplaced 和 alias-linked objects 的既有四 leaf audit 及兩個 GP leaf 的 HI20、LO12_I、配對 RELAX、hidden witness 與 caller relocation inventory 通過。這是 object 靜態檢查，不是最終 link 或機器碼語意證明。audit 結果輸出至臨時檔，沒有修改已有實驗。

尚未實作 six-leaf link probe，也未完成 object/address pin、13 個 undefined 的 strict link、gp/witness 正反例、six-leaf 最終 bytes / caller JAL、6264 個 non-leaf section 對同工具 four-leaf baseline 的 VMA/size/bytes 比較、6266 sections / 73672 bytes digest、PT_LOAD 或 mutation 精確原因檢查。不能根據既有 isolated GP leaf 或 four-leaf 實驗推斷這些要求已通過。未執行韌體、模擬器或硬體；未產生可刷寫映像。
