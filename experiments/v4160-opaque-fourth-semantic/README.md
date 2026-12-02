# 第四候選：有界靜態調查，尚未批准模型

本次只交付 survey，**沒有完成要求的 conditional C/C++ model、獨立 oracle、host guarded tests 或 compile mutants**。不能把下列資料當成完整控制流或可原位替換證明。未執行 target、模擬器或硬體，未修改其他 src、舊 run 或 BIN。

## 範圍及真實資料

原始 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` 長 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；基址假設 0x8000。本次調查 `[0x14774,0x147ae)`（檔案 `[0xc774,0xc7ae)`，58 bytes），在 `[0x14056,0x14c8a)` 之內，不與既有 `[0x1441c,0x1443e)`、`[0x149fc,0x14a1e)`、`[0x14a96,0x14a9e)`、`[0x14800,0x14812)` 重疊。這只是候選，不宣稱單入口或可達。

離線交叉檢視：`C:\Users\locky\Tools\radare2\bin\r2.exe -q -a riscv -b 32 -m 0x8000 -c "pd 20 @ 0x14774" <BIN>`。以下為原始 bytes 及 r2 線性解碼，並非執行追蹤：

```
14774 83474103 lbu a5,52(sp)
14778 03473103 lbu a4,51(sp)
1477c a146     li a3,8
1477e a207     slli a5,a5,8
14780 d98f     or a5,a5,a4
14782 2312f102 sh a5,36(sp)
14786 83476103 lbu a5,54(sp)
1478a 03475103 lbu a4,53(sp)
1478e 5010     addi a2,sp,36
14790 a207     slli a5,a5,8
14792 d98f     or a5,a5,a4
14794 2313f102 sh a5,38(sp)
14798 83478103 lbu a5,56(sp)
1479c 03477103 lbu a4,55(sp)
147a0 9305200d li a1,210
147a4 a207     slli a5,a5,8
147a6 d98f     or a5,a5,a4
147a8 2314f102 sh a5,40(sp)
147ac 69b7     j 0x14736
```

對照用 source snapshot `experiments/tsl9-v4160-startup/src/gatt_ingress_native.c` 全檔 SHA-256 `b0ce97f95bb7f88e0c7ad2d76c46d6c6303176612c2b12ffa7e02df7b2092c08`；它是固定檢視材料，不作為原始 opcode 證據。`survey.py` 固定完整 BIN 與 source hash、候選全部 bytes 及上述四段不重疊。此腳本不是獨立 opcode decoder，表格需靠上述 r2 命令重現，不能據腳本成功訊息宣稱已完成語義驗證。

## 為何未建模

依線性解碼，候選讀 stack 的 51..56，寫 36..41，形成三個 byte pair、設定 a1/a2/a3 並跳到較早位置。若作語義模型仍需獨立解碼各壓縮指令及跳轉位移，確認記憶體地址運算與架構端序、初始 sp 和輸入 bytes、所有未改動寄存器、完整寫入順序與 exit PC。也需限定對齊、讀寫有效性、volatile/MMIO 與 alias、同步/非同步事件和例外，並以獨立 oracle 和可觀測 guard 完整測試；目前沒有這些證據。雖然線性順序無直接重疊讀寫，不能推論 frame 中其他路徑、值的意義或真實動態入口；下游 0x14736 的行為亦未建模。

## 重現及 fail-closed

`python -B experiments/v4160-opaque-fourth-semantic/survey.py` 與 `python -O -B experiments/v4160-opaque-fourth-semantic/survey.py` 均只讀資料。兩者即使靜態核對成功也固定 exit 1，並印 `partial-not-approved`；輸入錯誤亦 exit 1 並印 stderr，不能只憑 exit code 區別。沒有任何原位 binary、full-frame、完整 CFG 或 target differential test 的主張。
