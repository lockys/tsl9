# 歷史 resident 候選：只證版本前綴條件成立

歷史候選的**實際 embedded marker** 是 `CH32V20x_BLE_LIB_V1.31`。原 ID2966 app 要求比較的前21B為 `CH32V20x_BLE_LIB_V1.3`，兩者在該域相同；歷史字串尾端的 `1` 位於index21，不在原比較域。這只證資料前綴條件成立，沒有證明候選能通過實際 comparator、可替代原機 resident 或可執行／OTA。

原 app 的門仍是199E2本體：199F4從nominal4003C讀callee pointer；199F6從nominal40034讀字串pointer；a0=該word、a1=1AB1C、a2=21，19A04 C.JALR後19A06以完整32-bit returned a0測非零。非零續19A0A，零則到19A08本地self-loop。1AB31的NUL未納入21B。原callee的比較／過讀／clobber、IRQ與外部mutation均未知。

本scope重新核原40B門的raw operands、actual current640 ELF／8107 RELA／31 UND、唯一199FC HI及其19A00 own LOW；原 `__tsl9v4160_address_1ab1c` 保持真UND。先前 `app-version-contract` 的contract／seal／三members只讀引用，不改寫，也沒有把新檢查回填成舊scope的封存後replay。

| 項目 | 歷史候選實物證據 |
|---|---|
| 官方commit | `ec059e0b18046b111ee850e44f105fcd095e775c`，沿用parent已保存download.json；本scope沒有網路請求 |
| header | 243435B，SHA `647a185941fedeb6ba16d544d9bca91a6f53219bb649a5513b59abeb21a9a94c`；註解V1.30／2023-07-01，VER_FILE為`...V1.3` |
| 原HEX | 526184B，SHA `11d849ac3333535b31dae1941afd8d59fa99ad7760de5c1e64bdfcc8c0024bb5`；header與HEX各自SHA及Git blob身份均核對 |
| strict carrier主段 | `[40000,6EA66)`，191078B，SHA `133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22`；使用另一agent已產生的carrier，沒有重做HEX decoder |
| 實際40034 word | 6E6A0，指向原bytes的`CH32V20x_BLE_LIB_V1.31`＋NUL |
| 實際4003C word | 20000442，為linked-RAM target；此scope未證其安裝、callee body、自訂XW ISA或ABI |

歷史／較新header在VER_FILE上分別為V1.3／V1.4；兩者的候選table公式、VER_LIB=JT0、tmos_memcmp=JT2及BLE_LibInit=JT28在報告逐行列出。這是所選definitions的對照，沒有宣稱整份header API／struct layout／resident ABI完全相等。header V1.30、VER_FILE V1.3及實際marker V1.31是三個分別核對的觀察，沒有以其中一個取代另一個。

較新候選實際marker `...V1.40` 的index20為`4`，與app預期`3`不符；歷史候選前21B則相同。若實際安裝的比較provider遵循預期BOOL byte-equality契約、讀取這21B且operands未變，歷史候選將返回非零並通過原branch。這個條件句不等於已執行該RAM callee；同一數值target20000442也不證兩版body相同。

負例包含原LI長度改22、版本word來源改40008、pass branch反轉，均由同一raw operand predicate拒絕，不靠外層整份hash。另有純byte-domain fixtures：改index20會破壞prefix相等；只改index21的suffix仍匹配；若改用22B包含app NUL比較，則歷史`...V1.31`不相等。這些是有限靜態字節／operand檢查，沒有執行原memcmp或RV32。

只讀重播：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B './apk-analysis/tsl9-wch-resident-candidate-2026-10-21/historical-version-contract/prove-historical.py' --check
```

只在本新scope產生證據、README與seal；未修改原app、native、ROOT、D或舊seal，未網路／target execution／emulation／硬體操作，未生成patch或provider。原31 UND、實體晶片／PCB、resident／IRQ／memory與BOOT／OTA適用性仍未閉合。
