# VC-BB 後繼 0x10dcc：完整本體靜態控制流

## 已有工作與範圍

`experiments/tsl9-11356-independent-offline/README.zh-TW.md` 的非零 `[B+1]` 路徑會呼叫此函式，B=`0x2000bfc8`；其可達性受該報告的前提限制。`analysis/action-dispatch-2026-10-24/provider-contracts.json` 已記錄本體邊界、記錄結構及部分參數，`evidence.json` 有完整 listing，並非首次發現；這裡補上所有出口、返回值來源、精確狀態位址和呼叫後資料流。靜態入口 `[0x10dcc,0x10e82)` 為 182 bytes、65 條指令；不宣稱排除間接跳入或其他入口。

對照原始 ID-2966-V4.1.60 decoded 映像（映像基址 `0x8000`，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`）；該區段 SHA-256 `52369fcdb54dd4df63829d1d2d746e08ffe8f3556a04e361175ad9612e99fdfd`。下述基於既有 listing 及原始 bytes 靜態推導，非執行觀察；假設可讀寫記憶體、指標有效，呼叫正常返回並遵守 ABI。例外、中斷、競態或外部副作用可改變結果。

## 控制流與資料流

1. `10dcc..10ddc` 無條件寫 `[B+25]=0`（`0x2000bfe1`），再讀 `[B+24]`（`0x2000bfe0`）。後者非零即走 `10e6c` 尾跳；入口 a0 不影響判斷。前一個 11356 路徑先寫 `[B+24]=0`，但中間仍可能有並行修改。
2. `[B+24]==0`：**只讀一次** `[gp+88]` word 作基址 P，以 P、P+6、…、P+246 掃描 42 筆。每筆讀 `lhu(P+i+4)` 及 `lhu(P+i+2)`，組合 `(high<<16)|low`；任一非零立刻走 `10e6c`，不再掃描。42 筆全部為零才建立 32-byte stack frame，保存 ra、s0–s3，呼叫 `10d9a`。此掃描期間本函式無外部呼叫，但仍不能假設無並行變化。
3. `10d9a` 是直接呼叫，不是 ROM slot。依 `analysis/action-primitives-2026-10-24/evidence.json`，它依序讀 halfword `0x2000bfee`、`0x2000bffa`、`0x2000c006`，遇首個等於 `0xfffe` 時分別返回 0、1、2；都不等返回 3。這是該依賴的靜態摘要，非本測試對它的 bytes 驗證。
4. `10e0e` 對其結果作 **unsigned** 比較：大於 2 直接恢復 frame 並 `ret`，a0 保留該結果；正常依上述被呼叫者，其值是 3。否則從 offset 0、43、86 最多做三次：每次重新讀 `[gp+92]` word 和 `[0x40040]` word，以 `(a0,a1,a2)=([gp+92]+offset+3,0,6)` 呼叫該間接目標。返回非零則下一項；三次均非零時還原並返回，a0 是第三次間接呼叫的返回值。返回零則立即停止，進入尾跳。函式沒有將 `10d9a` 的 0、1、2 當作迴圈索引使用。
5. 兩類尾跳：初始旗標非零或任一記錄鍵非零走 `10e6c`；間接呼叫返回零走 `10e4a` 並先恢復 frame。兩者均載入 `[0x40058]` word 作目標、從 `[B+12]` (`0x2000bfd4`) 讀 unsigned byte 放 a0，設 a1=2、a2=16，最後 `jr t1`。間接目標決定是否返回及最終 a0；不能把 slot 位址當作函式本身。無 frame 的入口分支經 `10e80 → 10e6a`，不可誤認為 restore。

`[gp+88]` 指向的 42 筆及 `[gp+92]` 指向的三個候選只是地址算術；gp 初值、配置大小、資料所有權、實際 mapping、record 欄位用途、兩個 slot 安裝的目標及其副作用均未由本體證明。尤其 `[0x40040]` 的返回零只證明此處分支條件，不能據此命名其具體操作或成功語意；`[0x40058]` 的 2/16 不是已證時間單位。`10d9a` 的比較值亦不證明那些 halfword 的業務意義。表不變、無並行、被呼叫者終止等皆非真機保證，也不能憑此證明 VC-BB 入口或裝置行為。

## 重現

```
python -B experiments/tsl9-10dcc-independent-offline/verify.py
python -B -m unittest discover -s experiments/tsl9-10dcc-independent-offline -v
```

測試離線核對完整映像和區段 hash、既有 listing 的 65 個連續指令 bytes/長度；從 bytes 獨立解碼全部 8 條直接分支／跳轉目標與 4 組 AUIPC+byte 存取位址。負向測試另核對篡改／截斷影像與篡改 listing 的拒絕；影像變異先由完整 hash 擋下，不是逐一測試各解碼分支。它不完整解碼指令、不驗證 listing 其他助記詞語意、不驗證 10d9a 的本體，也不是機器碼級執行或所有狀態的動態測試。未執行固件、未接觸硬體。REA MCP 未提供，使用倉庫既有靜態 evidence 與本地 bytes；沒有冒稱 REA 證據。
