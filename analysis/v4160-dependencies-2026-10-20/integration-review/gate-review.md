# Dependencies verifier：建置前獨立 gate 審閱

唯讀檢查 `verify-dependencies.py` 與 `main_native.c/.h`、`main-plan.json`，未執行 producer／目標／網路。**未見 blocking gate bug；這不是實際 artifact PASS。** 實際 ELF 審閱等待成功 receipt，另以本目錄最後的 README／review.json 為準。

- main 是已獨立解碼的 18B 原指令，offset4 C.JAL 使用 RVC_JUMP45，offset6 JAL 使用 JAL17。兩個真 callee 保留 UND；沒有對其填假實作。
- 新 providers 的白名單恰為 main 與八個真 callee。Plan 定義不得 ABS；module 檢查 actual section、value、FUNC type、size；merged／witness 用同一個 `check_providers` 確認 section-backed FUNC。Witness 額外核原位址。
- `COUNTERCASE-ABS-main.o` 直接修改保存 ELF 的 symbol shndx，再用同一 provider gate 檢查；不是 fake dict 反例。收到 artifact 後會獨立解析反例，確認實際差異及拒絕原因。
- 原八 RAM views 包含舊七個與唯一新增 C038，皆須指向既有 NOBITS carrier 同 section、NOTYPE／size0、正確 offset；不另配置 storage 或假設 runtime values。
- 舊新全部 file-backed section 的原始地址區間須不重疊；final witness 逐 section 比對原 BIN，且 allocated section 集合不得多出 stub／stack／隱藏 storage。
- 每個新 module 的 UND、relocation count／位置／type／原目標與 own-anchor 都核對；另從指令 bits 盤點所有 direct branch／jump，不只相信 plan 清單。
- Baseline receipt/source/tool/object hashes 保持守衛；C/C++ merged 與 witness 必須逐 byte 相同。
- Strict link 恰保留 ROM40000、8180、9250 三個未提供 code body 的入口，失敗且無 strict ELF；三個數字僅供 ADDRESS-WITNESS-ONLY。局部 UND 數量不是整機缺口總數。

需保留的語意界線：main 的 RET 只回 entry 時保存的 ra，ROM handoff／entry ra 未知；main 兩 callees、runtime ROM function pointers、既有動態 callback、initializer raw pointers、IRQ ABI、實體 memory／MMIO／stack、完整 firmware 與 OTA 均未因數值 witness 閉合。
