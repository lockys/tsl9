# R82：APK／更新器內容查核，尚無可燒錄 BIN

本輪將原先只讀 metadata 的載體查核推進到實際 body；沒有找到可補齊同一 Runtime 缺口或 resident ROM 的來源。C/C++ 核心維持已交付 R81，沒有為了連結成功而新增假 provider、補零或縮小原始讀域。目標仍是原硬體相容、可由原藍牙 OTA 寫入的 BIN，目前未達成。

## 實際新增證據

- APK：完整讀取1805個 ZIP members、132385964 decoded bytes，核對全部 CRC／SHA；解析76個 wxapkg views 與1個 gzip member，合計1882個 body nodes。1157個 canonical hex/base64 候選解出946566 bytes；總 decoded budget 使用135091976 bytes，未超256MiB／深度3／10000 members上限，沒有跳過或超預算項目。完整 reference 或具辨識度64B窗口命中均0。
- wxapkg：14B header＋2697B index＋943573B body；76個view長度總和1664795B，33組重疊，union恰覆蓋整個body。這些view共享同一原始來源，不能視為多份獨立韌體。Parent另用不同的struct區間parser得到相同結果。
- gzip：`okhttp3/internal/publicsuffix/publicsuffixes.gz` 的34000B資料解出94651B，CRC／ISIZE、尾端與SHA均通過；parent也用受限zlib解碼交叉核對。這不是新取得的硬體韌體來源。
- 更新器：完整360448B i386 PE32，3個raw sections、3個resource leaves、overlay0。224組明示完整／頭尾／具辨識度窗口及hex/base64／條件固定XOR表示均0命中。原生pointer operands與E8目標支持XMLHTTP／GetFirmware的文字下載路徑；未發出任何請求。檔名v3.0與fixed VERSION 1.7.0.0不同，兩者都不能當作Runtime版本或硬體身分。

四份原始payload／transport來自同一份已保留API取得流程，不是四個獨立韌體來源。uniform tail64只有一種byte；其padding命中只作位置計數，沒有用它認定同版。查不到指定表示法的指紋，不能證明自訂壓縮／加密／編碼或尚未語意解讀的DEX／native／VB6內容中全局不存在韌體。

## 對 C/C++ BIN 目標的影響

目前產品仍是480檔／292 inputs的R81；本輪未改來源或重跑已成功的compiler producer。Parent直接解析指定目錄兩語memory ELF：同一SHA、RISC-V ET_REL、0 program headers、668個非空allocated sections且VMA全0；它們不是final executable／flash image。原strict logs均實際exit1，保留兩個未解決符號：

```
__tsl9_opaque_address_19d10
__tsl9_rom_entry
```

`0x19D10`的完整raw-U8讀域仍缺272B，帶前提的row0..5推論不能代替ROM／alias ownership契約。原reset JAL x0→0x40000只證numeric目的位址；未提供resident ROM code／版本／ABI。SP=0x20010000亦只有zero-size ABS address expectation，未配置或證明實體stack。

原目標逐項證據與缺少條件見[completion-ledger.md](completion-ledger.md)。尚需可連到本顆硬體的MCU／PCB／晶振與installed BOOT／Runtime資訊、同版resident ROM／RAM0/4/8建立者及缺失內容或嚴格值域證明，之後才能處理final VMA/LMA、IRQ／clock與實際OTA／重新啟動驗收。原始來源V4.1.00與使用者截圖V4.1.60不同。先前R69硬體問題仍待回覆，沒有把等待當成實體證據。

## 證據及重算

- [APK完整查核](independent-apk-content/README.md)、其`final-audit.json`與body／container／encoded／match ledgers。
- [更新器完整查核](independent-updater-content/README.md)、其`final-audit.json`與`evidence.json`；VERSION文字leaf的非標準長度限制另列於該報告。
- [當前產品直接證據](current-product-evidence.json)與[audit-current.py](audit-current.py)：只讀manifest、實際ELF與原strict logs；`integrity_passed`不是可燒錄判定。
- [Parent容器交叉核對](parent-container-checks.json)、[REA實際連線狀態](rea-session-observation.json)及[SCOPE](SCOPE.md)。REA server為6.4.0、skill37，連線可呼叫session；本輪沒有啟動native analysis或修設定，alignment仍unknown。

在本目錄以本機Python執行`audit-current.py`可重算當前產品。從指定目錄的APK checker複本執行時，使用`--workspace C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea`明確指向已存在原始載體；完整唯讀指令見各子報告。更新器`verify`核封存／來源hash，`replay --workspace <原workspace>`重算PE／224patterns並比較既有evidence，不覆寫封存。未複製原APK或韌體payload至本分析包。

全程離線；無API／識別資料外傳、目標執行／模擬、BLE/CAN/UART/SPI/Flash或硬體操作。沒有新增可燒錄BIN，也不宣稱完整恢復原作者原始碼。
