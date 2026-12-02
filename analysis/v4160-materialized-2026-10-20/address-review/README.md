# 八個opaque位址：caller用途與最小readonly view

**只新增一個有界資料provider：`1AB34..1AB37` 的3B caller-local readonly view。** 原bytes `7F 00 81`，沒有補零或推測原始完整object長度／型別。其餘`19DEC/19DFC`仍是opaque參數地址，沒有生成data provider。前五個code候選由另一agent追CFG，本支線沒有重做code body。

固定來源為ID2966、76800B，SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，採既有base8000模型。沒有網路、目標執行／模擬、硬體、D或父source修改，也未改上一輪封存。

## 八位址的caller／use

| address | 全image相鄰PCREL候選highPC | 已核caller用途 | 可證結論 |
|---|---|---|---|
| `8614` | `8EC8,8F82,8F98` | 地址置a0，分別在8ED0／8F8A／8FA0經`*(40080)` JALR；回傳a0存GP+157／148／152 | caller只證地址參數與回傳值使用；ROM語意／ABI未知 |
| `8C82` | `8FF0` | a0→8FF8的`*(40080)` JALR，回傳a0存GP+144 | 同上，body由code支線另證 |
| `9AD2` | `9B08,9B6E` | 9B76 direct9124以a0地址寫入record+4；901A dispatcher讀record+4作indirect call；9B12 direct90B0另以此地址比對記錄 | 可證callback-address用法，body／ABI另證；不是本caller直接call9AD2 |
| `16F00` | `1705E` | a0→1706A的`*(40080)` JALR，回傳a0存GP+363 | opaque參數；code支線另證 |
| `172B6` | `173BC` | a0→173C4的`*(40080)` JALR，回傳a0存GP+365 | opaque參數；code支線另證 |
| `19DEC` | `8DB4,8EE8` | a2=地址、a1=13、a0=774；8DC2／8EF6透過`*(40174)` C.JALR | 未知ROM參數；13不是已證byte count，無caller-local dereference可定extent |
| `19DFC` | `8FBC` | a3=地址、a2=16、a1=4、a0=GP；8FCC透過`*(40130)` C.JALR | 16／4的單位與意義未知；無caller-local dereference或pointer-word角色證明 |
| `1AB34` | `8F44` | runtime byte &3，skip3後以base+index做signed LB | index完整domain={0,1,2}；最小enclosing read view3B |

固定完整image的bounded raw scan只枚舉2-byte對齊的AUIPC＋相鄰I/S-format matching-register pairs，共12個候選；每一處再核caller原bits／反組譯。此掃描不等於列出LUI、寄存器運算、外部ROM等所有可能reference。新增8DB4與9B08證據已傳code支線，不遞迴追未知callee。

## 三byte的原bits證明

| PC | raw bytes | 約束／用途 |
|---|---|---|
| `8F3A` | `83c77700` | LBU從runtime資料pointer+7取得byte |
| `8F3E` | `8d8b` | ANDI a5,3，結果只能0..3 |
| `8F40` | `638fe700` | 與a4=3比較，等3即跳8F5E，略過table read |
| `8F44/8F48` | `17270100130707bf` | AUIPC/ADDI得到1AB34 |
| `8F4C` | `ba97` | 將masked runtime index加到base；中間無call |
| `8F4E` | `83850700` | signed LB a1,0(a5)，一次僅讀1B |
| `8F58/8F5A` | `c205c181` | 左移16再logical右移16，保留結果低16bits |
| `8F5C` | `8297` | 以a0=25、a1=上述scalar經`*(40154)` C.JALR |

這不是把index假定固定，也沒有用UI限制縮域。Host-only有限256-byte domain核算得到可讀index正好0／1／2；三個原literal經signed LB再取低16bits為127、0、65409（0xFF81）。此純數值核算不代表執行了firmware或ROM。未知ROM接收的是scalar a1；其ABI／效果仍未知。

## 19DEC／19DFC的停止條件

19DEC兩個caller都形成相同a2指標與a1=13；這支持一個一致的ROM參數模式，但沒有證明ROM會讀13B，不能把它當已閉合object。19DFC只把地址放a3，a2=16／a1=4無法證明是16B、4×16B或pointer table。即使hex看似字串／pointer，也沒有caller-local load/store支持語意或最小完整extent。

因此兩者仍為UND，沒有RO配置、假data型別、猜pointer relocation或補相鄰bytes。`review.json`只保存proposed13／16-byte slice hash以標示原檔取證位置，沒有把這些slice當provider或extent證明。

## readonly_data_native原生元件

`native/src/readonly_data_native.c/.h`用C11／C++17加明確RO assembly labels表示一次三byte storage：

- `tsl9v4160_readonly_1ab34_view`：OBJECT size3，原bytes一次配置。
- `__tsl9v4160_address_1ab34`：同section NOTYPE size0 view，沒有ABS替代、第二份storage或pointer value。

Section kind為RO，原VA1AB34；header只宣告raw byte carrier。3B是所有已證caller-local read所需的最小enclosing view，並非原始完整object extent／semantic type，也不是實體flashreadonly證明。

初版C-array+.set alias被型別gate拒絕：LLVM將alias繼承成OBJECT。失敗build保留；改成同RO section兩個明示型別labels後通過，沒有放寬NOTYPE gate。

C11與C++17 RV32 objects及DATA-LAYOUT-ONLY.elf各自逐byte相同；1個RO section、3B、0UND、0relocation、0code／RAM。後者entry0，只是單獨資料layout核對，沒有未知provider數字置換，更不是可執行／可燒錄韌體。

兩個真ELF反例均拒絕：將address view的section-index改ABS、破壞index2的原literal byte。成功收據：`native/build/cf2af2bf12e04b958044b752092fde53/verification.json`，亦保存為native/latest-verification.json。

## 封存索引

| file | SHA256 |
|---|---|
| `review.json` | `c9521e177b31c326ec15295914a5d98089f189df61ac8b309ae3e2d68de2ce25` |
| `native/plan.json` | `58abf72d143b9a8657010a6c61155dcd2d49a27b4ffced733992469b0ed8065e` |
| `native/src/readonly_data_native.c` | `02cfa6ada866ebf4f6e3c89090296011c1eac794efed3d24dda438be539361ce` |
| `native/src/readonly_data_native.h` | `1e554d9357a985ed3a823f4485f92ac10dd6bcf9864cf8cce51d756c2230b858` |
| `native/latest-verification.json` | `267849ea7dd3151b00c9d78ef372656b110218445f3fce46330bc99f67565492` |

`native/plan.json`的CFG_review_sha256／caller_use_review_sha256都pin本review.json。重做：`inspect.py`（靜態r2／bits證據）→`native/audit.py`（本機RV32 compile/link/ELF核對，可給--firmware同hashBIN）。預設歷史路徑屬W快照，不宣稱搬移後自動可重跑。

ROM pointer values／target bodies／ABI、其他callback、原始data型別與完整extent、實體MCU／memory／stack、IRQ ABI、BOOT/root、ID2966硬體適用性及完整firmware／OTA仍未知；target_ready／ota_verified=false。
