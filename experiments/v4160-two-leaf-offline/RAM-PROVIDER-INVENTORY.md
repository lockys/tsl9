# 三 leaf 離線 RAM provider inventory

這是對**診斷 ELF 的 metadata**作只讀盤點，不是裝置 RAM 擁有者、實際記憶體配置、ABI、可燒錄映像或正式整合的證明。兩個地址原本是 link 時傳入的數值假設。無 PT_LOAD 的置放圖尤其不能視為裝置記憶體映像。

## 重現

在 repository 根目錄、具有既有實驗依賴與 LLVM 工具的環境：

```text
python -B experiments/v4160-two-leaf-offline/ram_provider_inventory.py --test
python -B -O experiments/v4160-two-leaf-offline/ram_provider_inventory.py --test
python -B experiments/v4160-two-leaf-offline/ram_provider_inventory.py > inventory.json
python -B -O experiments/v4160-two-leaf-offline/ram_provider_inventory.py > inventory-opt.json
```

請將輸出導向專案外。腳本呼叫既有 `triple_full_graph_probe.experiment()`，觀察它首次成功產生的 candidate graph ELF 及其輸入 candidate aggregate ET_REL，在暫存目錄清理前直接讀取；不保存 ELF、不變更既有檔。完整 JSON 包含每個 allocated section 的 index、地址、大小、半開範圍、flags/type，以及所有 symbol 的 index、value、size、半開範圍和分類。ET_REL 的 section 地址不是實際放置地址；一般 section-backed symbol value 為 section offset，不用來命中絕對 target。但 ET_REL 的 `SHN_ABS` 仍是數值，若落入 target 會列出，不能因此視作已配置儲存空間。只搜尋 `.symtab`，沒有 debug 資訊或 linker 外未列出的 allocation。區間為 `[start,end)`；零長度 symbol 以數值點列出，但不佔用任何 byte。重疊與跨越 target 的完整範圍均會列出，不只匹配起始地址。32-bit 範圍檢查僅涵蓋 allocated sections 及有 start 的 symbols；ET_REL 一般 symbol 檢查 offset 加 size 不超出 section，undefined/special symbols 不驗數值範圍，未配置 section 本身也不做範圍檢查。這不是獨立 ELF 格式安全驗證器。

## 本次觀察

正常與 `-O` 的上述兩組命令均成功；完整 JSON 相等。首次 candidate 圖 ELF SHA-256 `82eaa91794c508ddbc49185adfe5e2bffd82c3e7ffd2d120a8af74dae5b63d24`，6364 個 allocated sections、13673 個 symbols。對 `[0x2000bee7,0x2000bee8)` 和 `[0x2000bef6,0x2000bef8)` 均無 allocated section 重疊；分別只找到零大小 `SHN_ABS` 數值 `tsl9_ab72_data=0x2000bee7` 和 `tsl9_b3da_data=0x2000bef6`。它們是 linker 數值 witness，**不是 section-backed 儲存空間**，也不能覆蓋或證明兩 byte 存在。

同次輸入 candidate aggregate ET_REL SHA-256 `3c21e725a14a543b1bb3cb72ee81621e1611a1223a38222dd18e59ca01a9cdae`，6325 個 allocated sections、19714 個 symbols；其 target 結果實際為空，包括沒有命中的 ABS 數值。未置放 section/offset 不當成目標絕對地址使用；空結果並非證明不存在 provider。這些結論只限捕獲的那一個 candidate 圖與 aggregate，不延伸至其他圖、未選 sections 或裝置。

成功執行時，程式對捕獲的 placed ELF 實際檢查兩指定名稱各恰有一個 symbol、值正確、大小為零且為 `SHN_ABS`；兩 target 無 allocated section 重疊，且命中 symbols 精確各為該 witness。否則非零退出。程式亦在記憶體中複製該真實 ELF 的解析結果，分別注入重複 symbol、錯值、非零大小、undefined、重疊 allocated section、額外 target symbol，要求各自因預期原因被拒絕；這些是**解析後 metadata 變異**，不是對 ELF 位元組或 parser 的 mutation 測試。

`--test` 的合成 controls 涵蓋零長度、邊界相接與跨範圍 section 重疊（經 inventory）、32-bit overflow（經 inventory）、越界 symbol 拒絕、ET_REL section offset 和 ABS 區分；32-bit 末位及負地址另以 helper 測試。一般及 `-O` 均執行三項測試與完整 graph、六項真實解析 metadata 變異，結果成功且兩份 JSON 相等。這些不是額外裝置證據。

## 輸入與工具限制

這次使用既有 `triple_full_graph_probe.py` 及其匯入的鏈、既有 stock aggregate、原始 BIN 的 pinned 讀取、既有 LLVM 編譯器/linker，以及 `src/native/tx_candidate/postpass/elf32.py`；graph 本身建立暫時物件並使用 BIN-derived defaults、數值 witness。不是 fresh stock build；既有 baseline、工具與依賴之來源和完整閉包未獨立證明，import 在部分 pin 檢查之前，parser 及本腳本亦非獨立信任根。graph 的兩個 profile 檢查和本盤點的首次 graph 捕獲是不同範圍；勿把 graph 檢查擴大成兩個 profile 的 RAM provider 證據。Python 3.11.15；未安裝新工具、未接設備、未提交，也未修改原 BIN、正式 source 或既有檔。
