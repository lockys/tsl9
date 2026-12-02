# Nine-leaf fresh-object pilot — offline dependency investigation, incomplete

選定一般 unit `init-mask`（`src/native/init_mask/init_mask.c`，profile `irq-bank`），不是生成資料 unit。`audit.py` 驗證既有 tree-delta proof 腳本的固定 SHA-256，僅執行該已審閱 proof 的定義；其 `load` 驗證固定的 440 檔 inventory，記憶體建模 nine-leaf tree，並驗證 delta 和 unit mapping。沒有執行 source-prep、build script、歷史命令、compiler、target 或硬體；沒有建立 object 或更改舊 run / `src`。Pins 是本地一致性證據，不是外部授權。讀取非原子，不能排除並行替換。

## Include 和旗標缺口

- Source 的 `<stdint.h>` 與 `../irq/native_io.h`：後者由固定 inventory 驗證，SHA-256 `f98eda2e291d585b086f5e65cd4d8816855e7819350f7b93dd6002bb430a3d2e`；source 為 `a0523410a35c47575e5a3f7e3ed008fa1e5ef9b024f09c6a283250f1d936b562`。
- `native_io.h` 再含 `<stdint.h>` 和條件 `TSL9_IRQ_REGISTERS_HOST_TEST` 下的 `test_io.h`；後者不在 baseline tree 中。程式依序檢查 C/C++ profile 中直接的 `-D`、`-U`（含分離參數）；最後的直接選項若定義該 macro，即使值為 0 也拒絕。輸出僅描述這些直接選項，compiler 預設 macro、完整 argv 與環境尚未封閉，因此條件是否成立不可確證，不宣稱不可達。
- 稽核政策刻意不支援其他 function-like `-D`，例如合法的 `-DHELPER(x)=x`（含分離形式）會以 `unsupported by audit policy` fail closed；這不是宣稱 compiler 語法無效。目標 macro 的 function-like `-D` 則保守視為定義（即使參數列表格式有誤），仍依直接 `-D`/`-U` 順序判定。
- 七 leaf 舊 C/C++ `aggregate/{c,cpp}/init-mask/unit.d` 均記載 NDK clang 18 resource `include/stdint.h` 和上述 tree header。這只是歷史 dependency receipt，不證明當時 bytes。現在的 resource header 有 hosted 條件 `#include_next <stdint.h>`；profile 有 `-ffreestanding`，但 compiler 預定義、搜尋路徑和 resource bytes 均未獨立 pin，故不能嚴格排除其他間接依賴或將現存 bytes 冒充歷史證據。
- CLI 完整輸出兩種語言的 pinned manifest profile flags，包括 target、ABI、最佳化、fixed-register 與 C11/C++17。這些是局部歷史 manifest 資料，不是已驗證的完整 argv、compiler 身分或環境政策；包括可能由 driver 引入的隱含 flags 仍待確認。
- 同名舊 object 位於 `experiments/v4160-seven-leaf-aggregate/run-normal/aggregate/{c,cpp}/init-mask/unit.o`。尚缺獨立固定的這兩個 object 身分和 section/relocation 限界；不可用新輸出自行簽署 expected。沒有 fresh object，因此沒有實際 object diff，亦未宣稱 binary 比對通過。

要進入 compile 分支，先取得獨立可信且固定的 compiler/resource header 全部 bytes、預定義及 include 搜尋閉包、環境及完整 argv 政策，並固定舊 object 及其獨立審閱的 section/reloc 限界；之後才可設計 exclusive temporary snapshot、C11/C++17 實際編譯和 mutation/diff 測試。現階段一律 fail closed，輸出 `passed:false`、exit 1。

```
python -B experiments/v4160-nine-leaf-fresh-object-pilot/audit.py
python -B experiments/v4160-nine-leaf-fresh-object-pilot/test_audit.py
python -O -B experiments/v4160-nine-leaf-fresh-object-pilot/test_audit.py
```

測試攔截 `report()` 與 `report(snapshot)`（包括 mutation）中的 subprocess 與 OS process launch API，確認沒有呼叫；測試只在記憶體更動 profile、source/header 和 unit mapping；不構成 object mutation 或完整前處理器驗證。`audit.py` 中的 include 枚舉針對此固定 source/header 的直接指令，並未對未固定的 resource headers 聲稱遞迴閉合。
