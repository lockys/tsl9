# R71：AEEC callback獨立契約

已准入capture的 **AEEC..AF18＝44B／14指令** 經獨立instruction-field／immediate解碼後相符，CFG為14nodes／16edges、3個local conditional與1個RET（AF16），全部指令可達，無外部控制轉移。raw slice SHA為 `d1f2d0de4dd272831b4492ac0d73127bc4733992f43532c7e711179510e9fe16`。

本包只驗證capture內的bytes與保留AF18來源／metadata；**沒有重新讀原BIN或canonical，也沒有fresh-r2或target執行**。父capture的原始比對資訊與本worker獨立field解碼分別保留於[機器證據](static-evidence.json)。

## 已確認行為

- AEEC以 `a1 & 1` 決定路徑，incoming a0會先被改成0。
- **bit0未設**：回傳0且完全不讀寫memory，即使a1高位非0；a2／a3／a4保持entry值。
- **bit0設定**：依序LBU GP+193、+194、+195。每個unsigned byte只有原值0..2才加一並SB回原址；值3..255不寫回，並非把所有值clamp成3。
- 三輪完成後，AF12回傳完整32-bit `a1 XOR 1`；a1本身不改。GP+192與+196都不被callback存取。

例如a1=00010000走even路徑回0；a1=00010001走odd路徑回00010000；FFFFFFFF回FFFFFFFE。這些是未執行的未來反例條件，不是實機或host-model測試結果。

odd路徑正常exit的a2=2，a3與a5均為GP+195（RV32 wrapping），a4為最後一個unsigned byte，僅在原值<=2時已加一。callback不碰stack、ra、gp、s／t registers或a6／a7。完整暫存器契約與PC見[contract](contract.json)。

## 既有AF18只證明地址供應

AF18的AF44／AF48 HI／own-LO將AEEC地址放入a0，交給AF4C的opaque ROM40080呼叫；這不證明ROM真的registration／invocation，也不能宣稱ABI已知。

其較早ROM40048邊界的explicit raw operands為a0=GP+192、a1=0、a2=4；本包不推定標準memset或單位。該呼叫返回後，AF34以SB把GP+193設3，AF3C以SH771（0303）把GP+194與195設3。其他writer未知，所以不能只因這個初始化就替callback指定功能名稱。

AF4E將ROM40080回傳a0的low8存入GP+192，**沒有重新讀回／截窄a0**；之後AF64尾跳fresh ROM4022C，顯式a1=1、a2=1600，a0仍是同一個full32值。這與AEEC的full32 return是兩個各自必須保留的邊界，不能因SB而把callback回傳改成uint8。所有後續敘述都受原碼依賴的s0／s1 saved-register約定限制，resident ROM行為未證。

## 後續C11／C++17驗證

此本體沒有call、AUIPC、ROM load或stack存取；**需要的external symbols與external relocations均為0**。GP是runtime狀態義務，不會因0 UND就變成已證的有效provider。未來原生body應保留44B、14指令、local labels與byte access順序，採RV32 naked basic-asm及穩定C linkage；本輪未編譯物件，不能把預期0 UND／reloc當成已產物驗證。

contract提供具體反例：even非零mask、odd高16／bit31、byte128／255、GP192／196 sentinels及full32 AF18尾參數。不得使用bool／uint8／uint16回傳介面、signed byte判斷、word-wide snapshot、額外invalid-handle guard或統一成功結果。[seal checker](seal.py)只用synthetic code-field mutations驗證這些靜態規格能拒絕錯指令，**不執行callback邏輯**。

baseline為R70實際397files／264inputs，memory layer181UND；manifest `864356429d31b89bbf02f28da136a619852cee7af98096c8fcebd279130ad1ca`，verification `69a4bb6b9f441adee7cfe809fbbd400f0402f2935990635539c6b9b55ade6d9e`。沒有產品、父stage、舊seal或helper寫入，沒有compile、target execution／emulation、網路或硬體。來源與本包六檔hash見[final-audit](final-audit.json)。功能名稱、實體時間、callback實際送達、BLE／OTA及硬體相容仍未知。
