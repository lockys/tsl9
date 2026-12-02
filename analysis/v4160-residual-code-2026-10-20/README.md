# ID2966 residual-code evidence

本輪只補目前captured code兩個非ROM直接入口9AE4／F666，共24B／8條指令／兩個真FUNC12。沒有新call、tail、未知indirect、data、finite dispatch或RAM；F666只使用既有真RAM carrier＋7F99的own-HI／LOW_S引用。

`triage/`封存actual incoming、raw／r2 CFG及old545 overlap檢查；`native/`封存C11／C++17、plan／CFG、actual objects及每語言8個反例；`integration-review/`獨立檢查來源、負例、舊全部storage／symbols／semantic RELA及current控制／有限域保留。Producer scopes已停止寫入；最終review／seal與目的地fresh receipt各自對照。

ROOT receipt（相對workspace）：`experiments/tsl9-v4160-startup/build/table-extension-fbae5cf1888447b5b1efbf9f1554c67c/verification.json`，SHA256 `683de1114eed1142b700e74e5b261035e020088f9bf0a2225dd0409eed52e7ee`。整合52898B code、3008B RO、547allocations、6258RELA；strict仍拒絕63UND＝ROM1 direct＋62materialized-only。不能將直接引用進展稱為全部runtime或必要功能完成。

詳細證據與限制見實驗`RESIDUAL-CODE.md`，重播見[REPLAY-NOTES.md](REPLAY-NOTES.md)，後續缺口見[NEXT-WORK.md](NEXT-WORK.md)。沒有可燒錄BIN。
