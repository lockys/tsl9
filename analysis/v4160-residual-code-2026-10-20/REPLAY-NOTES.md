# Offline replay

從D的`experiments/tsl9-v4160-startup`執行：

```powershell
python -X utf8 -B verify-table-extension.py --spec evidence/residual-code-integration.json
```

W另外明示`--firmware exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`；D用既有預設firmware-downloads。來源SHA256必須為`0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。不給spec仍是舊table-cases，不能當最新結果。

新receipt來自本機C11／C++17編譯、partial link與原地址byte核對，strict final link保持拒絕63個未提供符號。ADDRESS-WITNESS-ONLY.elf不供應missing providers，不是可執行／可燒錄韌體。

Producer／獨立review保留原W絕對路徑、sealed inputs與actual artifacts。D的analysis是歷史證據複本，沒有把原W receipt改寫成D執行；原W缺失時不能聲稱原review可獨立重播。目的地fresh ROOT receipt與destination-verification.json另證當前D來源及產物。

Generic verifiers、舊source／spec／seal保留，不使用stub、ABS假provider或未知padding。全部重播僅host靜態解析與編譯，不執行或模擬target，不操作BLE／CAN／Flash或網路。
