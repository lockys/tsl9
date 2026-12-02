# 四個跳表目的地：未完成的離線靜態調查

**未完成使用者要求的模型與驗證。** 這份新調查不宣稱不存在合適片段；以下有值得繼續核實的候選。沒有 C11/C++17 模型、host executable、guard 或 mutation 測試，不能把 survey 當作 local pass。

固定 BIN `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，PC = file offset + 0x8000。只讀取此檔；靜態執行索引記錄的 radare2，並非執行、模擬 target 韌體或硬體。指令數有限的線性解碼不證明邊界、可達性或完整 CFG。

從四目的地追查的觀察：`1453e` 及 `1473e` 前幾條即有 `jal ra,13ba6`；`1454a` 和 `14748` 亦先呼叫該地址。不能把這些含 call 的入口直接作無 call block。`14748` 後面經過外部 call 的 `14774..147ae` 則已有 `experiments/v4160-opaque-14774-c-model/`；不應冒稱新成果。

可研究的新候選是 `145a0..145e2`，位於 `1454a` 路徑兩個 call 之間，連續算術、六個以上 byte load 和兩個 word store，並非短調參。下一條 `145e2` 是 call，因而候選不包含它。以下 PC/bytes 為原廠反組譯，逗號省略僅為可讀性；沒有條件分支，順序 continuation 為外部 `145e2`，不包括 call：

```
145a0 83478102 lbu a5,40(sp)
145a4 03479102 lbu a4,41(sp)
145a8 5010 addi a2,sp,36
145aa a207 slli a5,8
145ac 4207 slli a4,16
145ae ba97 add a5,a4
145b0 03477102 lbu a4,39(sp)
145b4 9545 li a1,5
145b6 0545 li a0,1
145b8 ba97 add a5,a4
145ba 0347a102 lbu a4,42(sp)
145be 6207 slli a4,24
145c0 ba97 add a5,a4
145c2 3eda sw a5,52(sp)
145c4 0347d102 lbu a4,45(sp)
145c8 8347c102 lbu a5,44(sp)
145cc 4207 slli a4,16
145ce a207 slli a5,8
145d0 ba97 add a5,a4
145d2 0347b102 lbu a4,43(sp)
145d6 ba97 add a5,a4
145d8 0347e102 lbu a4,46(sp)
145dc 6207 slli a4,24
145de ba97 add a5,a4
145e0 3edc sw a5,56(sp)
```

候選的兩個 stores 是對齊 word store（需假設 sp 四字節對齊），相對 byte 讀取 39..46 與寫入 52..59 不重疊；但實體地址不別名、無 MMIO、無 fault/中斷/競態、完整 frame 可讀寫、地址計算不回繞均仍是建模前提，並非已觀察事實。亦尚未核實所有指令欄位和來自其他位置的控制流、既有實驗之完整非重疊、或確立 host register/frame 物件 alias 合約。先前 call 的副作用及其返回可達性未知；`145e2` 的效果不在此邊界內。候選不是獨立函數或完整韌體語義。

## 重播

```
python -B experiments/v4160-opaque-destinations-fresh-survey/survey.py
python -O -B experiments/v4160-opaque-destinations-fresh-survey/survey.py
```

兩次調查完成亦故意 exit 1，末行 `survey_completed:true, model_checks_passed:false, passed:false`；異常輸出 stderr 並 exit 1。腳本固定完整 BIN 身分及前後 byte snapshot，印出各目的地與候選的原始 bytes、PC、r2 decode；不驗證 r2 的依賴或 decoder 正確性，不輸出其他檔案。不改 `src`、既有 run 或提交。需要後續另立實驗實作真模型、逐項獨立解碼、以合成資料及 mutations 測試並 guard host program；本調查並未完成這些工作。
