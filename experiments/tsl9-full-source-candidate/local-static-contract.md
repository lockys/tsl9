# 本機候選輸入靜態契約

從專案根目錄執行 `python -B scripts/check-local-candidate-contract.py`，不需要歷史 receipt、LLVM、網路或硬體。它檢查目前 source-build manifest 的固定雜湊、173 個 C/C++ 來源清單與雜湊、ELF parser 固定雜湊，以及候選 opaque payload 的固定檔案雜湊、兩段位址、長度及內部雜湊。成功輸出包含實際雜湊及清楚的非驗證旗標；輸入缺失或不符回傳非零。這是目前本機輸入的靜態契約，不是歷史重播。

用 `python -B tests/test_local_candidate_contract.py` 在暫存副本執行正測試與來源、manifest、payload 損壞（包含重算內部雜湊）的負測試，不更改工作樹。

範圍有限：本檢查沒有編譯、連結、執行候選、比對產出映像，也不涵蓋所有 `.inc`、建置工具或建置腳本。固定雜湊僅證明與本地指定輸入一致，不能單獨證明來源正確、韌體語意或原硬體相容。opaque payload 仍含原始內容；ROM／ABI、RAM、IRQ、OTA 和實機啟動仍未驗證。不得據此燒錄或宣稱 firmware-ready。
