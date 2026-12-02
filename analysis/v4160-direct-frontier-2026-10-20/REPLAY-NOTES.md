# Offline replay

W為原取證workspace；本輪ROOT入口須明示`--spec evidence/direct-frontier-integration.json`。W另外明示`--firmware exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`；D使用既有firmware-downloads預設路徑。來源SHA256必為`0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，不能換其他同版標籤的BIN。

在D的`experiments/tsl9-v4160-startup`：

```powershell
python -X utf8 -B verify-table-extension.py --spec evidence/direct-frontier-integration.json
```

這會在唯一新build目錄重新編譯C11／C++17並產生receipt。只進行本機靜態解析、編譯與partial link；strict final link預期拒絕未提供依賴。ADDRESS-WITNESS-ONLY.elf只作原數字／bytes核對，不是候選韌體。

Producer與獨立review保存原W絕對路徑、source／工具hash、actual ELF與反例。D的analysis複本是歷史封存，不把原receipt改寫為D執行。原W與sealed inputs不存在時，不能宣稱歷史review可獨立重播。D fresh ROOT receipt與destination-verification.json另證目的地當前來源及產物。

Generic verifiers與舊spec保留原hash／入口，不以修改checker補齊missing providers、資料extent或ABI。無target execution／emulation、網路、BLE／CAN／Flash行為。
