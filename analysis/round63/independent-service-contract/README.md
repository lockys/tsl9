# R63：15378 service dispatcher 的獨立靜態契約

獲准完整範圍窄化為 **`15378..1611E`（end exclusive），3,494B／1,419條指令**。先以 canonical CFG 加上獲准的相對 switch table 解出邊界，再只對此完整 code 做一次 fresh r2；所有 selected raw bytes、指令大小／opcode、直接 immediate 目標都相符。沒有編譯、執行或模擬 firmware、連網或接硬體，也未改產品、父方 stage、舊 sealed package、Git／設定／memory。

[static-evidence.json](static-evidence.json) 保存完整 rows、207個直接跨 body 轉移、GP／PC pair、253表項及 caller retained records；[audit_static.py](audit_static.py) 可重現本輪唯一 fresh producer。它只載入已封存 R62 的 host bitfield decoder 定義，不執行舊 producer。固定 Runtime base=`8000`，SHA256=`32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`；canonical SHA256=`82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8`。

## 邊界、scope 修正與 switch

初始 max=`15500` 不足：`1539A`、`153E6` 都以4B BLTU到 `1553A`。擴充 max=`15600` 後，**新獲准**的 table 顯示 targets 最遠到 `160FA`；在收到 max=`16200` 的明確擴充前，沒有閱讀窗外 code，也沒有啟動 fresh r2。這兩次 preview 是 gap 證據，沒有當作完整 body oracle。canonical 保持原樣。

只讀 `1A378..1A76C` 的253×4B words，共1,012B；每項以 signed int32 offset 加原 table base（wrap32）解出目標。**253 ordinals→171不同入口**，所有重複槽及順序完整保留。鄰接 `1A76C` 與其他資料內容沒有讀取。正確指令是：

- `153EA/153EE` 形成原 table base=`1A378`；`153DE` 截 s2低8、`153E6` 檢查 `s2<=252`。
- `153F2` index乘4、`153F4` 加base、`153F6` LW相對word、`153FA` 加回base、**`153FC JR a5`**。
- `15404` 已是 case 中的恢復s2指令，並非switch JR。JR沒有普通 fallthrough；其253條 ordinal edges 必須由表證據提供。

完整 CFG 有1,419節點；保留 table ordinal 多重邊時1,514 edges，deduplicate同一目標後1,432 edges。全部節點在「opaque callee 正常返回／switch 可採任一已證表項」抽象下 syntactically reachable，所有本地／表目標均為指令邊界，沒有跨 end fallthrough。唯一RET在 `15544`，之後仍有大量 table cases，一直到 `1611E`；不能用第一個RET截短。這不是語義路徑可行性或實際執行證明。

## 已確認的入口與參數流

入口配置16B frame，保存RA、s0、s1、s2。`1537C` 形成GP+84位址、`15380` LW得到pointer，`15386` 讀pointer+4 byte並mask8。若此bit非零，原式 **`(raw a0+6)&255 >2`** 就走 `1553A` epilogue；未新增合法值／channel 限制或pointer guard。

接著 `1539E` 讀GP+357 byte。非零路徑先恢復原保存寄存器，`153AC` 清GP+357，設定 a0=0、a1=3、a2=1，恢復SP後 `153B8` 以4B JAL x0尾至 `17DFA`。此優先順序在 index dispatch 前，不能把某個輸入粗略稱為總是被忽略。

另一分支在 `153BC` 計算raw a0−1；`153C0` 用低8判斷是否<=7。符合時，將 **address-only `152D2`** 與a1=0、a2=20、a3=0交給 `9102`（`153DA`）。其角色／callability不能只由載址推知，也沒有讀取其本體。`153C6` 的s0保留**完整原始a0**，再於 `153DE` 將s2截低8供表索引；不能全域先轉uint8而改變 case 內的raw s0。表索引>252則到原epilogue。

案例各自保留原常數、fresh load、條件與 raw call／tail；所有來源 rows與 edge inventories均在JSON。共有 **37 calls（rd1）＋170 tails（rd0），全部是4B JAL**；另14條conditional、2個本地jump、1個computed switch、1個RET。沒有 direct ROM target 或 ROM function-pointer call。這不能否定下游存在 ROM／硬體依賴，本輪沒有讀任何其他callee本體，也沒有依名稱宣稱其業務功能或成功。

例：`15518` fresh讀pointer+4並mask16，依原分支及 `15534→AB12` raw回值，才選擇尾至 `17048` 或返回；保留這兩種出口。`15DDC` 讀GP+356 byte，原式先減1、截低8、比較>3，再加13，故a0為13或14後尾至 `B57E`；不推成硬體模式或時間單位。末 case `160FA` a0=0呼叫 `9680`，之後恢復RA／s-registers，將 **address-only `99C6`**、0、1000、0交給 `9102`，於 `1611A` 尾跳，才到完整end=`1611E`。沒有讀99C6內容或把載址稱為成功呼叫。

3組PC pair都是I-address form：`153D2/153D6→152D2`、`153EA/153EE→1A378`、`16110/16114→99C6`，保留 own HI／LO source anchors。GP指令恰4處：GP+84 address-provider、`1539E` LBU357、`153AC` SB357、`15DDC` LBU356。最小訪問window不是配置、C struct、ownership或實體RAM證明。

## 來自111D2的 retained caller 證據

只重用已封存 R55 `111D2..112BE` 的236B／83 records與當時 raw/canonical核對；本輪沒有fresh讀這個body。來源 SHA256=`e43523db8bbba11be9f763be4d017f5e81dd4fe5f0f38d80b9a7269aca969d3f`。

`111FA` 把incoming a0保存於s1；只有 state+4非零、state+1為零、GP+88 pointer所指candidate的+2/+4兩halfword合word等於state+4時，才可能到這兩處call：

| call site | a0來源 | 其他原寄存器觀察 |
|---|---|---|
| `1123A` | state+10非零選candidate byte+1（`11236`）；否則byte+0（`112AC`） | a2=candidate+2 halfword；a3=state+4 word；a4=state+10 byte；a1在該片段無已知設定 |
| `112B6` | s1等於1時，`112B2` 設a0=255 | a2同上；a3=stateword；a4仍是比對用合word；a1無已知設定 |

這是retained資料流，不能推完整ABI、實際呼叫或呼叫後成功。尤其literal255仍先經新root的masked gate及GP357優先路徑，不等同於簡單default no-op。

## 未知與封存

原producer的generic PC-pair helper對三組address pair都寫入 `target_contents_read=false`；對152D2／99C6正確，但table pair的此標籤有誤，**1A378 table確實已依新增admission讀取1,012B**。原producer與SHA原樣保留，不重跑；contract／final-audit明示這個更正。253個raw words、table digest、位址／CFG／指令證據均不受影響。

GP provider、pointer資料範圍／同步、所有下游ABI／狀態語義、152D2／99C6角色、外部effects、實體RAM／ROM／IRQ／stack預算與final linker placement仍未證。[contract.json](contract.json) 明確列出限制。原指令的參數常數不轉換為實體duration；不增加dummy、allocation、null/bounds repairs或統一成功碼。本輪沒有可燒錄BIN。

封存時仍為R62 live：349files／240inputs，manifest SHA256=`3b5a452d877348e2283b75823a5cd3233500435b5e7630680dcb4b4e26f6f13a`。恰6個非build檔案；[final-audit.json](final-audit.json) 回讀驗證本包、當前輸入身分與抽象stack平衡後即停止修改，不重跑成功producer。
