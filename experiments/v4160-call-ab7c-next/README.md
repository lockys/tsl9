# 0xaffc → 0xab7c：首個控制轉移邊界

離線、RV32 little-endian，假設 BIN offset 0 映射 0x8000。原 BIN 為 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，長度 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。既有 `experiments/v4160-ram-init-evidence-next/CALL-AFFC.md` 記錄 0xaffc 的 JAL：ra=0xb000，a0 是來源 byte & 31；本實驗不重新證明其上游可達性。

## 範圍及控制流

以 r2 離線反組譯為交叉檢視；`slice.py` 以逐指令精確編碼白名單驗證下列有限解碼，並非通用 RISC-V decoder。`decode` 預設驗證全檔身分；`pinned=False` 僅供截斷及變造測試，仍逐指令嚴格驗證。

| PC | bytes | 意義 |
|---|---|---|
| ab7c | 4111 | sp -= 16 |
| ab7e/ab80/ab82 | 26c2 / 06c6 / 22c4 | sw s1,4(sp); sw ra,12(sp); sw s0,8(sp) |
| ab84/ab88 | 97140020 / 83c44436 | auipc s1,0x20001; lbu s1,868(s1)，地址 0x2000bee8 |
| ab8c | 638aa402 | beq s1,a0,0xabc0 |
| ab90/ab92 | 2a84 / efd00fe7 | mv s0,a0；第一外部呼叫 jal ra,0x8202 |
| abc0/abc2 | 0145 / d5bf | li a0,0；跳至 0xabb6 |
| abb6/abb8/abba/abbc | b240 / 2244 / 9244 / 4101 | 恢復 ra、s0、s1；sp += 16 |
| abbe | 8280 | ret，間接控制轉移 |

相等路徑在 `ret` **之前**停止，回報計算出的目標 `ra & ~1`；不執行跳轉。不相等路徑在 `jal` **之前**停止，回報目標 0x8202；不更新 ra、不執行被呼叫者，也不假設 provider。所有其他入口暫存器保留；模型亦接受任意 32-bit a0，並不限於呼叫者的 0..31。記憶體是單一 byte map，按照真實指令順序先寫三個 stack word，再讀 0x2000bee8，因此重疊必須影響比較。word 以小端存取，地址模 2^32；缺少 byte 或值不合法報錯，輸入不被修改。

## 驗證

`test_slice.py` 的獨立公式 oracle 不呼叫解碼器或執行器，對比全部暫存器、完整共享記憶體、順序 trace、停止位置與目標。測試全部 256 個 byte × 呼叫者可能的 32 個 a0；另測三個堆疊保存槽各 byte 與 0x2000bee8 別名、32-bit 位址回繞、兩條分支、缺失／非法 byte、輸入不變。另以奇偶及 0、1、0xfffffffe、0xffffffff 等邊界 ra 直接斷言：相等時 ret 目標為 `ra & ~1`，不相等時停在 JAL 前且 ra 不變；以 `a0=0x100`、`0xffffffff` 及其他高位非零值搭配零或相同低位的 RAM byte，直接確認不會將 a0 截成低 8 位比較。所有白名單指令每一 bit 單獨變造及各指令截斷均須拒絕，另測全檔 hash 及長度。這是有限測試，不是形式證明；oracle 與模型仍可能共享人工理解錯誤。

```text
cd experiments/v4160-call-ab7c-next
python -B test_slice.py
python -B -O test_slice.py
```

不建置 C 投影：此處重點是可別名的 stack/全域 byte map 與精確停止邊界，直接 C 指標模型會引入額外物件及對齊假設；本次不聲稱 C11/C++17 等價。模型假設存取成功、無中斷、無並行或 MMIO 副作用；未驗證 ABI stack 對齊、實機記憶體配置、其他入口、返回後行為或完整 CFG，不是設備觀測或完整函式重建。
