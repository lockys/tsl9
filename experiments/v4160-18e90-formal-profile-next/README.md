# 0x18e90：正式 profile 下的純 C 實驗

## 範圍與 owner 核對

以 ID-2966 V4.1.60 decoded BIN（76,800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`）為參考；線性基址 `0x8000` 是既有專案假設，視窗 `[0x18e90,0x18e98)` 為 `b7270240c8c78280`。不是更早 Runtime 的映像。以下核對的是所列現有 manifest/layout 的同址來源與歷史映射，不宣稱枚舉 repository 的所有歷史副本：

| 同址項目 | 證據與實際地位 |
|---|---|
| `tsl9_flash_status_18e90` | `src/native/nv/flash_native.c` 被 `src/native/nv/nv_write_callback.c` include；後者是 `source-build-manifest.json` 中 `nv-write` / `standard`。但是 `src/compact-layout.json` 明確排除 `.text.tsl9_flash_status_18e90`，不能因其名字把 `standard` 當作此位址的 selected owner。 |
| `tsl9_ota_flash_entry_18e90` | `src/native/receive/ota_runtime.c` 的 8-byte region；`experiments/tsl9-ota-runtime/spec-v1.json` 的 `regions` 與 `integration-v1.json` 均記錄 102032–102040。`src/source-manifest.json` 和 `src/source-build-manifest.json` 均對應 `ota-runtime` / `queue-consumer-a0-a5`。compact-layout 未排除此 section；`scripts/build-compact-source-layout.py` 的後綴選址規則將 `.text.tsl9_ota_flash_entry_18e90` 選至 0x18e90，且排除前項並檢查全局無重疊。因此它是該正式 **compact diagnostic 選區**的 owner；這是依現存配置/收據的靜態歸屬，非本次重建整份 aggregate 或完整 flashable 映像。 |
| `.text.tsl9v4160.direct_closure_18e90` / `__tsl9v4160_call_18e90` | `experiments/tsl9-v4160-flash-image-integration/source-manifest.json` 的歷史 full-image 映射，producer 是 `experiments/tsl9-v4160-startup/src/direct_closure_native.c`，同時記載候選 `tsl9_flash_status_18e90`；這不是上面的 compact-layout 選區 owner，也不是證明原始專案使用相同 C 來源。 |

本次選擇 `queue-consumer-a0-a5` 是由具體 unit + region + layout 決定，而非單靠名稱猜測。`probe.py` pin 住正式 manifest、compact layout、OTA source 和既存 spec，並驗證 spec 的完整 C/C++ 旗標與正式 manifest 相同。正式 OTA 本體使用顯式 register/inline asm 和 `void(void)` 私有 port 介面；我們的候選是獨立翻譯單元，不是直接替換或重新編譯該整個 formal unit。故 profile 一致不代表整合相容，也未證實其他配置、其他版本或其他未發現的同址 owner。

## 原 caller 與 ABI

pinned BIN `0x9c22..0x9c30` 為 `13051003 eff0a026 2685 eff08029`：`li a0,49`；`jal ra,0x18e90`；返回後 `mv a0,s1`；`jal ra,0x18ec4`。對應 `experiments/tsl9-original-prebinding-settings/evidence-v1.json` 與 `experiments/tsl9-ota-runtime/spec-v1.json` 的 relocation `0x9c26`。已知 caller 在此將 0x31 放 a0，下一步覆寫 a0；這個 call site 沒有把本函式回傳值用作 C result。這不證明所有 caller 都如此，也不確定原始 C prototype。

目標三條指令為 `lui a5,0x40022; sw a0,12(a5); ret`：a0 作輸入且不改變，a5 被覆寫，無 stack。現有 baseline 的 C `uint32_t(uint32_t)` 返回輸入，對 a0 寄存器值的局部觀察相容，但不等於原 C 類型已知。profile 下 baseline 改用 **a1** 做位址暫存器而不覆寫 a5，改變實際寄存器 footprint；即使 a1 在常規 RISC-V ABI 屬 caller-saved，也不能因此推定此韌體的私有 caller 約定或所有 call site 安全。`void`、signed、pointer、64-bit variants 的介面各自不同，不能直接宣稱替代原型。無實機或模擬驗證。

## 實驗

`probe.py` 直接讀取並 pin 已發布 `experiments/v4160-18e90-register-matrix-next/leaf.c`（SHA-256 `a2a291bc18c69ec4911de3e46149234e9d968ea2fac0f5df3180edb180aa0536`），逐案寫入本目錄輸出快照，未編輯原檔。C++ 的 baseline 用 `extern "C"` wrapper include 原始 bytes，僅指定連結名稱；其餘 `variants.c` 的八個條件分支亦提供 C linkage。全部候選是純 C 表達式，無 asm 或 opaque 指令；變體透過 `-DCASE=n` 選來源分支，正式 profile 案並未增改 profile 或 global register 旗標。共 9 個結構（baseline + 8 variants），每個用正式 manifest 的完整 C11 與 C++17 旗標實際編譯，LLD `-m elf32lriscv --no-relax -Ttext=0x18e90 -e candidate_18e90_direct` 連結。詳細 argv、stdout/stderr、hash、逐案來源/物件/ELF 與第一個 8 bytes 存於收據。

| case | 結構／介面 | C11 完整 bytes | C++17 完整 bytes |
|---|---|---|---|
| 0 | 已發布 baseline `uint32_t(uint32_t)` | `b7250240c8c58280` | 同 C |
| 1 | 同介面，命名 volatile pointer | 同 0 | 同 0 |
| 2 | 同介面，base + array index | 同 0 | 同 0 |
| 3 | 同介面，return assignment expression | 同 0 | `b7250240c8c5c8458280` |
| 4 | `void(uint32_t)` | 同 0 | 同 0 |
| 5 | `int32_t(uint32_t)`，signed 轉換的超範圍結果取決於實作 | 同 0 | 同 0 |
| 6 | 同介面，struct `status` member | 同 0 | 同 0 |
| 7 | `void *(uint32_t)`，整數轉指標取決於實作 | 同 0 | 同 0 |
| 8 | `uint64_t(uint32_t)`，不同返回寬度／ABI | `b7250240c8c581458280` | 同 C |

所有 18 案的**前 8 bytes 均不等於 BIN**；完整函式也均不匹配。case 8 是 10 bytes；case 3 的 C++ 也是 10 bytes，靜態反組譯顯示其在寫入後另有 `lw a0,12(a1)`，故可能產生額外 volatile MMIO read，與 C 版不等價；不可因其他 case 相同 bytes 而假定所有語言、介面或硬體行為相同。case 0–7 的共同 C bytes 為 `lui a1,0x40022; sw a0,12(a1); ret`。case 8 多出 `li a1,0`，符合本次生成的雙暫存器返回；以上並非對所有編譯器的語言保證。整數指標及 MMIO 本身仍依賴實作與環境。

舊 matrix 曾在另一組簡化 flags 下固定 x11–x14 才得到 BIN；上表正式 profile 的九案未加入這些 fixed flags，有限試寫法均未找到 matching bytes。這不是純 C 不可能性的證明。

另以同一 pinned baseline 真正編譯、連結一個**非正式 matching control**：在正式 C flags 之外額外加 `-ffixed-x11 -ffixed-x12 -ffixed-x13 -ffixed-x14`，得到完整 bytes `b7270240c8c78280`，`match=True`。它單獨記錄於 `nonformal_control`，不計入上述 18 案，也不改 manifest/profile；不能把 control 的 match 當作正式配置的結果。

## 重播與負例

在 repo 根目錄，使用本機已安裝 Python 3；output 必須是本目錄內不存在的直接子目錄。腳本只執行 host compiler/linker，**不執行 target**：

```text
python -I -B experiments/v4160-18e90-formal-profile-next/probe.py --out my-normal
python -I -B -O experiments/v4160-18e90-formal-profile-next/probe.py --out my-optimized
```

本次 `review-p2-normal-20261112/summary.json`、`review-p2-optimized-20261112/summary.json` 均完成 18 個正式 profile 案、非正式 matching control 與全部負例，結果相同；`-O` 是 Python interpreter optimize，**不是改變 C/C++ 的 `-Oz`**。此前 `normal/`、`optimized/`、`final-normal/`、`final-optimized/`、`verified-normal/`、`verified-optimized/` 是舊收據，不是本次版本。收據含本機路徑。使用工具索引列出的 Windows NDK Clang 18.0.2、LLD 18.0.2，兩執行檔 hash pin 見腳本；Python、LLVM resource headers、動態依賴、環境變數與 OS 未 pin，假設無並行竄改。反組譯說明另使用工具索引的 rasm2 6.2.4，非驗證器依賴。

接收檢查解析 ET_REL/ET_EXEC 的函式 symbol、完整函式範圍、section/relocation、ELF entry 與唯一 executable PT_LOAD 映射，要求 object 與 linked 全部函式 bytes 一致，並另記首 8 bytes 與完整 match。額外要求覆蓋 load 的 `p_paddr + (symbol_value - p_vaddr) == expected_address`，即本實驗預期的靜態映像位址關係；原始 linked baseline 的 `p_vaddr = p_paddr = 0x18e90`，因此符合。這不是動態硬體實際位址的證據。不是通用敵意 ELF parser，也不是完整正式建置測試。以下負例每次均實際通過：

- **真 C 錯地址**：將 baseline 的 MMIO `0x4002200c` 改為 `0x40022010`，以同 profile 真編譯、連結，得 `b725024088c98280`；不同於 BIN 和 baseline，baseline bytes 比較明確拒絕。此案不是只改 ELF metadata。
- 以真實 C 編譯並 link 至 `0x18e94`，以原位址接收時拒絕 `function address`。
- BIN 視窗超界拒絕 `BIN range`；修改 BIN byte 拒絕 `bin digest`；修改來源 byte 拒絕 `leaf digest`。
- 實際 raw ELF function byte 與 raw ET_REL byte 各翻轉一 bit，拒絕 `object/link bytes`；改 ELF entry 拒絕 `entry`。單獨將原始 linked ELF 的 `p_paddr` 加 4，拒絕 `PT_LOAD physical mapping`。
- 對 nonformal control 的 object 與 linked ELF 同一函式 byte 同時翻轉一 bit，兩者仍一致，接收結果為 `b6270240c8c78280`、`match=False`；原產物不變。將比較器替換成恆回傳 False，原 matching control 的必要檢查會以 `matching control failed` 失敗，證明該正例可抓到 false-always 比較。

沒有改正式 source/guards、global flags，也沒有 Git、網路、安裝、target 執行或模擬。沒有驗證 MMIO 可用性、fault、外部呼叫者、ABI 整合或整個 firmware。由於本次只對候選做獨立靜態編譯連結，匹配與否不能證實執行效果或整體重建正確性。
