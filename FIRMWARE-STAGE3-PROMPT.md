# 階段 3 持續實作 Prompt（符號化 → 可修改韌體）

把下面整段當成一次迭代的指令；每次只完成「一個單元」，驗證通過就提交，然後回到頂端做下一個單元。
可直接餵給 /loop 或 fork 連續執行。

---

## 目標（不變）
依 `FIRMWARE-MODIFICATION-PLAN.md` 階段 3：把 ID-2966 V4.1.60 韌體裡「位址寫死」的來源逐單元改成
**符號連結**，使之能插入/刪除指令而其餘位址自動調整；同時**未修改時的重建必須與原廠逐位元組相同**。
已完成：`0x14056` 區段的 119 個外部跳轉符號化（PoC）。本迴圈推進其餘單元直到整個區段、再到其他區段。

## 硬性約束（每次迭代都成立，違反即回退）
1. **只做離線靜態**：不執行 BIN、不模擬 MCU、不連接或燒錄任何硬體、不呼叫外部服務。
2. **逐位元組相同是門檻**：任何「未加入修改」的重建，其 `0x14056..0x14C8A` 區段 sha256 必須是
   `7f08b85b4d53b734bcb01054f2c6b5e109994e21c6fe695debf57333d9be9983`；官方零-opaque 全圖建置
   （用 `src/native/receive/*.inc`，非 span14056.S）必須仍為 `0ee64183…`。不符就不是有效進度。
3. **所有產出映像標示未經實機驗證**；語義/可燒錄性不得宣稱。
4. **提交範圍最小**：只加本任務檔案；不要掃進工作樹既有的未追蹤雜項。

## 環境（固定）
- 工作樹：`C:\Users\locky\Documents\projects\tsl9-main-work`，分支 `rev-main-work`。
- 區段來源：`experiments/v4160-14056-span-asm-byte-identical/`。
- LLVM：`C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin`
  （`clang`/`ld.lld`/`llvm-objcopy`/`llvm-objdump`，`-target riscv32-unknown-elf -march=rv32imac -mno-relax`）。
- 參考 BIN：`firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`
  （檔案 offset 0xC056 = 映像位址 0x14056）。

## 本迴圈的工作佇列（依序，一次一個單元）
1. **17 個 `auipc`/lo 資料指標 → `%pcrel`**（9 個相異目標；下節有清單）。← 現在這個
2. 符號化後，用「插入一條指令」示範連 RAM 指標與跳表基底都自動調整（擴充 verify-sym.sh Part B 斷言）。
3. 區段內若還有其他寫死位址（例如殘留的 `.2byte` 壓縮外部跳轉）逐一檢視，能符號化則做、不能則記錄原因。
4. 區段完成後，把同一套方法推廣到下一個來源單元（`src/native/receive/*.inc` 或 build-source-spans 的跨段）。

## 下一單元的目標位址（auipc %pcrel 輸入）
9 個相異絕對目標，連結期以 `--defsym` 定義 `s_<hex>`：
- RAM：`0x2000C794`、`0x2000C796`
- 映像內：`0x00013F88`、`0x00013DD4`、`0x0001A6A4`（B0 車輛狀態 5-way 跳表基底，控車相關）
- 低位：`0x0000960E`、`0x00009508`、`0x00008E18`、`0x000099E8`

每對改寫為（`%pcrel_lo` 參照 auipc 自身的本地標籤）：
```
.LpcN: auipc rd, %pcrel_hi(s_TTTT)
       <addi|lbu|lhu|lw|sw|…> rd2, %pcrel_lo(.LpcN)(rd)
```
外部符號不要用 `.set`/ABS 放在 `.S`（會被組譯器以區段本地 0 基底解掉、不發重定位、破壞逐位元組相同）；
一律**未定義 + 連結期 `--defsym`**，讓重定位對最終位址解析。

## 每次迭代流程
1. 擴充 `symbolize_span.py`（或對應單元的產生器）處理本單元，產生符號化來源 + 更新 `externals.defsym`。
2. 跑驗證：
   ```
   bash experiments/v4160-14056-span-asm-byte-identical/verify-sym.sh \
     "<llvm-bin>" "<decoded.bin>"
   ```
   必須同時印出 `A: SYMBOLIZED-IDENTICAL (3124 bytes)` 與 `B: INSERT+2 LINKS …`。
3. （區段完成或改動可能影響官方建置時）另跑零-opaque 全圖建置，確認 `0ee64183…` 不變。
4. 全綠才提交：`git add` 本任務檔案 → commit（說明做了什麼、驗證結果、範圍與未解項）→ `git push origin rev-main-work`。
5. 回報一行進度（完成的單元、剩餘佇列、是否仍逐位元組相同）。

## 已知陷阱（別重犯）
- ABS/`.set` 外部符號 → 組譯期以本地 0 基底解掉 → 位移錯、破壞 byte-identity。用連結期 `--defsym`。
- 壓縮外部跳轉（`.2byte c.j/c.jal`）的 ±2KB 位移組譯期不可定 → **保留 literal**，記錄之。
- `%pcrel_lo` 必須參照對應 `auipc` 的標籤，不是目標符號。
- lld 會對未知 `_start` 警告，無害。`grep -q` 配 `pipefail` 會因 SIGPIPE 讓腳本中止 → 用 `grep -c … || true`。

## 停止條件
- 任一驗證無法回到逐位元組相同，且非本次有意插入 → 回退該改動、記錄、停止該單元。
- 需要實機/ROM 取證才能前進（例如 resident `0x40000` 契約、OTA 實際接受）→ 標記為硬體閘、交回使用者，不在離線迴圈內強推。

## 不要做
- 不宣稱任何功能已在實機可用；不把逐位元組保真講成功能完成。
- 不動非本任務檔案；不改權限/設定；不連硬體。
