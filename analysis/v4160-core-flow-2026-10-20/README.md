# ID2966 core flow／初始化第一層原生整合

本輪補入8180持續loop、9250呼叫鏈、17BF6尾跳caller及全部16個第一層callee，共19個本地本體／2788B。以原指令的C11／C++17＋RV32 assembly表示接入既有main／IRQ／clock／reset；沒有以dummy或ABS數字供應未知程式。

最新來源與重做入口為`../../experiments/tsl9-v4160-startup/verify-extension.py`，預設pinned spec為`evidence/core-flow-integration.json`。範圍與所有限制見該目錄`CORE-FLOW.md`。原BIN固定SHA256為`0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。

- `core-flow/`保留194B／3sections／27reloc的CFG、per-site ROM來源、兩個材化code-entry角色、standalone audit與三項反例。
- `initialization-review/`保留全部16本地CFG、2594B／845instructions／187reloc、GP／MMIO／PCREL／ROM保守來源切片，以及其原生source、plan、audit與三項反例。只追這一層，沒有把後續callee語意當已知。
- `integration-review/`為另一位未產生這些模組的reviewer對實際ELF／原bits進行的獨立核對；不能只看producer的passed欄位判斷原機相容。
- `destination-verification.json`在交付後記錄指定專案fresh build、讀回雜湊及與已獨立審閱產物的SHA比較；只有存在且passed才表示該移交驗證完成。

工作區整合已通過4494B code＋456B RO＝4950B原bytes、45allocations、437semantic relocs及35160B單一NOBITS carrier，24個RAM views無新storage／假值。原223筆引用用multiset核保留；C/C++整合物件及數值witness相同。實際ABS-provider反例遭同gate拒絕。

嚴格link仍因79 UND拒絕且無strict ELF：68直接code targets、2材化code-entry addresses、8 opaque Flash addresses及1 resident ROM入口。全部79數值地址彼此不同；另有48處已捕獲間接callsite仍未解target／ABI。這些都只是本scope前緣，不代表完整韌體的總缺口。沒有最終BIN、未執行／模擬RV32或操作硬體／網路。

精確硬體、BOOT／ROM、memory／stack、IRQ及原BLE OTA相容性保持unknown，舊V4.1.00／R81的272B缺口與原程式也保持。原goal仍未完成，不把靜態byte相同升格為可開機或可刷寫。
