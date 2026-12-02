# R68 retained init-check linkage and append-only alias contract

此包只核R67 source／ELF／manifest與R68已保存capture metadata。沒有讀原BIN、canonical、新的identity／license／initialized／ROM資料，也沒有編譯、連結、執行／模擬target、網路或硬體操作。沒有產生host activation／provisioning generator，沒有固定成功值或修改檢查。

基線R67：380files／256model inputs，manifest `6ca340e97a1e0e6f15c56a46c5eb4a6d743178dfb0ce591c0688d24462691851`。本worker核retained manifest與所用來源，沒有重算目的地所有產品，也不把提議的R68 alias當作已編譯證據。

[linkage-evidence.json](linkage-evidence.json)保存caller、private reader、raw comparison與capture guards；[guard-transition.json](guard-transition.json)保存六個既有frozen-prefix container的驗證、完整R67 prefix與alias-only append例子。

## 9E2C呼叫不需改動

原9E2C..9E66為58B。9E34以2B C.JAL呼叫private9D9E，讀取a0／a1後依原條件走既有config normalization與可能的persist路徑，兩路均到9E5C的4B JAL17→935C。這是局部控制流事實；前面的ROM／persist若不返回，不能保證後面的call必然執行。

R67兩語實際ELF均有一筆9E2C section offset48／type17→`tsl9_runtime_unported_935c`未解析引用，正是原9E5C。caller normalized SHA為`9ea89d25e9ff68e6e4b35a20f4d546767cfa804ab302d353057d06ba7a290736`。接入935C的新真實本體不需要更改caller的指令或符號引用。

## 共用private9D9E的原register契約

`tsl9_config_read_9d9e`是LOCAL FUNC、34B／14ops，原範圍9D9E..9DC0，normalized SHA `a82d722d2d9a4e4ce5ef4860545790074e01a36f5b6696859d3615ea3b3373d6`。目前沒有`tsl9_internal_config_read_9d9e` alias。

9DA2 fresh載入numeric ROM slot4004C中的pointer；配置32B frame、保存RA，設定`a0=currentSP`、`a1=08077B00`、`a2=8`，在9DB4間接轉移。返回後顯式LW `a0=SP+0`、`a1=SP+4`，恢復RA／SP並RET。

這是既有原register entry與兩個32位元結果，不應自行換成host C struct-return／成功狀態。ROM provider的count8／另一捕獲鏈的count6只保留raw operand，不能宣稱其單位、copy完成或實體Flash mapping；08077B00等所指內容沒有讀取。如果provider沒填stack，這些LW也不能由host替它補初始化值。

新單元可引用**單一強隱藏共體alias** `tsl9_internal_config_read_9d9e`：GLOBAL／HIDDEN／FUNC、size34、section/value/size全部等於既有LOCAL target，additional code bytes為0。兩語用externC避免mangling，不能加wrapper、複製本體、改舊static定義或普通C返回協定。JSON提供與既有alias模式相同的最小append文字；實際編譯後仍須驗證上述symbol／body條件。

## 必須保留的935C判斷

admitted capture僅有四個完整scope：935C..9388（44B／17ops）、9312..935C（74B／31ops）、9298..92D0（56B／22ops）、926E..9298（42B／17ops）。未讀92D0..9312 gap，沒有填資料或擴讀其他callee。本包只投影935C comparison operands，其他三個scope只保留count／identity guards，沒有host實作其生成運算。

9362呼叫9D9E；9368的LHU從SP+10把configRead第一個word的高16位先存S0；936E呼叫9312。之後S0左移／右移，`SUB a0,s0,a0`、`SEQZ a0,a0`，9380將結果SB到GP+175，也以a0返回0／1。最精確的caller predicate是：

`flag = ((zeroextend16(s0_after_9312) - full32(returned_a0)) mod 2^32 == 0)`。

S0初始snapshot能否等於call後S0，仍依9312完整callee-preservation契約；本包不靠未知provider保證它。**不能將右側回傳值偷偷截成16位元，也不能constanttrue／製造成功。** 9E2C原先清除的GP+177是另一個byte，不能誤當成GP+175結果或合併旗標。這些原code facts不證明資料是有效授權、實機認證成功或硬體／ROM相容。

## 完整prefix與guard transition

目前R67 `target_config_storage.c`完整17664B、SHA `360211857ed1f2babea5b64cb2e81882014053b2f02573dc32b8c48fef290117`，尾端已有newline。16980B歷史frozen prefix的SHA為`46b529fd470859d3f2f458384e3f653a9c4af0c2fb9316f8d5020b82c0da0ccb`；現有suffix684B、SHA `376355a41d1fbd2ed68eddeb8ee48a317af0920615ee5bb74f8733e1a29adc4b`。兩層都須保留，包括舊opaque註解；新admission只在append comment／新文件說明。

實際R67 memory verifier第33–59行及`round67-memory-native-binding.json`已有6個append container、47個unchanged來源，共53個preserved frozen native sources。config本來就是其中之一，所以新alias不能變成第7個container，也不能改frozen prefix成17664：

1. 原16980B／legacy SHA保持不變。
2. `current_sha256`與native_snapshot中的config source hash更新為實際新完整檔。
3. `appended_bytes`為684加新append長度；`appended_sha256`必須hash**整個16980之後的suffix**，不是只hash新alias。
4. 新`current_transition`另綁完整R67 17664B／SHA、真prior-product來源與新chunk長度／SHA。保留其他5個record、frozen witness／fixture不變。
5. 新unit／verifier／layout等source provenance依實際新增member明示更新，不停用guard或放寬全域allowlist。

JSON中的273B append只是一個未套用例子；父流程若選不同文字，須算實際hash，不能照抄例子digest。實際R68 C/C++仍需核舊10body、callerbytes／relocations不變、alias同section/value/size34，以及全平台真defined binding。

## 封存界線

只引用本包兩個JSON相對連結，沒有跨歷史MD相對link。`analyze.py`與`seal.py`僅做retained metadata／prefix hash／有限symbolic countercases，沒有編譯或執行target。一次seal後總6個non-build files；產品、helper與舊包不改，停止寫入。
