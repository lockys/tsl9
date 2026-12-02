# ID2966 GATT ingress：原始協定契約

`contract.json` 與 `prove-ingress.py` 固定原 ID2966 SHA-256 `0ee64183...2fb667`，以 raw bits、r2 靜態反組譯及 actual current620 ELF 核對。沒有執行或模擬 RV32、連網、操作硬體或產生封包／BIN。本證據不證明原 resident 已註冊或使用這個 callback，也不閉合原 ROM／callback ABI。

888C 本身包含入口過濾與 byte-parser，完整 `888C..8A56` 為 458B／153 個可達指令。8A48 是成功 checksum 後呼叫 14056 的位置，不是獨立 parser 函式入口。正常路徑傳入 a0=context、a1=attribute-like pointer、a2=chunk pointer、a3=原始 RV32 length；a4 沒有用來檢查普通 write offset。a1 必須可讀，原程式沒有替任意無效指標提供安全驗證。

入口順序如下，失敗效果不能改成統一清理：

1. `attr+8` byte 的 bit0x20 設定時，直接回8，不更新 parser 或時間。
2. `attr[0] != 2` 回0。讀 `LW(attr+4)` 所指的 u16；若等於0x2902，tail-delegate 到 nominal ROM400144，原 a0..a4 保留、a5=1，回傳與副作用未知。
3. 普通資料要求該 u16 等於 `LHU(LW(gp+36))`，再要求 `LHU(attr+10)==LHU(gp+42)`。不符回0，沒有 parser／時間更新。
4. 呼叫81B0。該26B wrapper 先呼叫 nominal4007C，再算 `low32(return*10)>>4`。888C 以 unsigned32 的 `now-last > 299` 判斷 timeout，只清 state，接著不論 chunk length 是否0都儲存 now。單位不是已證毫秒。

保存的 SDK header 在 RV32 下有對應的 len／UUID pointer／permissions／handle 欄位，以及 `ProcessCCCWriteReq` 的 nominal400144 位置；這只是候選交叉核對，原 target ROM words 與 ABI 仍未知。普通路不讀 attr+12 的 value pointer，也沒有依 context 選擇另一組狀態。

| 數值記憶體 | 寬度／用途 |
| --- | --- |
| GP+138 | u16 payload count |
| GP+142 | u16 宣告 payload length |
| GP+156 | u8 parser state |
| GP+160 | u32 last time |
| GP+164 | u8 command |
| GP+165 | u8 running sum |
| 2000B9D8..2000BDE8 | 有限 guard 下的1040B payload buffer |

GP=20004000 是此映像的數值模型，不是實體 RAM／IRQ 或任意 alias 有效性的證明。

| State | 當前 byte 的處理 |
| --- | --- |
| 0 | 要求55；成功→1，否則清state並丟棄該byte |
| 1 | 要求7F；成功→2並清sum，否則清state並丟棄 |
| 2 | 保存command，→3，加入sum |
| 3 | 保存length高byte，→4，加入sum |
| 4 | 清count、合併length低byte；0→6，1..1040→5，超過1040→0；三條路最後都把低byte加入sum |
| 5 | 先要求舊count<=1039；儲存byte、count加1，若新count>=live length則→6，加入sum。超界只清state，沒有本次儲存或sum更新 |
| 6 | 比對live sum；相同才呼叫14056，之後不論其回傳值都清state。不同只清state |
| 其他 | 清state並丟棄該byte |

Checksum 是 command、兩個 length bytes 及被接受 payload bytes 的和 modulo256；不包含55、7F或收到的checksum。錯誤沒有重新處理同一byte，也沒有把 count／length／command／sum／buffer 全部清零。1040是宣告的 payload 上限，不是 chunk 或總frame上限；正常 frame 另有6B overhead。既有 TX8A56 的1039上限是另一方向的契約。

狀態跨 callback 保留，且是同一組全域地址，沒有保存第一段 context。成功 router 使用收到 checksum 的那次 chunk 的 context；同一chunk也可以完成多個frame。a3 沒有在入口縮成u16，只有 loop index 比較時取低16；有限普通模型必須明列 a3<=65535。對更大的原始 a3，不能假定它自動截短或保證迴圈終止。Provider／router 可修改 live numeric memory；原 ABI、alias、重入與IRQ次序都未閉合。

14056 的本證據只涵蓋100B OTA selection slice 到140BA；由 parser 的 u8 command 可證只有 E/R/S/U/W 走14094→9C4A。a0=context、a1=command、a2=buffer、a3=live u16 payload length。OTA 路徑保留9C4A的a0回傳，但 parser 忽略它，最後正常回0。其他 command 的完整 router bodies 是其他義務，不把此slice稱為整個router。Current620 actual allocation map 對 parser458B 與這100B router slice均沒有storage；81B0的26B則已有真實storage。

## 兩張有限派表

126A8 的LBU減1後AND255，在126B4以 unsigned `6<index` 排除，故126E6的JR索引0..6。表base1A58C、7word／28B，公式為 `base + sign_extend32(LW(base+4*index))`，JR再清bit0。原始七個目標依序為126E8、12712、128CA、1272A、1273E、128CA、127EE。

14512 的LBU在14518以 unsigned `4<index` 排除，故1452C的JR索引0..4。表base1A6A4、5word／20B，使用同一相對公式；目標依序為1452E、1453E、1454A、1473E、14748。全部 pre-JR 值原本已為偶數，沒有默默丟棄原word低bit。每個原word、signed delta、target與目標首指令的fresh r2核對都在JSON。

1A58C的28B已位於 `.rodata.tsl9v4160.observed_fragment_1a547` 的 OBJECT191 carrier，offset69；actual ELF 在這28B內沒有RELА。它是原地址下的raw relative words，不等同已加入ADD32／SUB32語義，也不能重複配置或稱可任意搬移。1A6A4的20B則無 current620 storage。本證據只給有限讀域和原數值target，不代替 producer 的全部case CFG／callee閉合。

兩段guard的已知入邊另從 current620 的21494個指令、producer固定7224B／2422指令圖、實際534個ADD32 target、32個已知self-PC／linked-return edge及新12個有限target檢查，沒有已知interior bypass。這不排除未知ROM、任意間接入口或記憶體mutation。Producer圖只單向pin原始 `native/raw-closure.json`，不依賴待產的native plan，避免循環自證。

155AE另可證 `N=12`、155B0取 source19DD4、dest SP+4，再於155BA呼叫既有182B的19BF0。原12B及hash均列出，current620無該資料storage。在有效且不wrap的數值RAM destination條件下，source已4-byte對齊：dest對齊時讀三個LW，其餘residue走12次LBU，因此只需19DD4..19DE0。這是caller-local observed-read span，不證原完整C物件、真stack或physical alias；沒有替它建立provider。

## 重播與封存

`python -X utf8 -B prove-ingress.py --check` 只做靜態解碼／ELF讀取，再逐byte比較contract。`source_map` 保存七個有明確邊界的反組譯視窗共888B，沒有CPU stepper／ESIL；完整parser另以靜態CFG走訪核對全部153指令，不在第一個RET截斷。歷史路徑保留W絕對位置，不保證搬移後直接重播。`seal.json` 固定README、checker及contract；封存後停止寫入。
