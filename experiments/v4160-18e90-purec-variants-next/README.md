# 0x18e90：更多純 C 形狀（正式 profile）

## 結論

在 pinned `ota-runtime` / `queue-consumer-a0-a5` manifest profile 下，baseline 加 28 個新形狀，C11 和 C++17 各做一輪：58 次真編譯中 48 次成功並真連結、10 次編譯失敗；**沒有一個完整函式匹配目標 8 bytes，也沒有選 a5 作 MMIO 位址暫存器**。最佳等價候選與 baseline 同為 `b7250240c8c58280`，目標為 `b7270240c8c78280`：都是 8 bytes，指令形狀一樣，但位址暫存器為 a1 而非 a5。這是有限範圍負證據，不是純 C 不可能的證明。

本實驗繼承 `../v4160-18e90-formal-profile-next/README.md` 的 owner、profile 與 caller 證據；實際 pin 檢查寫在 `probe.py`，包括 BIN、manifest、compact layout、OTA source、spec、舊 baseline、Clang、LLD 及本次 variants。新候選獨立翻譯單元，並非整合重建 formal unit。選定 profile 原有 fixed flags，**沒有額外**加入 fixed flags；除了 `-DCASE=n` 選來源分支，C/C++ flags 完整取自 manifest。沒有 asm、寄存器變數、opaque、額外編譯器內建或更改舊檔案。

假設目標實作支援整數到正確對齊的 MMIO 指標與該存取，且目標沒有另行 fault；這不是 ISO C 對硬體的保證。數學用 `uint32_t` 無號環繞、合法位移，不靠 signed overflow 等新增 C 未定義行為。MMIO 的讀寫副作用和返回值差異下列明；不是所有形狀皆可作行為替代。

## 原 caller 與返回 ABI

已 pin 的 BIN 在 `0x9c22..0x9c30` 為 `13051003eff0a0262685eff08029`：caller 在 `0x9c26` 呼叫前將 49 放入 a0，返回後立即 `mv a0,s1`，因此此 call site 不消費返回的 a0；這不能推廣到所有 caller，亦不能證明原始 C 原型。目標 `lui a5,0x40022; sw a0,12(a5); ret` 不改 a0、覆寫 a5。這裡所有候選皆宣告 `uint32_t(uint32_t)`，但讀回 MMIO 的候選實際返回讀值，不一定返回參數。大多數成功形狀返回參數但覆寫 a1 而非 a5；即使 a1 通常 caller-saved，也不能推定原韌體私有約定或其他 caller 安全。無 target 執行、模擬或整體整合驗證。

## 逐案結果

`0` 是 pin 的舊 baseline；`1–28` 對應 `variants.c` 的 `CASE`。下表同時適用 normal 與 Python `-O` 兩輪。每個成功案例連結完整函式之 object 與 ELF bytes 一致，且前 8 bytes 和完整函式均不匹配參考。分類中的「讀」為對同一 MMIO 的額外 volatile load，不是編譯器在 host 執行讀取。

| CASE | 純 C 形狀 | C11 / C++17 結果與副作用 |
|---|---|---|
| 0 | 舊 baseline | A / A |
| 1–3 | 直接寫、普通 local、const local | A / A |
| 4 | volatile local 寫入後讀出供 MMIO | E / E；local 有 volatile 存取 |
| 5 | volatile local 保存並返回 | E / E；local 有 volatile 存取 |
| 6 | volatile 指標 local | E / E；指標 local 有 volatile 存取 |
| 7–8 | uintptr_t local、base 加 offset | A / A |
| 9–12 | 無號互補、加減、拆位、旋轉還原 | A / A |
| 13–14 | 返回值無號恆等計算 | A / A |
| 15 | return 寫入 assignment expression | A / B；C++ 寫後讀一次，返回讀值 |
| 16 | 寫後返回 REG | B / B；寫後讀一次，返回讀值 |
| 17–18 | 分支選擇相同寫入／local | A / A |
| 19 | local 加減後返回 | A / A |
| 20 | 多次讀 volatile local | E / E；local 有 volatile 存取 |
| 21 | 寫前明確讀一次 MMIO（丟棄值） | C / C；寫前讀一次，返回參數 |
| 22 | 具名指標寫後讀 | B / B；寫後讀一次，返回讀值 |
| 23–25 | 返回條件式、拆位重組、local struct | A / A |
| 26 | volatile local 保存位址 | E / E；local 有 volatile 存取 |
| 27–28 | 無號減加、uintptr_t 轉換 | A / A |

- **A**：`b7250240c8c58280`，8 bytes：`lui a1,0x40022; sw a0,12(a1); ret`。1 次 MMIO store，無 MMIO load，a0 保留。共 41 個語言案例。
- **B**：`b7250240c8c5c8458280`，10 bytes：`lui a1,0x40022; sw a0,12(a1); lw a0,12(a1); ret`。1 次 store、1 次 load；共 5 案。C++ assignment expression 可形成 volatile lvalue 的讀回，此處實際產生 load；C 版 case 15 沒有。
- **C**：`b725024003a0c500c8c58280`，12 bytes：`lui a1,0x40022; lw zero,12(a1); sw a0,12(a1); ret`。1 次 load、1 次 store；共 2 案。即使 load 結果丟棄，MMIO 讀可能有副作用。
- **E**：編譯器報 `error: Stack pointer required, but has been reserved.`；每種語言各 5 案。正式 profile 本就固定 x2，未改 flags 強行通過；沒有 object/link 或函式 bytes，不能宣稱這些形狀選了任何暫存器或實際執行了 MMIO。

