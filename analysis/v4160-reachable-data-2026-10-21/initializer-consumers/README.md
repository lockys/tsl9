# Initializer pointers：有限本地讀域

本輪可支持的最小新增資料是 **`[1AB44,1AB46)` 的2 bytes `F1 FF`**，little-endian unsigned16為`FFF1`。這是條件本地讀取的原始 storage view，可由獨立 byte array 或明示 little-endian 的私人 uint16 storage 表示；不是原始C型別或完整物件範圍證明，也不關閉任何canonical UND／GATT或resident ABI。

基線為 `finite-data-extension-190bd08439fa480cbb4400235344099e/verification.json`，SHA256 `19d64ea10cafb390d859689c234a87d02fc8efb58ea27664f52ef7a7ffec2b45`，651alloc／8107RELA／23UND。原ID2966 SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。重用已封存native-image-review的reset/initializer證據，沒有重做copy實作。

| initializer偏移／RAM槽位 | LE32初值 | 本地consumer與結論 |
|---|---|---|
| +12／2000400C | 1AB38 | 未證本地target讀取。原source前8B呈`LE32 2, LE32 1AB40`形狀；不因此配置8B descriptor或讀取1AB40。 |
| +28／2000401C | 1AB42 | 未證本地target讀取。原source首byte為28，不能單靠此值或相鄰地址推object長度。 |
| +36／20004024 | 1AB44 | `88CA` a4=GP；`88CE` LW a4,[a4+36]；`88D0` LHU a4,[a4]；`88D4`與a6比較，不等退出。一次2B讀取，無此讀取的loop。 |

第三項的精確條件是原GP上下文成立，且在`88CE`時 **live RAM槽位GP+36仍等於初始化值1AB44**。觀察到的有限讀offset為0、1；若這個RAM指標被修改，該指令實際讀取目標也會改變。不能把initializer當成全生命週期不變指標。

表確已逃逸：`8E8C`設s0=40000；`8FB8`從s0+304讀間接目標（nominal40130）；`8FBC/8FC0`形成a3=19DFC，`8FC4` a2=16、`8FC6` a1=4、`8FC8` a0=GP，`8FCC` C.JALR。只按原寄存器關係記錄；不以候選SDK的service/attribute名稱或讀取ABI代證前兩個target的extent。返回後直接載入下一resident槽位，沒有在這裡驗證表字段。未知resident／任意RAM alias寫入未被排除。

`87FC→8800`與`88DC`讀取的是 **GP+42** 的RAM halfword（第三16B record的+10位置）；不是對flash地址1AB42解參考，也不是GP+28指標讀取。不可將十六進位地址尾數相似當作引用。

checker在原始source instruction boundaries掃描全部已捕獲code共24,025指令，列出9個GP小offset直接operand，與4個GP+0 alias seed（reset、註冊、GP42讀取、GP36讀取）。直接GP+12/+28/+36 load/store沒有其他命中；實際8107RELA的HI target按真section provider/value/addend解析，相關RAM／source範圍只有reset對GP的materialization。這是限定掃描，不是任意alias、未知動態caller、未捕獲區域或resident的全域陰性證明。另以fresh r2核4個source context共41條指令，每個byte／寬度對照原BIN。

兩語言基線object hash一致；兩個numeric witness的全部650個非RAM admitted sections逐byte符合原source，23UND與8107RELA均核實。新2B與651舊配置無重疊。當前witness在1AB44沒有真section，只有PT_LOAD padding的`00 00`，與原`F1 FF`不同。這不能計為已有source storage，也不能透過填整個hole補上其他資料。

8個實際host raw-field／資料變異由同一gate拒絕：initializer指標改值、LHU變LW、record偏移36變28、GP alias目的寄存器改值、literal改byte、註冊record數改值、resident slot改值、GP42讀寬變值。這些是靜態operand檢查，不是目標程式執行或模擬。

本scope不產native provider、不修改ROOT／D、不組BIN、不執行原始或重建目標、不連網或接觸硬體。1AB38與1AB42的extent仍未知；其他gap不納入。後續producer若採2B提案，應保留private storage identity與以上條件，不能藉同VA減少callback／resident canonical義務。

唯讀重播：

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-reachable-data-2026-10-21/initializer-consumers/check-consumers.py --check
```

`seal.json`採`passed`與`members[{path,bytes,sha256}]`；只讀重播通過後停止寫入。
