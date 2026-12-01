# 階段 3 盤點：兩段來源 span 的符號化狀態

> 離線靜態盤點，未執行、未碰硬體。對象：V4.1.60 映像在 `0x14056` 讀碼 span 以外的
> 兩段來源 `[0x8000,0x14056)` 與 `[0x14C8A,0x1AC00)`（約 73.7KB）。

## 結論

這兩段來源**已經是符號連結**，不是凍結字面位址。它們由
`scripts/build-compact-source-layout.py`（經 `build-source-spans.py`）以 **296 個真實來源單元**
（`action-dispatch`、`boot-original`、`boot-vectors`、`callback-*`、`adc` …）編譯後，由 `ld.lld`
以符號重定位連結而成；跨參照（分支、跳轉、資料指標、表格差值）全部是重定位，交由連結器計算。

因此「把位址寫死的來源改成符號連結」在這兩段 span **於參照層面已達成**。唯一還是凍結字面的，
只有 `0x14056` 讀碼 span 的 `.inc` 片段裡少數**壓縮/佔位指令編碼**（見下），那是逐位元組保真所需、
與原作者同一理由保留，不是跨參照位址。

## 量測（可重現）

來源單元物件的重定位型別直方圖（c 模式 296 個 `*.o`，共 **5296** 筆）：

| 重定位型別 | 數量 | 意義 |
|---|---|---|
| `R_RISCV_JAL` | 1552 | 4-byte 跳轉（符號） |
| `R_RISCV_BRANCH` | 1375 | 條件分支（符號） |
| `R_RISCV_RVC_JUMP` | 862 | 壓縮跳轉（符號） |
| `R_RISCV_RVC_BRANCH` | 830 | 壓縮分支（符號） |
| `R_RISCV_PCREL_HI20` / `_LO12_I` | 215 / 215 | PC 相對資料指標（符號） |
| `R_RISCV_ADD32` / `_SUB32` | 86 / 86 | label 差值（表格/偏移，符號） |
| `R_RISCV_32` | 70 | 絕對 32-bit 位址（符號） |
| `R_RISCV_CALL_PLT` | 5 | 呼叫（符號） |

重現：
```
python scripts/build-source-spans.py --tool-dir <llvm-bin> --out <new-dir>
find <new-dir>/build/source/c -name '*.o' -print0 \
  | xargs -0 <llvm-bin>/llvm-readobj --relocations \
  | grep -oE 'R_RISCV_[A-Z0-9_]+' | sort | uniq -c | sort -rn
```

全 `src/` 搜尋「看起來像映像位址的 `.2byte/.4byte/.word` 字面」只命中 `0x14056` span 的
`src/native/receive/ota_dispatch_*.inc`（7 檔 9 處），且內容是指令編碼
（`.2byte 0x1050`、`.4byte 0x000000ef` 等壓縮/佔位編碼），**非跨參照位址字面**。其餘來源 0 命中。

## 這對階段 3 的意義（重新定位剩餘工作）

- **參照層面**：全圖「位址寫死」已基本消除——73.7KB 來源 span 本來就符號化；`0x14056` span 也已在
  `experiments/v4160-14056-span-asm-byte-identical/span14056_sym.S` 符號化並證明是全圖 drop-in
  （`0ee64183…`）。唯一不可化約者為壓縮外部跳轉（±2KB 組譯期不可定），保留 literal。
- **剩餘的是版面層面**：目前版面由 `src/compact-layout.json`（sha 釘死）把各單元 section 釘在固定
  位址以逐位元組重現映像。要做到「插入指令、其餘位址自動調整」，需把**釘死版面**換成**連續自動
  版面**的連結腳本（符號自然解析），這與「未改時逐位元組相同」會有張力，需專門處理、單獨驗證。
- 其餘硬體閘（resident `0x40000` 契約、OTA 實際接受）維持交回使用者，不在離線迴圈內。

## 版面連續性（已量測，為版面自動化去風險）

要把「釘死版面」換成「錨點連續自動版面」，前提是兩段 span 內無間隙/padding 需保留。
以 `experiments/v4160-source-unit-symbolic-proof/probe-span-contiguity.py <spans-build-dir>` 量測
linked ELF 的 allocated sections：

```
span [0x8000,0x14056): sections=4464 bytes=49238 internal_gaps=0 tail_gap=0  CONTIGUOUS
span [0x14c8a,0x1ac00): sections=1805 bytes=24438 internal_gaps=0 tail_gap=0  CONTIGUOUS
RESULT: ALL SPANS GAPLESS (anchored auto-layout is byte-reproducible)
```

共 6269 sections、73676 bytes、**0 間隙**。這與 `build-source-spans.py` 的組裝邏輯一致（它只在
`spans[-1]['end']==start` 完全相鄰時合併，且最終必須收斂成恰好兩段 `[(0x8000,0x14056),(0x14C8A,0x1AC00)]`）。

**意義**：來源 span 本就是「位址順序、背靠背、無 padding」。所以把各 unit section 依位址順序從基底
連續排佈的錨點 linker script，未修改時即可重現同樣位元組（無 padding 需保留）；再加上 5296 筆符號
重定位，插入一條指令時下游 section 會整體位移、交叉參照自動重算。**版面自動化因此可行、且無間隙需
特別處理**；剩下的工程是產生「依位址順序的 section 排佈腳本」以取代 `compact-layout.json` 的釘死位址。

## 下一步（建議）

1. 以單一來源單元做「版面自動化」PoC：取一個自足單元，改以符號大小而非釘死位址連結，證明未插入時
   仍逐位元組相同、插入一條指令後該單元內與對外符號參照自動調整。
2. 逐步把 `compact-layout.json` 的釘死 section 位址改成「錨點符號 + 自動排佈」，每步保持
   全圖 `0ee64183…`（未修改時）。

全程離線靜態；產出標示未經實機驗證；語義/可燒錄性未證。
