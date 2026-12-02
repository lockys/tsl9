# 0x18ca4：單一暫存器 barrier 的隔離候選

在暫存目錄，從既有 `experiments/tsl9-peripheral-write/src/peripheral_write.v2.c` 生成一個僅刪除 metadata 區段 `a4 &= 15u;` 後 `LIVE()` 的候選；原檔、正式 source 和 BIN 均未修改。程式核驗既有 spec 的來源與工具 pin，依原 RV32 C11/C++17 `-Oz` profile 分別新編基準和候選，使用原 component linker script 在原位連結。

目前測試兩種語言皆觀察到：連結後 212 bytes 等於固定 SHA-256 的原 BIN；同名暫存來源分別生成的基準與候選，整個 ET_REL 及 component ELF bytes 均相等，且基準和候選各自通過既有 `elf_contract(..., whole=True)`，包含固定 metadata、原指令解碼、重定位及完整 ELF 雜湊。另將 mask 15 改成 7，兩種語言的連結 bytes 均不同，且 native 與 linked ELF contract 在不啟用完整 ELF 雜湊時，分別因非控制指令操作數、連結後指令欄位檢查拒絕此 mutant；測試亦確認具體拒絕原因。編譯產物只在自動清理的系統暫存目錄中產生，不執行目標指令。

真實生成的 LLVM IR 顯示，兩種語言下 `asm sideeffect` 總數從 79 減為 78；在 metadata 區段，指定 mask 行與後續第一個 byte store 行之間，基準有一個此類呼叫，候選沒有；這是文字順序檢查，並未追蹤 SSA 資料流或驗證基本區塊。七個區段的 volatile load/store 數量相同（合計 22／8）。測試核對的是這些位置與數量，而非完整 IR 語意等價；SSA 和後續 operands 亦會因刪除 barrier 而改變。

**正式合約的具體阻礙**：基準 source contract 及 C/C++ IR contract 在啟用完整雜湊時通過；候選即使關閉完整雜湊，也因 `Complete ordered C scalar/volatile operations` 被既有 source 子合約拒絕，兩種語言的候選 IR 則因 `Complete selected C scalar SSA/volatile order` 被既有 IR 子合約拒絕。這兩項是原始逐行文字／SSA 身分檢查：拒絕不等於證明被選運算的語意不同。這些是直接對暫存候選呼叫子合約的結果，不是假稱完整 `evaluate` 對候選執行；未修改既有合約或其 pins。

這是**特定編譯設定下的機碼比較**，不是一般 C 語意等價：`LIVE()` 含有 volatile inline assembly、暫存器運算元及 memory clobber，移除它會改變編譯器可觀察到的邊界。雖通過既有 ELF 子合約，但並未通過包含原始 source、IR、依賴紀錄與負向測試的完整固定 verifier，也未證完整 IR 語意、所有編譯依賴、整體 dispatch 連結、ABI、不同編譯器或實機；尚未整合或增加原圖覆蓋率。測試前後核驗既有輸入 pin，但不代表完整供應鏈或測試期間無瞬時變動。

```text
python -B experiments/v4160-writer-barrier-next/test_barrier.py
python -B -O experiments/v4160-writer-barrier-next/test_barrier.py
```
