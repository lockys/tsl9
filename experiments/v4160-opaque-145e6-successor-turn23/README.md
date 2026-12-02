# 0x145e6 successor：有限靜態解碼

在 repository root 執行：

```
python -B experiments/v4160-opaque-145e6-successor-turn23/survey.py
python -O -B experiments/v4160-opaque-145e6-successor-turn23/survey.py
```

預期 exit 1、`passed: false`；`bounded_passed: true` 僅表示本地有限檢查完成。唯讀 pinned `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，整檔前後 SHA-256 均為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。線性映射 file offset = PC − 0x8000，並不證明載入映射、可達性或執行。純 Python 按位解碼，非 ISA 執行、模擬或動態測試。decoder 有意只支援此窗口所需的 RV32IMAC 編碼子集與 standard branch/jalr；其他編碼、長指令或截斷均停止並報 unsupported，不能當成完整反組譯器。逐 byte pin，並有 opcode/register/immediate mutation 與合成截斷、負 offset、非對齊和 branch/return 邊界檢查；不修改 BIN。

## 兩個閱讀位置

僅假設前述 callee 確實返回到 0x145e6 且 sp 符合 ABI 恢復；外部 slot 未知，可任意寫記憶體及 caller-saved registers。0x145e6 的 `c.lwsp a4,40(sp)` 與 0x145e8 的 `c.lwsp a3,36(sp)` 是兩個讀取位置；不能由呼叫前資料推導其讀值或後續輸出。即使如此也未證讀取有效、無 fault 或此位置可達。

線性窗口 [0x145e6, 0x14636) 有 30 條指令；JSON 列出每條 PC、原始編碼、長度及精確寄存器/立即數。其後還有 `lw a3,64(sp)`（0x14602），`sw a4,64(sp)`（0x1462c），`sb a5,68(sp)`（0x1462e）；0x14626 將 sp+36 寫入 a2，本窗口無寫 sp。上述是編碼指定的存取，而非聲稱存取成功或推導其值。首個 control transfer 為 0x14632 `jal ra,0x82a8`，signed displacement -50058，返回位址編碼所指為 0x14636；在此停止，不解碼目標或下一段。本窗口沒有條件 branch，因此沒有 branch operands；合成測試另驗證 branch operands 與 target。

## 來源比對與限制

`src/native/receive/ota_dispatch_145e6.inc` 的檔案 SHA-256 為 `73b633043299fc857568eb17e770fdf022a59de11214ea6c70aee7699cc9f0fd`，其列示的 naked assembly 與此窗口操作、順序及 stack offsets 對照一致；`.2byte 0x1050` 是 addi a2,sp,36，末尾 JAL 是符號引用而非已連結 displacement。這是 source 表述比對，並未編譯或證明 source 與 BIN 自動等價；腳本僅報告 source hash 是否匹配，不將其作為 BIN 證據。更早的呼叫及 slot 調查可參見 `experiments/v4160-145e2-callee-contract/README.md`，其結果不是此處的獨立證明。未假設 slot 是 copy、未推論任意輸出、後續返回、別名、安全性或全局正確性。
