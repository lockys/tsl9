# V4.1.60 command body／保存 BOOT／APK 的來源邊界

PASS：原 ID2966 `9C4A..9E5C` 的530B／169指令、局部caller與helpers已獨立raw/r2核對，所有handler指令可由該原entry靜態到達。新版不能套用舊Runtime的回應／結束條件。本輪不產生frame、候選包、C native provider或可刷宣稱。

固定來源：

| 來源 | SHA256 | 本輪能支持的範圍 |
|---|---|---|
| ID2966 V4.1.60，76800B，base8000 | `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` | 本輪新版command與page流程 |
| 保存 BOOT，12288B，base1000 | `650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb` | 該份BOOT原指令；未證它就是V4.1.60硬體上的BOOT |
| 舊Runtime V4.1.00 | `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc` | 舊OTA review與75頁API/candidate逐byte核對；不能轉稱ID2966已驗 |
| 原APK1.2.7 miniapp bundle | `98d0959f26747f9ec867dab56efe32cb3dfaa2769dd6aa32fd48679c3870a188` | 本機保留JS的控制payload與回應接受條件，未執行App |

舊completion-ledger／receiver-review／APK-review仍有用，但須按來源分層：BOOT數值範圍仍是同份650cbb的事實；APK framing／15B mode+UID14／16B page+UID14可重新比較；舊Runtime各PC、active byte177、空W／弱E條件、舊native RAM/lookup272B義務不能直接套到新image。本輪沒有重跑75頁封裝、API頁面校驗或協商MTU。

## 新Runtime命令

entry可見register為a0 context、a1 command、a2 payload pointer、a3 payload length；active byte在gp+169。原router `14056` 將U/E/R/S/W路徑收斂到`14094 JAL9C4A`。這是本地原碼edge，不證完整resident／BLE現場reachability或原C ABI。

| 命令 | 新版guard與順序 | 原call／效果 |
|---|---|---|
| U /55 | `9D36`先清active；`9D3A→92F2`比較UID14，length參數是`uint8(n-1)`；成功後才讀mode | mode1時`9D5A/9D6E→9124`排8E18/9EE0，數值delay200/400；UID成功各mode皆`9D7A→13F66`回一byte1；失敗不回且active已清 |
| S /53 | `9D80`先讀mode、存兩byte回應草稿；`9D9A→92F2(uint8(n-1),payload+1)`；mode0且UID成功才置active | 成功`[mode,1]`；失敗清active、回`[255,1]`；`9DB4→13E98`，n2。此branch沒有schedule或metadata helper |
| W /57 | active、`9CA6`精確n1026；BE16 page；unsigned地址guard | page0..27，目的`08001000 +1024*page`，更新方向是BOOT區；四次program返回且256次word readback全相等後，`9DF4→9B8E`完整頁echo。mismatch走一byte255 |
| R /52 | active、`9DD0`精確n16、`9DDA→92F2(14,payload+2)`；成功後才讀BE16 page | `9DF4→9B8E`回完整頁。此branch**沒有**W的page0..27限制，body接受的index是u16；不自行加W guard |
| E /45 | active、`9E02`精確n15、`9E0A`mode0、`9E14→92F2(14,payload+1)` | 全通過後`9E2C`清active；`9E30/9E44→9124`排8E18/99E8，delay200/400；經`9DB4→13E98`請求empty E。失敗未到clear，不清active |

U/S的length是原指令的u8縮窄，不擅自改成strict15；E/R則是新明示的strict15／16。所有UID條件僅核長度／比較指令，不讀取、生成或公開任何實際identifier，也不建立真控制frame。delay只是傳入9124的數字；ROM timer／callback／disconnect／metadata/reset執行仍有前輪registry ABI的未知。

## W的真page worker與live readback

`9CD2`令src=payload+2；`9CD6`計src&3，`9CDA`令aligned=src-(src&3)。只有未對齊時才`9CEC`呼叫nominal4004C：a0=aligned、a1=原src、a2=1024。向下移1..3B形成重疊，copy行為、RAM有效性、alignment fault及saved register preservation不可假成memmove。

