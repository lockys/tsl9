# OTA dispatcher carrier 盤點

> 以下表格是歷史 130-byte 盤點；兩段均已重建。現在靜態 builder 選取的 `[0x14056,0x14c8a)` 共 3,124 bytes 均來自編譯片段，直接選取的 opaque code 為 0。見 `experiments/tsl9-ota-dispatch80-source/README.md`。

## 現況與下一步驗證

條件式完整映像診斷不是將片段物件直接連到最終 ELF：它先分別在原址、以 `--no-relax` 編譯／連結並與 carrier 比較，再把結果拼成 `.byte` 物件；片段有共用 frame、跨片段入口和 branch，獨立呼叫不成立。個別連結中的外部絕對位址只是數值見證。完整診斷在三個有條件的資料別名及 TX RAM 模型下，strict link 仍缺 `tsl9_boot_resident_40000`；給 0x40000 數值後可產出無 `PT_LOAD` 的診斷 ELF，並非證明 ROM 內容或 ABI。三個別名的全域索引邊界及 RAM 所有權仍未證明（見 `experiments/tsl9-conditional-data-providers/README.md`）。

本次選擇安全的驗證改進：在診斷重新組裝時直接檢查整段與 carrier 一致，避免排序或遺漏片段僅在下游映像雜湊才被發現；報告亦明確列出 3,124 bytes 重組 code、4 bytes 直接選取的 opaque defaults `[0x1a69c,0x1a6a0)`，及非直接片段物件連結。`opaque_original_bytes=3128` 是兩段原始載體大小，不是目前直接選取的 opaque code 數。載體仍是比對依據，不是獨立來源證明；其他資料／ROM 問題不因此消失。歷史 R82 的兩個 UND 屬另一 strict 配置，不能直接與此條件式配置的一個 UND 相加或替換。

測試 `python experiments/tsl9-ota-dispatch-inventory/test-reassembly.py` 涵蓋截斷、重排及位元組變異；搭配下方 inventory、boundary 與 `scripts/verify-conditional-full-payload-link.py` 的 C/C++ 診斷。均不執行韌體，不證明完整語義或硬體可用。

## 歷史盤點

範圍以半開區間表示。依目前 `scripts/build-v4160-source-candidate.py` 的 `selected` 串接及各片段的原 carrier byte 比對範圍，`[0x14056,0x14c8a)` 共 3124 bytes，2994 bytes 選自編譯片段，**130 bytes 仍直接取自 carrier**：

| 區段 | bytes | 靜態線索 |
|---|---:|---|
| `[0x14122,0x1417a)` | 88 | 由 0x140aa 的條件分支到達；含比較迴圈、跳轉與對 0x13e0e、0x13dd4 的呼叫。|
| `[0x141ac,0x141d6)` | 42 | 由 0x140cc 的條件分支到達；0x141bc 亦是既有 0x14c7e continuation 的跳轉目標。含 PC-relative 地址組、對 0x9124 的呼叫與分支。|

選取順序、連續性及原 carrier SHA-256 可重現：

```sh
python experiments/tsl9-ota-dispatch-inventory/verify.py
python experiments/tsl9-ota-dispatch-boundary/verify.py
```

本次兩者通過。前者列出兩段的完整 hex，檢查 builder 片段比較範圍連續無重疊、直接選取的 carrier slices，以及 carrier hash `7f08b85b4d53b734bcb01054f2c6b5e109994e21c6fe695debf57333d9be9983`。它是靜態建置策略盤點，**不編譯或驗證片段內容**；比較範圍與選取名稱也不等於已驗證執行語義。另有 4 bytes 的獨立 opaque payload `[0x1a69c,0x1a6a0)`，不屬本 dispatcher，故不計入 130 bytes。

下一個實際候選為 `[0x14122,0x1417a)`：`experiments/tsl9-v4160-startup/src/gatt_ingress_native.c` 保有逐指令記錄及 relocation；第一條 0x14122 為 `0x4791`（`c.li a5, 4`），0x14124 分支至共用 epilogue 0x14098。下一段亦有同一紀錄，可依既有 fragment 模式重建，必須保留原 stack frame、原位址和 cross-fragment 分支/呼叫，並逐條核對 relocation。兩段並非可獨立呼叫函式，不能用線性反組譯暗示完整 CFG 或忽略其他入口。

本次環境 PATH 未找到 clang 或 ld.lld，故未作來源實作或聲稱新的 C/C++ 原址編譯、連結、mutation 和完整整合測試；有可用 RISC-V LLVM 工具鏈後應先對候選建立這些測試，再替換 builder carrier slice。既有 `experiments/tsl9-ota-dispatch78-source/README.md` 是先前最後片段的歷史驗證，不是本次重跑。`0x14c8a` 起為已重建獨立函式，不應向後跨界；邊界驗證使用本地 diagnostic image 與 ledger，並非獨立原廠 provenance。以上均為靜態證據，不證明硬體行為、ROM 相容或可刷寫。
