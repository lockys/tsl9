# R79 BLE descriptors：captured view 與真實 provider 的界線

可以提出四份既有12B captured descriptor view的符號化重建，合計48B；這不需要宣稱已知真實ROM的讀取extent。R9已保留exact12B records及hash，本輪只重用這些記錄，沒有新讀原descriptor／BIN／BOOT／ROM。**目前八個非空callback全部沒有current native FUNC entry，也不落在任何已重建body內**，所以不能以原PC數字假綁provider；必須另做必要code closure，或保留八個真function UND。

| view | 原HI／call PC | 參數／slot | 文件候選型別 |
| --- | --- | --- | --- |
| `19A78..19A84` | `8A2A → 8A34` | `a2`／`401A4` | `gapRolesCBs_t` |
| `19A94..19AA0` | `8F94 → 8FA4` | `a3`／`40130` | `gattServiceCBs_t` |
| `1A300..1A30C` | `121FC → 12204` | `a1`／`401B0` | `gapBondCBs_t` |
| `1A30C..1A318` | `121F4 → 12204` | `a2`／`401B0` | `gapCentralRoleCB_t` |

V1.30固定revision `64be9554615df522899579633530fd234d685682` 的API macros確實已保留在R9 `official-header.json` 的 **`aliases[].exact_definition`**。R77只查 `definitions[]` 而把V1.30 macro coverage記為unknown，判斷不完整；本輪更正，不修改舊seal。三份V1.30宣告與cached V1.40在移除whitespace／line continuation後一致。兩版四個struct都是三個function-pointer fields，在4-byte RV32模型下offset0/4/8、candidate sizeof12。

欄位意義依文件候選：GATT依序read／write／authorize；peripheral role為state change／RSSI／parameter update；bond為passcode／pair state／OOB；central role為RSSI／event／data-length-change。typedef完整原文及來源行號保存在evidence，沒有把它們捏成已證實的physical callback prototypes。

GATT原呼叫參數為 `a0=gp,a1=4,a2=16,a3=19A94`；文件模型把4與16解釋為numAttrs與encKeySize，不能當descriptor長度。Peripheral傳入raw entry a0、a1=0、a2=19A78；Central傳入raw entry a0、a1=1A300、a2=1A30C。先前已封存的selected-path CFG與callsite證據仍有效；三處都沒有直接descriptor field loads，status亦未用來證明註冊成功。呼叫者直接讀取descriptor bytes為0，不代表object size或ROM read length為0。

已保留public candidate ROM的table entries指向RegisterService `4CDC4`、PeripheralStart `6D38C`、CentralStart `6AC14`，各只有16B short entry anchor。R10／R11保留的完整selected regions是startup、memory、TMOS／heap／timer／clock／divide等；沒有覆蓋這三個consumer entry。本輪不開完整HEX、不fetch、不擴讀新ROM。故 **true provider read extent、立即copy或延遲借用、lifetime、ownership、physical ABI／callability都仍無法確認**。公開header與版本prefix一致不能建立實體ROM identity。

有限方案是把四份known captured view表示為GLOBAL DEFAULT OBJECT、各12B。八個nonnull欄位應各保留 `R_RISCV_32`，指向經original-PC ledger核對的真native FUNC；四個null必須是R9已觀察的exact0，不可為省事填零。只有原bytes/count本身可重用，不能把它們宣稱為true original object extent，也不能把native link後的relocated placeholder bytes直接當原numeric-address bytes驗證。

原八個目標為 `8B2E,8A3C,8778,10BAC,10BAA,10AB2,113C0,10AB0`。本輪以實際R78memory ELF `f5c67b279c0f81cd23e0427d32d43c50c86841d8b9edcea54ffcd04c3bd3c1c8`、707個FUNC metadata與exact origin map確認：八個都缺少entry與containing body。早期host/native model不等於當前platform原指令實作。現在四個descriptor本身也是UND NOTYPE/size0，各只有一個對應HI20 reference；沒有既存data provider可以直接聲稱可用。

因此若只加descriptor而未加callback code，current8UND消耗4個data UND、再引入8個code UND，會成為12，不能宣稱8→4。只有真callback closure完成且沒有另生未處理依賴後，才能重算最終差額。Parent另worker負責其有限CFG／code proposal；本包不重複讀取新body。新實作應更新既有R78active pipeline並保存原source preimages，不能fork另一個不一致的active verifier。

本輪亦修正R77過度嚴格的admission表述：verified physical extent不是忠實重建「已經保留的有限view」的前提；但它仍是宣稱true consumption/lifetime的必要證據。captured-view closure與resident provider proof是不同主張。此包只提出方案，未自行admit新payload、改產品、跑compiler／linker／r2／native producer、執行／模擬target、操作網路或硬體。`target_ready=false`，BOOT、IRQ、RAM、stack與OTA gates保持開放。

`contract.json`保存逐欄PC／null／候選role與current missing mapping，沒有重複raw hex payload。`validation.json`是8項有限metadata檢查，非ABI或實機測試。initial R79 SCOPE只綁exact prefix，後續admission不追改本研究phase。六檔封存後停止修改，`audit.py --verify`僅回讀member/input guards。
