# Writer → 0xf058：有限離線投影

讀取原 APP v4.1.60 decoded BIN，全檔 SHA-256 固定為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；位址減 `0x8000` 為檔案偏移。逐 PC 的指令 bytes 與原檔比對。這是固定指令字典的局部語義解碼器，並非通用 RV32 模擬器；未知或變動 bytes fail closed。

從 `0xbd6e` 實行，儲存原 RA 與 a0 的低 byte 後，`0xbd7a` 的原 JAL 寫 RA=`0xbd7e` 並真正將投影 PC 轉到 `0xf058`。此處以完整 32-bit a0 判零：`0x100` 雖然寫出的 byte 是零，仍走非零分支。非零時讀取 GP+0x54 的 32-bit pointer 和其 +3 的 byte，高兩位為 1、3、其他時 a2 分別為 25、40、32；設 a0=`0xedf2`、a1=1、a3=0，停在 `0xf088`、外部 `0x9124` tail JAL **之前**。零時再分配 stack、保存 JAL 的 RA、設 a0=`0xedf2`，停在 `0xf098`、外部 `0x90b0` 首個 call **之前**。外部 JAL bytes 有驗證但未執行。

測試使用另寫的狀態 oracle，比較完整 32 registers、全部共享記憶體、每次資料讀寫及嘗試事件與指令 trace；測試 256 個低 byte、5 種高位（含 0x100）、結構 byte 高兩位 0..3，以及目標 byte 與結構 byte 別名。另測 saved RA stack slot 作為 GP pointer 的讀寫別名。每個成功路徑上資料存取的各 byte 均測拒絕，另測缺頁、別名讀取失敗後保留先前寫入；指令與邊界 bytes 單 byte mutation 均須拒絕。這不是所有高位、pointer、別名或 fault 組合的窮舉。RAM 缺 byte 或拒絕即 fault，word 存取原子，事件在檢查前記錄；code/RAM 分離，不模擬 alignment trap、MMIO、硬體例外、並行或 self-modifying code。

## Review 補強

零與非零路徑的每一個成功資料存取，逐 byte 注入拒絕；包含零路徑 `0xf096` 的四 byte stack store。獨立直線規格 oracle 對每個資料 fault 比較原因、PC、完整 32 registers、全部 RAM、trace 與 events，包括先前已提交的寫入，以及失敗 word 的完整原子性。缺 byte 測試也使用同一 oracle，比對可能更早發生的 fault；覆蓋目標 byte 與 pointer/stack 的指定別名。這不聲稱窮舉所有 fault、所有別名或指令 fetch fault 的完整狀態。

測試另以獨立 J-immediate 解碼核對 `0xbd7a`（rd=ra、target `0xf058`）、`0xf088`（rd=zero、target `0x9124`）及 `0xf098`（rd=ra、target `0x90b0`）。前一項真正在模型中執行；後兩項仍只驗證後停止。

實際語義 mutation 控制透過測試專用 `_mutant` 注入：把完整 a0 判零改為低 byte 判零、將 25 改成 24、改寫錯誤目的 register，以及將 fault 事件記錄移至權限檢查之後。各控制分別被完整狀態 oracle 或 fault events oracle 偵測，而非依靠 bytes gate；這些只是不正確語義的代表，不是全部可能 mutation。

## 正式 source 的範圍

以兩個 manifest 對照目前 `src/native/receive/record_helpers.c` 的檔案 hash、unit profile 與 flags，以 pinned spec、ELF reader、Clang/linker 和 stdint witness 編譯原始檔為 C11/C++17。從物件的真實 symbol 找到 `tsl9_record_actions_provider_f058` section，核對 R_RISCV_RVC_BRANCH relocation，將目標設為 `0xf08c`，在 `0xf058` 原位隔離連結（不 relax），兩語言的入口 section 均與 BIN 的兩 bytes 相同。這**只驗證入口 section**，不是 `0xf05a..0xf09c` 各後續 source sections 的原位比對，更不是整體 image 或 provider 實行的證明；標頭 witness 亦不保證完整工具鏈可信。

```text
python -B experiments/v4160-c35a-offline/test_writer_f058_projection.py
python -B -O experiments/v4160-c35a-offline/test_writer_f058_projection.py
```

沒有呼叫外部 provider、沒有真機或設備連線，亦不證明整體程式可達性、返回或整合行為。未修改 BIN 或既存 source；未提交。
