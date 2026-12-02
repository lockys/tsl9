# Offline replay and evidence locations

W為原取證workspace。ROOT整合入口必須明示`--spec evidence/direct-followup-integration.json`；不給spec仍重播舊table-cases。W的firmware在`exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，須明示`--firmware`；D使用既有firmware-downloads預設。只有SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`可作本輪來源。

在D的`experiments/tsl9-v4160-startup`執行：

```powershell
python -X utf8 -B verify-table-extension.py --spec evidence/direct-followup-integration.json
```

它以本機LLVM重新編譯C11／C++17並產生新的build receipt；僅partial link及原地址numeric witness，嚴格最終連結預期拒絕未提供依賴。不能將ADDRESS-WITNESS-ONLY.elf轉稱完整韌體。

`native/`與獨立review內記錄的是原W producer及actual ELF／負例絕對路徑。D複本是證據封存，不把歷史receipt改寫為D執行。獨立checker可指定原existing workspace；若原W及其sealed inputs不存在，不宣稱歷史review可獨立重播。D的fresh ROOT receipt與`destination-verification.json`另證目前D來源與編譯產物。

本輪generic verifiers保持原hash；未以修改checker消除missing providers、模糊NOTYPE身份或增加假storage。所有replay仍限定本機靜態解析與編譯，不執行／模擬目標、不使用BLE／CAN、不刷寫。