`9D00`依offset0/256/512/768呼叫**9C0A**，不是197BE SNVcallback。9C0A先以mask136清CSR800，依序call18E98、以a0=49 call18E90、call18EC4、以目的a0／來源a1 call18EF2、call18EB6，最後以同mask set CSR800。這是原CSR和call順序，不等於完整中斷／硬體成功證明，也不是保存並恢復原CSR值。

每次program返回後才繼續，四次全返回才開始readback。每offset0..1020 step4，先`9D10`讀Flash word到a2，再`9D16`讀live source word到a3，`9D18`比較，首個mismatch即離開。source不是凍結原download副本；alias／先前copy／program副作用必須由synthetic backend保留。mismatch `9E52`設定255，經`9D7A→13F66`；13F66把lowbyte存sp+15，n1，call13B4C，並非完整頁回覆。

## 9B8E：W/R完整1026B echo

原`9B8E..9C0A`124B流程為：

1. `9B96`從nominal40070取allocator，`9BA6/9BAE`請求1026B。返回0走9BFA epilog RET，沒有TX。
2. `9BB6/9BBA`把saved index寫成BE16到buf[1]/buf[0]。
3. `9BC2`讀nominal4004C，`9BD4`以dst=buf+2、src=`uint32((20004+index)<<10)`、n1024呼叫。這要讀數值Flash alias，不能直接用原download bytes當結果。
4. `9BE0→8A56`：a0=original context、a1=original W/R、a2=buf、a3=1026。
5. `9BE4`置a0=buf，`9BE8`取nominal40068到t1，恢復regs/SP後`9BF8 JRt1`。free與caller返回由未知callee決定，沒有本地統一status值。

W先有page bound，R未有；R的u16索引可能形成保存image外的src數值，這只是原body語義，不是實體有效讀取或可存取範圍證明。allocator/copy/TX/free與resident ABI均保留unknown，未傳送任何內容。

新parser `89E0/89E4`拒絕payload>1040；8A56 TX入口上限1039。W payload1026 = BE16 index2 + data1024；frame overhead6，因此1032B。未重建或傳送frame。

## APK與保存BOOT的相容性界線

原APK `UpgradeEnd` byte71825實際傳`[is_app]+GetUid14`，`SendRead` byte71701傳BE16 index+GetUid14；`getUidUint8Array` byte135121從deviceinfo buf取slice(4,18)，長度不足時是14B zero fallback。這是原source，沒有代入真裝置值。Runtime寫BOOT的is_app=0形狀符合新版E strict15/mode0；不等於身份匹配或重啟成功。

APK收到S兩byte且byte1=1會啟用Read（另有hw20/admin的local override）；W只在一byte0或完整PageSize且逐byteVerify成功才遞增index。新Runtime的S capability與完整1026B W/R echo對得上此靜態形狀。

保存650cbb BOOT依舊S mode1、UID14、W n1026、page0..95、目的08008000方向寫Runtime。其E body只檢active，沒有新版Runtime的strict15/mode0/UID重驗；這不能代表另一份BOOT或原機安裝版本。

有一個必須保留的靜態缺口：保存BOOT W成功在2294/2296把n/ptr設0，走22FE→2AA0→1848。2AA0未替它補一byte0；1848 framing按n+6輸出。在這條路徑確實到empty W frame、且APK普通PageSize=1026的條件下，原APK的W接受式不接受length0，index不增、會重試。這不是現場量測的不相容，也不否定其他BOOT版本；但足以阻止把舊「page bounds相容」宣稱成ID2966更新鏈已通。本scope封存後另行比較4個已保存BOOT variants，不回寫舊seal。

可讀C/C++模型的真缺口因此是新版command/state/response順序、numeric RAM／copy live overlap、9C0A worker與CSR/status49、allocator/Flash-echo/TX/free，以及所有unknown return／read results。不能只擴197BE，不能省E身份guard、把R硬套W bound、把echo縮成page-only ACK，或合成完整映像count/hash驗證。

重播只讀本機原始source與已保存evidence，僅輸出此scope的review.json：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-v4160-ota-route-2026-10-21/protocol-review/review-protocol.py
```

全程無原碼執行／模擬、網路、BLE、硬體、Flash或candidate包操作；沒有可刷／OTA-ready結論。README/seal＋一次readonly readback後停止本scope寫入。
