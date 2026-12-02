# ID2966 direct-followup evidence

本輪將49個實際直接UND入口、四個必要followup、1564E的253項有限分派及四個有限literal讀取域整合為C11／C++17可編譯來源。新增7212B code、1068B RO；沿用AD48舊112B與26RELA。來源只有ID2966 V4.1.60，未填holes、未借其他版本、未執行目標或硬體操作。

`triage/`保留原49入口的CFG／共享關係；`materialized-review/`保留93個HI/LOW references、mixed用途與有限表／literal證據；`native/`保留四份來源／plan／CFG、actual ELF及每語言27個反例；`integration-review/`獨立核對整合與舊成果保留。Producer scopes已封存，獨立review以最終review.json與final-audit.json為準。

目前ROOT receipt：`experiments/tsl9-v4160-startup/build/table-extension-fbd62902b4e24698974e11070d800cfb/verification.json`（相對workspace），SHA256 `6dbec284574b0cc03d3ec089e9220c4f5b96a5ce49e385f1a2cc2674594e3f25`。整合49562B code、2688B RO、453allocations、5765RELA、528relative expressions、434module providers、兩個existing-code views。Strict仍拒絕145UND；尚無可燒錄BIN。

詳細結果與限制見實驗`DIRECT-FOLLOWUP.md`；重播與證據搬移限制見[REPLAY-NOTES.md](REPLAY-NOTES.md)，下一步見[NEXT-WORK.md](NEXT-WORK.md)。目的地交付另做fresh編譯，不能以W編譯代替D驗證。