以上反組譯使用本機工具索引的 `C:\Users\locky\Tools\radare2\bin\rasm2.exe -a riscv -b 32 -d <hex>`，該工具非接收驗證依賴也未 hash pin。目標 bytes 反組譯為 `lui a5,0x40022; sw a0,12(a5); ret`。所有成功的 compile/link stderr 均空，沒有告警；10 個失敗皆為上述 compiler error。每個 argv、return code、stdout/stderr 及產物 hash 見收據，失敗也保留輸入和完整診斷；由於 profile 有 `-Werror`，此結論僅針對實際收集的診斷。

## 重播與負例

在 repository 根目錄，使用既存本機 Python 3，output 必須是本目錄不存在的直接子目錄：

```text
python -I -B experiments/v4160-18e90-purec-variants-next/probe.py --out my-normal
python -I -B -O experiments/v4160-18e90-purec-variants-next/probe.py --out my-optimized
```

`reviewer-p2-normal/summary.json` 和 `reviewer-p2-optimized/summary.json` 是當時產生的歷史收據；離線回歸逐案比對兩輪狀態與產物，僅重跑 `test_probe.py` 驗證這些舊收據和現存產物，**不是新編譯、新連結，也不能證明新重播結果**。`-O` 是 Python interpreter 的 optimize，**不是 C/C++ 優化旗標變更**。`verified-*`、`final-*`、`normal/` 和 `optimized/` 都是歷史輸出，沒有覆蓋。

腳本分別列出 C 和 C++ 的 29 個預期 case ID：各語言 24 個 linked，失敗 ID 為 4、5、6、20、26；合計嚴格檢查 48/10。這 10 案的完整診斷來自實際 Clang stderr，僅 output 路徑依新目錄變動；return code、stdout 與其餘 stderr 亦核對。其他編譯失敗、連結失敗、工具缺失或不符診斷均使 probe 失敗，不產生成功收據。可分別以 `python -I -B experiments/v4160-18e90-purec-variants-next/test_probe.py` 和 `python -I -B -O experiments/v4160-18e90-purec-variants-next/test_probe.py` 離線回歸。測試以獨立固定的 SHA-256 檢查本機 manifest 和 BIN，從 manifest 選定 profile，不信任收據自報旗標；以固定工具路徑、profile 和 case 重算完整 compile argv，以及包含 linker 路徑、placement、symbol 和 input/output 的完整 link argv。收據未記 cwd：從 Windows argv 推導歷史 output，再將驗證過的產物相對路徑映射至本地收據目錄；逐個讀取 48 個成功案例的 object 和 ELF，重算 hash，對 pinned BIN 執行 `accept` 並核對所有 bytes、size 和 match 欄位。兩輪逐 case 比對這些產物欄位與 hash、來源 hash、狀態；失敗案例比對 ID、return code、stdout 和僅將各 case 目錄正規化後的完整 stderr。空或變更的 output、編譯路徑、協同更改的 profile 和 argv、link 參數、偽冒 match／bytes／hash 等均有拒絕測試，亦測錯誤 case、診斷、缺工具和連結失敗。測試不認證歷史路徑、當時實際執行的工具或環境；產物 hash 由收據提供而非獨立 pin，不能排除收據與產物一併被替換。

接收器檢查 pin 的 76,800-byte BIN 和 `0x18e90` 視窗、ET_REL/ET_EXEC symbol 的完整 extent、section、relocation、object/link bytes、entry 和唯一 executable PT_LOAD 的虛擬及物理靜態映射。這不是通用敵意 ELF parser，也不證實硬體位址。

兩輪各通過 13 項負測試：真 C 原始碼把 `0x4002200c` 改為 `0x40022010` 後真編譯連結，產生 `b725024088c98280`，與目標和 baseline 均不同；以 `0x18e94` 真連結再按原 VMA 驗證則拒絕。另涵蓋越界 BIN、BIN/leaf pin 變異、單獨改 object 或 ELF 函式 bytes、entry、p_paddr，以及同時改 object 和 ELF 函式 byte 的 paired mutation。後者仍通過 object/link 一致性，卻不匹配目標，亦被 baseline 正例檢查拒絕。

沒有以額外 fixed flags 製造 firmware matching positive control。另以真 baseline 的 bytes 作測試參考，正例透過生產 `accept` 和 `byte_match` 比較完整 object/link 函式 bytes；paired mutation 重跑相同正例必須失敗。暫時將真正的生產 `byte_match` 替換為 always False，再重跑原正例必須失敗，還原後正例再次通過；此正例不是 firmware match，也不聲稱存在目標 bytes 正例。Clang 和 LLD 的執行檔 SHA-256 分別為 `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`、`fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`，版本與完整旗標見收據；Python、resource headers、環境、動態依賴和 OS 未 pin，假設無並行竄改。

未修改舊目錄或 formal source，未使用 Git、網路、安裝或執行 target；不證明 MMIO 硬體效果、其他 caller 或整個 firmware 正確性。
