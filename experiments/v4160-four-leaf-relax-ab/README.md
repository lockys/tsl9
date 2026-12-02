# 四 leaf linker relaxation A/B（離線、不可刷寫）

從 repo 根目錄：

```sh
python -B experiments/v4160-four-leaf-relax-ab/probe.py --linker 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/ld.lld.exe' > experiments/v4160-four-leaf-relax-ab/result.json
```

先原樣執行 `v4160-four-leaf-pic-link/probe.py`，其固定的 C/C++ alias aggregate、unplaced objects、mapping、reference、audit、no-relax linked digest、四 leaf、六個 JAL 目標及負例仍全部必須通過。然後以相同 aggregate、mapping、11 witness、`--no-undefined` 和 `__global_pointer$=0x20004000`，分別使用 `--no-relax` 與 `--relax --relax-gp` 真實連結。兩邊 strict 均僅提供 gp，必須精確缺少原有 11 個符號。輸出無 PT_LOAD。

按 input section 對應的 `.output_N` 比較所有 nonempty allocated sections 以及名稱以 `.output_` 開頭的空 allocated sections 的 name、VMA、size 與完整 bytes（不比較其他空或非 allocated sections）；`changed_sections` 列出差異欄位、兩側位置、長度、hash 和完整 hex（也包括新增/缺失）。digest 是按 mapping 順序串接各 output section bytes 的 SHA-256，不是整個 ELF hash。任何 A/B 差異令 `passed` 為 false，保留差異供檢查；link failure 也不報 pass。原 probe 的四 leaf 和六 call sites 檢查由 no-relax A/B 輸出與原 pinned digest/placement 及 A/B 完整 byte 等價共同承接。

`input_relax_align` 列出 aggregate 所有類型 51 / 43 的輸入 RELA，含 relocation section 名稱與 section index、owner 名稱與 section index、該 relocation section 內從零開始的 index、offset、symbol index/name、addend；要求輸入為 ET_REL、每個 relocation section 的 `sh_info` 為有效非零 owner index，且每個 offset 小於 owner size。空陣列表示沒有。合成資料精確測試非零 43/51 結果及過濾其他 type，並測試非法 owner、兩種 type 的越界 offset 和非 ET_REL 拒絕。比對器負例在記憶體快照精確更改一個非 leaf byte、VMA、size（及相應資料長度），逐一檢查僅預期 section/欄位被拒絕，不修改原始 ELF。

本機記錄的 C、C++ 各 6266 sections / 73672 bytes 均相同，digest 均為 `ef9d3be753f02d5802a2c2feda99aa94b9b3c3acc2b55d32f8f480719d658a54`；兩個 aggregate 的 RELAX(51)/ALIGN(43) inventory 均為空。A/B 四個 linked ELF 的 `__global_pointer$` 均由 symbol table 驗證為已定義且值為 `0x20004000`；受控缺失、未定義與錯值 mutation 測試檢查器。若 linker 不產生此 symbol，結果會記為 missing 而非聲稱已驗證；錯值則失敗。空 inventory 並未證明 aggregate 中 gp relocation 實際發生 relaxation，這裡只比較固定資料。這只是固定輸入與 LLD 18.0.2 下的觀察，不證明其他工具鏈或輸入相同，也不涉及 gp leaf 合併。信任既有 aggregate 建置紀錄、外部 ELF parser、audit、Python 和 linker 工具及其輸出，並非獨立驗證這些依賴；witness 僅為診斷假設；不構成完整韌體。未執行固件、模擬器或硬體。
