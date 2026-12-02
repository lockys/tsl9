# Offline replay

從D的`experiments/tsl9-v4160-startup`執行：

```powershell
python -X utf8 -B verify-table-extension.py --spec evidence/callback-bodies-integration.json
```

W另須明示`--firmware exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`；D使用既有firmware-downloads預設。來源SHA256只能是`0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。不給spec仍屬舊table-cases，不是本輪。

每次以本機LLVM重新編譯C11／C++17、partial link並產新receipt；strict final link預期拒絕61個未提供符號。ADDRESS-WITNESS-ONLY.elf只核原數字／bytes，不可當missing provider或可執行韌體。

Producer／review保存原W絕對路徑、source／tool hashes、sealed inputs與actual artifacts。D的analysis複本是歷史證據，不把原W receipt改寫成D執行；原W缺失時，不能宣稱歷史review可獨立重播。D fresh ROOT receipt與destination-verification.json另證目的地當前來源及產物。

舊review的ROOT README需使用當時preimage；本輪交付以backup保留被更新的README，不能把最新README當舊文件。舊generic／spec／source／seal不改；無target execution／emulation、BLE／CAN／Flash或網路操作。
