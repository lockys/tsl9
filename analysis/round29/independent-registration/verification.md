# R29：獨立參數回呼與typed role驗證

[完整收據](receipts.json)包含精確來源、compiler/linker、EXE、object／bundle SHA與flags／命令。[compiled stub RED](stub-red.json)由C11／C++17各5組74 checks、68 failures構成；成功編譯並執行失敗，並非編譯錯誤。8778獨立fixture自RED到GREEN沒有更改oracle。BR獨立fixture於實作完成後直接驗證，沒有宣稱自有BR RED。

|獨立驗證|C11|C++17|
|---|---:|---:|
|[8778參數fixture](test_parameters.c)|5組259 checks，0fail|5組259 checks，0fail|
|[typed role fixture](typed-review/test_typed_role.c)|4組118 checks，0fail|4組118 checks，0fail|
|BL RV32 object bytes|4268|4560|
|七物件部分連結bytes|27236|29460|

每語言合計9組377 host checks；只執行自行重建C/C++與合成RAM/provider。原BIN未執行或emulate，無網路、BLE、CAN、Flash或硬體操作。

## 8778 source與獨立測試

[靜態證據](evidence.json)的7個完整函數共521條，完整核對8778、87C4、8A3C、8E82、85C0、9058、13C22；[契約](contract.json)保留三次87C4 task註冊及兩組callback carriers的原碼operands。註冊／初始化部分仍是靜態證據，沒有把8E82片段稱作完整startup。

獨立fixture覆蓋全部13個接受interval、低16bit aliases、越界interval、raw32 handle／latency／timeout、duplicate與FFFE handle、slot1 fresh task、unknown handle比較與provider HALT／TRANSFER／sticky。參數流程不改動caller-owned U8 advertise／U16 MTU值或其masks。調用ROM88時只傳明確task／event4／delay4800；沒有將delay參數命名成已證實的實機時間。

[獨立BL native verifier](verify_native.py)編譯結果均為ELF32 little-endian RISC-V ET_REL／entry0，5個unmangled C ABI exports、零named undefined／writable allocated／relocation。
C object SHA：`0c675099919e24b1e7294cf05c1cb652878e6263b7d9e89e3f34329f711ede7a`；
C++ object SHA：`079768a30550e6204d611ee35ed0bc467923648ac741c3071db525bfc0fcdf54`。

## Typed descriptor的實際C路徑與壽命

BR source review與fixture確認：ROM420先由BR攔截；role_start拿到的request arg2.value／known皆為0，原19A78僅在binding.original_table_va作identity。generic transport不會收到420，即使role_start缺少、HALT或TRANSFER也沒有fallback。

provider取得真正C函式指標的const callbacks與穩定context descriptor。state_changed／parameters_changed非NULL、reserved中欄為NULL；context指向caller-owned BR machine。fixture在role_start返回後保留**持久binding**，再實際呼叫兩個typed callback，驗證它們進br_state／br_parameters與相同read/write context。沒有保留temporary request或借用值buffer。

typed state連線測試用真實borrowed message及U16／U8 provider pointers；ROM80後改task／handle，ROM216觀察fresh值，再改另一handle，由後續fresh容量檢查得到advertise0。state store的partial HALT保留先前byte，不執行post／MTU後綴。typed parameter TRANSFER使整個BR sticky，後續runtime及lifecycle入口不再產生provider effects；診斷保留深層87BC／88。

這是**portable context-aware callback contract**。它有額外context參數、bt_source與analysis scalar metadata，並非原resident-ROM無context callback prototype。binding本身與原19A78表的layout／語意也不同；不能cast後直接傳給ROM。原callback_binding_verified與physical_rom_abi_verified均保持false。

## 七物件RV32與read-only callback pointers

[獨立七物件 verifier](typed-review/verify_native.py)編譯DA／RP／DR／BT／RTB／BL／BR並ld.lld -r。兩語各27個unmangled C ABI exports、零named undefined／writable allocated、67個relocation皆指向已定義符號。獨立parser還核對function call relocation的AUIPC／JALR pair，並確認br_state／br_parameters／bl_state／bl_parameters及既有RP／BT C chain都在同一bundle。

C bundle SHA：`a0fbc51dbdca3c4ab310f57633576cb1a0899857f6f1970e63dda20a2ac178ee`；
C++ bundle SHA：`b753544a626552d66379c59701057491ec4667d98923e3fb7769f35ad79facb6`。

BR object及bundle皆有12-byte const callback table；bundle中位於read-only、allocated的.rodata，offset340。reserved U32@offset344為0；offset340／348各有一個R_RISCV_32 relocation，分別指向已定義callback_state／callback_parameters（C++為對應local mangled符號）。這證明兩個真實C pointer與NULL欄已在native產物中，並未塞入原整數VA冒充函式pointer。

本選定scope沒有阻斷發現。部分連結仍是ET_REL、保留relocations；function-pointer providers不列為ELF undefined，並不表示ROM實作齊全。三個87C4 tasks的原機註冊、完整8E82 prerequisites／其他callbacks、原ROM ABI／no-context thunks、startup／IRQ／board layout與OTA接受條件仍未證明。沒有可燒錄BIN或實體BLE成功的宣稱。
