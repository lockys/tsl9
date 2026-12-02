# V4.1.60 callback GP negative matrix — 未完成，fail closed

僅離線 link feasibility，不是等價核准。讀取並 hash 驗證既有 source 與 reference BIN；不執行韌體、模擬器或硬體、不發布 ELF。C11/C++17 各四 leaf 真實編譯及逐 leaf 連結，caller 僅由 reference 的 JAL 檢查，並非重連。

## Schema／政策

- `CASES[address] = (witness相對GP偏移, reference 6-byte hex, caller地址)`；`GP` 為固定絕對值。
- `CONTROL_BYTES[address] = (witness+1, gp+1, signed)`；`SHIFT_BYTES[address]` 為雙方各加 0x100；`LONG_BYTES[address]` 以 `pic` / `no-relax` 列出完整 10-byte hex。常數不從連結結果計算；尚需獨立審核。
- 每個成功 link 檢查 exact bytes、leaf FUNC/size/section、hidden witness 絕對符號與 GP 絕對符號，以及 section 和 PT_LOAD 邊界、映射與不重疊。reference、startup、caller 與原有 guards 保留。PIC 真以 `-fpic` 編譯；no-relax 以其他 flags 相同的獨立 `-mno-relax` C/C++ object 搭配 `--no-relax` 真連結。另保留一般 object 搭配 `--no-relax` 的 linker-only-no-relax 控制；兩者目前輸出相同，但編譯條件不同。各 leaf 單獨 GC，正常的 section overlap 檢查未以 `--no-check-sections` 關閉（兩個相鄰 leaf 延長時不能當作同時放置的證明）。
- 成功 compile/link 僅檢查 exit code，stdout 和 stderr 合併且未嚴格審核；readelf 同樣合併輸出後解析，不保證無其他診斷。missing witness 嚴格要求失敗、空 stdout、完整指定 LLD stderr（含兩個 references，版本/路徑敏感），任何額外診斷均拒絕。`test_probe.py` 對每 leaf／控制測試 byte 與其他 leaf byte mutation 的精確錯誤，以及混合 linker 診斷拒絕；另外以獨立 RISC-V 立即數解碼與獨立指定地址/offset/func3 驗證四 leaf 所有政策常數，並以 Popen wrapper 攔截 `main()` 真實執行的 compile/link argv（仍原樣執行），逐一精確比對 C/C++ 四 leaf 九模式完整 link argv，包括獨立固定 fixture 指定的 GP／四 witness `--defsym=...`、missing 僅缺目標、控制值、順序、flags 和 object，拒絕多餘或重複參數；依實際 ld.lld executable identity 收集所有直接呼叫（不以 `--gc-sections` 篩選），單獨核對一次精確的 `--version` 查詢後，核對 link 恰有 72 次，再比對完整 argv；對真實 trace 中一個 link 改錯其他 witness 或重複 defsym，均經同一完整 trace 比對精確拒絕，另加入不含 `--gc-sections` 的合成額外呼叫驗證數量拒絕。這些不是完整 pipeline mutation 測試。

## 執行與缺項

```
python -B experiments/v4160-callback-gp-negative-matrix/test_probe.py
python -B -O experiments/v4160-callback-gp-negative-matrix/test_probe.py
python -B experiments/v4160-callback-gp-negative-matrix/probe.py
python -B -O experiments/v4160-callback-gp-negative-matrix/probe.py
```

Android NDK LLVM/LLD 18.0.2 實跑 normal 和 `-O`，各完成 8 個正向、8 個 missing 與每路徑七控制；probe **刻意 exit 1**。可用 `--ndk-bin` 指定工具目錄。缺項包括 reference/source 身分及內容、section/bounds、symbol、missing diagnostics 的完整 pipeline mutation；object relocation HI20/LO12/RELAX 的 section identity、target symbol 與完整負例；以及超出目前解碼測試的政策獨立審核；因此無條件 fail closed，即使所有目前檢查通過也不得視為驗證完成。
