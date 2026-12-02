# ID2966 materialized-address／callback／bounded-RO整合

本輪增加七個本地程式body共1812B，以及1AB34的3B minimum-enclosing local-read view；所有byte來自固定原ID2966，沒有跨版本補值、假callee或替未知ROM猜descriptor長度。

來源與重做入口：`../../experiments/tsl9-v4160-startup/verify-extension.py --spec evidence/materialized-integration.json`；完整範圍、原位址及限制見同目錄`MATERIALIZED.md`。原BIN SHA256固定為`0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。

- `callbacks/`保留1812B／7 captures／117relocs的原bits CFG、source／plan／audit、五個原opaque NOTYPE0 views及七個captured FUNC、caller來源和三個負例；不假定原C ABI。
- `address-review/`保留8個opaque caller及相鄰AUIPC候選掃描、1AB34 guard／local read證據、三byte原生carrier與其typed-symbol audit。19DEC／19DFC無provider，13／16參數沒有當成ROM extent證明。
- `integration-review/`為另一位未產生本輪元件的reviewer對真ELF、原bits與來源界限的獨立核對。
- `destination-verification.json`在交付後記錄指定專案fresh build、實際物件與數值witness的SHA對照、檔案讀回及舊檔保留；只在它存在且passed時表示該交付驗證完成。

工作區整合已通過6306B code＋459B RO＝6765B、52個file-backed加1個NOBITS共53allocations、554semantic relocs，26個同carrier RAM address views。舊437筆引用multiset與所有既有storage／exported providers保持；C11／C++17物件與數值witness相同。

嚴格link仍恰因84 UND拒絕且無strict ELF：78direct-code、5opaque materialized及1resident ROM入口，數值位址彼此不同；已captured code還有79處間接callsite。所有scope只是靜態取證，不證明完整原source、原object extent／型別、ROM ABI、實體或OTA相容，沒有最終可刷寫BIN。

舊V4.1.00／R81的272B缺口與程式保持；本輪只延伸固定ID2966候選。原goal仍active／未證明完成。全程offline、未執行或模擬目標、未操作硬體或額外API。
