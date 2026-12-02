# V4.1.60 callback GP C probe — 未完成，fail closed

本目錄只完成初步離線證據，**不能視為原址編譯等價證明**。`leaves.c` 有四個獨立函式，以 C11 和 C++17 真實編譯 unsigned volatile byte；沒有 inline asm。probe 核對完整 BIN 長度及 SHA-256、四個原址 bytes、各一個 caller 的 JAL opcode、rd 與目標以及 startup bytes。原 BIN 基址為 `0x8000`，SHA-256 為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。四個預定 witness 分別為 gp (`0x20004000`) 加 364、196、278、279；目前尚未連結這些位址。

**缺項**：尚未實作 linker 腳本與輸出 ELF、symbol/section bounds、HI20/LO12/RELAX identity、linked exact bytes；missing/wrong witness、wrong gp、no-relax、PIC、signed lb 與同步平移矩陣也未實作。`leaves.c` 的完整 SHA-256 已 pin；C 與 C++ 使用同一份讀取並核驗的暫存快照。編譯成功不能取代這些檢查；程式因此固定失敗且不發布輸出，不產生 expected approval。輸出路徑須在本目錄下且不存在；編譯在自動清理的暫存目錄內進行。

重播：使用 Python 執行本目錄 `test_probe.py`，再使用 Python `-O` 執行同一測試。測試依賴原 BIN 和預設 Android NDK LLVM 27.1.12297006。`probe.py` 支援 `--out` 與 `--ndk-bin`。沒有執行韌體、模擬器或硬體，也未整合任何舊實驗。
