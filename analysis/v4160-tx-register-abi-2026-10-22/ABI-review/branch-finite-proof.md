# TX 比較分支的有限證明

執行 `python analysis/v4160-tx-register-abi-2026-10-22/ABI-review/branch-finite-proof.py`。此檢查固定 `selected-c.json` 的 SHA-256，重新解碼其中記錄的兩個四位元組標準 B 型指令，而非信任收據的 opcode 或 target 欄位：原始 `63618504` 為 `BLTU x10,x8,0x8b52`，候選 `637f8500` 為 `BGEU x10,x8,0x8b2e`，兩者 PC 均為 `0x8b10`。收據記錄的原始 payload/finish 邊界為 `0x8b52/0x8b14`，候選為 `0x8b14/0x8b2e`。這是對**固定收據**的重算；不是重新讀取韌體或 ELF，亦不證明收據來源與實際產物相符。

## 實際映像的獨立綁定檢查

另執行 `python scripts/verify-tx-branch-images.py --reference <原廠解碼映像> --candidate <新鮮建置的 C 映像>`，及 `python -m unittest discover -s tests -p test_tx_branch_images.py`。檢查完整讀取兩個 76,800-byte 映像並固定 SHA-256：原廠標示映像 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`、候選 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`；以基址 `0x8000` 擷取 `0x8b10` 的實際 bytes，核對上列 bytes、兩個來源暫存器、opcode、條件及符號擴展後的目標。測試兩側各自的 rs1、rs2、opcode、條件、位移變異，亦測試映像其他位置變更會遭雜湊拒絕。

本機已對 `analysis/fresh-candidate-isolated-verification.md` 所述隔離建置的 C 映像執行並通過。建置新鮮度依賴該建置過程與記錄，這個檢查本身不能證明新鮮度；固定雜湊亦不是原廠簽章認證。此檢查讀取整個參考映像，包含其他比較排除的區域，但不報告或比較那些區域內容。原有限證明仍獨立執行；映像與收據的關聯限於固定的指令 bytes 和下述假設，沒有由此證明區塊語意或其邊界。

## 證明及前提

假設兩個分支讀取相同的 32-bit x10、x8 值，指令按標準 RV32I 無號比較執行，且上述記錄邊界分別是對應的邏輯 payload 和 finish。以兩個輸入的同長二進位前綴的關係 `<,=,>` 為狀態，初始為 `=`。每加入一對 bit：若前綴不相等，原有最高不同位保持決定順序；若相等，新 bit 決定順序。腳本檢查三狀態乘四 bit 配對的全部 12 個轉移。對 32 次展開作歸納，最終狀態完整表示所有 2^64 個輸入配對的無號大小關係。三個狀態中 `<` 恰為 `>=` 的補集。因此原 BLTU taken 和候選 BGEU not-taken 均選 payload，原 not-taken 和候選 taken 均選 finish。這是有限狀態歸納與標準指令規格的數學推論，不是逐一執行 2^64 個輸入，也不是獨立 RISC-V 引擎。

腳本對實際記錄的指令位元組翻轉條件、來源暫存器及各自位移，確認四個變異均被固定解碼契約拒絕；另檢查相等值可反駁以嚴格大於替代 BGEU，以及 `0x80000000` 與 0 可反駁以有號比較替代無號比較。這些控制不是對所有錯誤實作的完整測試。

此結論只覆蓋單次分支的邏輯邊選擇；不證明到達分支時暫存器相等、區塊內容等價、整個迴圈、時間/PC 可觀察性、硬體或完整 ABI。沒有執行或模擬 RISC-V，也沒有聲稱 MUL 或其他差異已被此項證明涵蓋。
