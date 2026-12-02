# R28：獨立 consumer／runtime binder 驗證結果

[完整收據](receipts.json) 保存每次來源、編譯器、EXE、object／bundle hash與flags／命令；[最初 stub RED](stub-red.json) 是成功編譯後執行失敗的行為證據，C11／C++17各7組355 checks、56 failures。後續獨立fixture擴為9組，並加入完整runtime binder的選定路徑；沒有把編譯錯誤算作RED。

|獨立驗證|C11|C++17|
|---|---:|---:|
|[consumer fixture](test_independent_consumer.c)|9組1029 checks，0fail|9組1029 checks，0fail|
|[runtime binder fixture](binder-review/test_runtime_binder.c)|3組569 checks，0fail|3組569 checks，0fail|
|BT object bytes|4932|5180|
|五物件部分連結bytes|21260|22920|

每語言 host 合計12組1598 checks。Host只執行自行重建的C/C++與合成provider，原BIN未執行或emulate；無網路、硬體、BLE／CAN／Flash。

## Consumer 與 scalar／prefix

獨立consumer測試涵蓋完整events priority／raw32 remainder、未知task與duplicate task、slot1、consumer允許FFFE handle進ROM query、signed16 remaining／MTU低16 wrap、query精確等1與bit0的差別、配置前後與submit／free後的fresh reads、retry mod256，以及descriptor pointer無條件先store的順序。未知allocation result的四個pointer bytes先保留unknown masks，再停止於不能決定的分支；沒有copy／free後綴。

RP-free的consumer native source以[本地 verifier](verify_native.py) 獨立編譯。兩種語言皆3個C ABI exports（bt_init／bt_build／bt_events）、零named undefined、零writable allocated section、零relocation，ELF32 little-endian RISC-V ET_REL／entry0。

C object SHA：`f72e15a10cf6ce2775f84d613019209e44f74cf29777cf0ba1192c7fa6c7b7b0`。C++ object SHA：`2f93c8c11b4476570dda8f1cefabae0ac3c8b1872c6358e49dfc917e887d7cd6`。

新BT的read callback故意提供raw value／known；不會在尚未被本地分支消費時硬要求full-known。handle可以帶partial mask傳給明示ROM provider，由provider宣告條件下的scalar結果。測試確認沒有把handle補為全已知；如果缺provider則在實際ROM callsite停止。retry未知停止於892E分支，不是892A load。這兩項是fixture oracle的修正，並非為通過測試而改產品。

## 五模組實際 C chain 與 buffer lifetime

RTB source review確認：
- machine內持有logic_backend與transport_backend，DR／BT指向這些穩定member；DA／RP／BT共用core.context/read/write。
- RP的report_reply直接呼bt_build；傳入真實borrowed scratch pointer與length，沒有numeric native function pointer cast，也沒有第二份SRAM模型。
- 外部DA provider不會收到已被DR綁定的13160；reply經本地BT，不是外部opaque8CFA callback。
- HALT／TRANSFER由內層傳回，不嘗試fallback。RTB優先保存更深BT site/address/neededmask；跨RP／DR的partial prefix保持。
- RTB TRANSFER sticky會封住後續logic及transport activation；backend／machine／caller-owned buffers的stable、同步、非重入前置條件仍有效。

獨立binder fixture另外驗證DA13B5C先寫GP344，RP實際呼BT形成82-byte SRAM frame。builder query更新GP task byte後，ROM80使用fresh task99；這和consumer用saved task的行為刻意區分。run返回後把RP scratch內容／known masks改掉，已queued bytes不受影響，證明builder已同步消費borrowed bytes。接著只交付event1及一次event2，provider mock收到第一段20 bytes，cursor前進20；這是**合成provider記憶體copy**，不是radio或peer receipt證據。

深層builder write HALT保留header／partial payload／較早GP344，但不commit metadata；missing transport provider在8D32停止。consumer ROM76 partial-copy TRANSFER則保留配置pointer與首byte，沒有query／submit／free後綴，並使RTB整體sticky。fixture初次把mode0的report primitive數算成6，核對metadata／zero／copies的實際路徑後修正為7；產品未為此改動。

## 五物件 RV32 部分連結

[獨立五物件 verifier](binder-review/verify_native.py) 分別編譯DA、RP、DR、BT、RTB，再ld.lld -r。兩種語言各15個unmangled C ABI function exports、零named undefined／writable allocated、39個relocation均指向已定義symbol。

C bundle SHA：`fdd219e418ce92f267f7ac1efbc14bdd73eb220b5495a5bf2b7a9555ecc2871e`。C++ bundle SHA：`9a72269a89ffdbcf89ba0020d82fdf7c6520983d3868e05c6d13a28b08570dbd`。

獨立ELF parser也核對call relocation所在機器碼為AUIPC／JALR pair。DR實際呼da_init／da_run_pair／rp_init／rp_run_a0；RTB實際呼dr_init／bt_init／bt_build／dr_run_pair／bt_events；部分連結後rp_run_a0／bt_build／bt_events均是已定義target。這支持同一C call chain已落入bundle。

本選定scope沒有阻斷發現。ET_REL與-r保留relocations，provider function pointers也不會列為ELF undefined；這些結果仍未證明實體ROM／IRQ／startup／callback19A78 binding、完整地址placement、硬體或原OTA image接受條件。沒有可燒錄BIN或實體BLE成功的宣稱。
