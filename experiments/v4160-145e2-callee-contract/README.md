# 0x145e2 → 0x82a8：有限靜態事實

**無獨立 C model**：尾跳的 slot 實體與行為未知；因此不能逐條證明完整的記憶體效果或正常返回。這是 bounded survey，不是 firmware 執行或模擬。`passed` 永遠為 false、exit 1；`evidence_checks_passed` 只代表 pin、窗口及記憶體中證據 guard 的 mutation 檢查通過，不代表 contract 已完成。

## 重播

在 repository root：

```
python -B experiments/v4160-145e2-callee-contract/survey.py
python -O -B experiments/v4160-145e2-callee-contract/survey.py
```

唯讀 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`；全檔 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，檔案 offset = VA − 0x8000。逐 byte pin [82a8,82d2) 及 [145a0,145ea)，逐一翻轉兩窗口每 byte 的一 bit，確認 guard 拒絕；這是 **byte 證據** mutation，不是 target memory 行為測試。完整反組譯可用只讀命令（r2 路徑按本機安裝調整）：

```
r2 -q -n -a riscv -b 32 -m 0x8000 -c "pd 16 @ 0x82a8; pd 30 @ 0x145a0" firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin
```

## 入口與 caller

假設從原 dispatcher 以有效原 frame 順序進入 145a0，且各存取未 fault：`lbu` 讀 sp+39..46；先在 145c2 存 word 到 sp+52，值為 b39 | b40<<8 | b41<<16 | b42<<24，再在 145e0 存 sp+56，值為 b43 | b44<<8 | b45<<16 | b46<<24（b 為讀到的 unsigned byte）。這兩個 word 在呼叫之前完成；不是 slot 的已證輸出。145a8 指定 a2=sp+36，145b4 a1=5，145b6 a0=1，直到 145e2 無覆寫；JAL `ef307fcc` 目的 82a8，ra=145e6。被調用者之前不對 sp+36..47 寫入，caller 本區只讀其中 sp+39..46。145e6/145e8 返回後分別讀 sp+40 和 sp+36；此處連續排列不等於已證所有進入 145e6 的路徑。

## callee：唯一直接確定的記憶體操作

82a8 `lui a5,0x40`; 82ac `lw t1,76(a5)`，從 0x4004c 取動態跳轉目標。82b0/82b2 將入口 a1 乘 12（RV32 低 32 bits）；82b6 `auipc a5,0x20004` 和 82ba `addi a5,a5,-254` 得到 0x2000c1b8。82be 保存入口 a2 到 a4；82c0 設 a2=12；82c2 加入乘積。82c4 檢查入口 a0：非零時 82c6/82c8 設 a1=計算地址、a0=入口 a2；零時 82cc/82ce 方向反轉。82ca `jr t1` 是不寫 ra 的間接尾跳，零路徑 82d0 跳回 82ca。

本 call 因此向 slot 傳 a0=sp+36、a1=0x2000c1f4、a2=12，ra=145e6。若 slot 真是相容的 12-byte copy(destination, source, length)，且可正常返回，則預期寫 sp+36..47、讀 0x2000c1f4..0x2000c1ff；實際 slot 本身未證實，所以不聲稱 callee 直接讀寫該 12-byte 範圍或必然返回。若 slot 以保留的 ra 返回則到 145e6；它也可能不返回、修改 ra、fault 或有其他副作用。callee 自身只直接讀 slot word，未直接讀寫 a2 指向內容。

## 來源關聯與界限

`src/native/receive/ota_dispatch_145a0.inc` 是原位址、frame-dependent naked assembly；其 `.2byte 0x1050` 對應 145a8 的 `addi a2,sp,36`，JAL 為待連結符號，不是 source 本身就包含最終 displacement。`src/native/receive/state_access.c` 以分割 region、register/PC/control ports 表達 82a8..82d2，同樣不是獨立 C ABI；本次只核對 source 表述與實際反組譯，沒有重新編譯或宣稱二者機械逐條等價。既有 `scripts/verify-payload-record-reads.py` 對 build 作過另行設計的檢查，不能替代本次 pin。

無 index bounds、有效物件大小或別名保證；RV32 地址可能 wrap。slot 可能指向 MMIO 或其他目標；source、stack、slot 的映射、對齊、重疊、並行修改、中斷與 fault 均未證，亦不保證 copy 的次序或 atomicity。把 slot 當 memcpy 不足以推論有害重疊結果。入口 frame 的可信來源、可達性及完整返回路徑均未證。其他 caller（含不同 a0、index、a2、tail calls、間接呼叫）不可繼承本 call 的具體假設；未做全映像 caller/alias/writer 完整枚舉。
