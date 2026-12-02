# 24 個 materialized-only UND：固定 artifact 與直接 consumer

固定 ID2966 原 BIN SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，76800B，VA base `8000`。本報告的 artifact 基線是 `extension-eb46b3d5c531432a8406c2a844792041`，不是後續37-root整合：實際 C/C++ ET_REL 同 SHA256 `6cca5e2805b1bd9b6efde3ac1f4b43ddd8827d290b22645dfa4cfc3e9e07a333`，61 UND中24個 address UND，有26筆實際HI20取址引用。每筆原 AUIPC/ADDI、register及numeric target已對回 BIN與實際 ELF section bytes。

`materialized-only`描述這份基線的 relocation 用途，不表示data或原始函式型別。ROM slot數值沿用 caller保留的40000 base；未知callee的ABI／register preservation／全域副作用未在此證明。

| 地址 | 取址site | 基本塊內consumer與用途 | 直接讀取視窗 |
|---|---|---|---|
| `901A` | `909A` | a0傳入90A2的間接call；target由9096讀128(s0)，數值slot40080；返回低8存gp+166。 | unknown |
| `9F74` | `A356` | a0傳入A360的direct tail9124；附近a1=0,a3=0，未直接解參照。 | unknown |
| `B0D0` | `B128` | a0傳入B130間接call，target由B124讀128(s1)，slot40080；返回低8存0(s0)。 | unknown |
| `10630` | `107AA` | a0傳入107B4 direct tail9124；附近a1=1,a2=20,a3=0。 | unknown |
| `107C0` | `1073E` | a0傳入10748 direct tail90B0，未直接解參照。 | unknown |
| `11442` | `12632` | a0傳入1263A間接call，target由1262E讀128(s0)，slot40080；返回低8存0(s1)。 | unknown |
| `119C8` | `12546` | a0傳入1254E間接call；保留caller中target來自slot40080，返回低8存0(s2)。 | unknown |
| `1333C` | `13640` | a0傳入13652 direct call9124；附近a1=0,a2=300,a3=0。 | unknown |
| `17476` | `1760C` | a0傳入17614間接call，target由17608讀128(s0)，slot40080；返回低8存0(s1)。 | unknown |
| `174EE` | `17644` | a5寫到sp+16；17658令a0=sp，1765A經452(s0)／slot401C4間接call。沒有在本地透過此值call。 | unknown |
| `176A0` | `17686`,`17BA2` | a0分別傳入1768E direct call90B0、17BB0 direct call9124；後者附近a1=0,a2=100,a3=0。 | unknown |
| `191C6` | `19BBA` | a5寫sp+0，19BCA令a0=sp，19BCC經116(s0)／slot40074間接call；另有新scope六條直接JAL，見下。 | unknown |
| `1979A` | `19A76` | a4寫sp+72；後續caller傳包含此欄位的sp+16給ROM400A4，但跨外部callee的欄位保存不在此證明。 | unknown |
| `197BE` | `19A80` | a4寫sp+76；後續enclosing stack record傳參，同上述保存限制。 | unknown |
| `197F0` | `19A92` | a5寫sp+60；後續enclosing stack record傳參，同上述保存限制。 | unknown |
| `1995C` | `19B26` | a0傳入19B2E經slot40080間接call；返回低8存gp+388，callback ABI仍未知。 | unknown |
| `19DE0` | `887A` | a2傳入8884間接call，target由8876讀420(a5)，slot401A4；附近a1=0。 | unknown |
| `19DEC` | `8DB4`,`8EE8` | a2傳入8DC2／8EF6經slot40174間接call；a0=774,a1=13。13不獨自證長度。 | unknown |
| `19DFC` | `8FBC` | a3傳入8FCC經slot40130間接call；a0=gp,a1=4,a2=16，尚無provider ABI證據。 | unknown |
| `1A680` | `12B46` | unsigned guard後scale4、LW、add-base、JR；七個相對control entries。 | 28B |
| `1A69C` | `131AA` | a1傳入131B4經76(s1)／slot4004C間接call；a2=4,a0為loaded pointer+12，4B extent仍未知。 | unknown |
| `1A6B8` | `14D40` | unsigned guard後scale4、LW、add-base、JR；七個相對control entries。 | 28B |
| `1AAE8` | `1783A` | 17844直接LW(base+4*i)，i先由gp+370的LBU取得；首次load先於mod7。沿用writer conditional proof，未證lifetime<=6。 | unknown |
| `1AB1C` | `199FC` | a1傳入19A04經slot4003C間接call，a0=word40034,a2=21；label不證extent／SKU。 | unknown |

每址是否落在已捕獲storage、原檔剩餘bytes、實際symbol metadata、所有基本塊raw context均在 [review.json](review.json)。沒有用似code前綴推定入口或完整物件。

## 兩個有限 read／computed-control 視窗

`12B40: 9947`為`C.LI a5,6`；`12B42: 63ec8702`為unsigned `BLTU a5,s0,12B7A`。fallthrough建立u32(s0)=0..6。`12B46/12B4A`建立a4=1A680；`12B4E`把s0左移2，`12B50`加a4，`12B52`以LW讀word，`12B54`把a4加到loaded a5，`12B56 C.JR a5`。guard之後至JR沒有外部call，index只按上述明示指令轉換。

`14D3A: 9947`同樣給6；`14D3C: 63efa774`為unsigned `BLTU a5,a0,1549A`。fallthrough建立u32(a0)=0..6。`14D40/14D44`建立a4=1A6B8；`14D48/14D4A/14D4C/14D4E/14D50`對a0做同樣scale4、LW、add-base與JR。

RV32 LW取得32-bit word，實際target為`(table_base + raw_u32_entry) mod 2^32`，JR清bit0。原七筆target均已為偶數。JSON的signed值只是two's-complement位移的另一種印法，不宣告原C陣列型別。各28B只代表這個caller已證的讀取聯集，不是原完整object extent。

| index | 1A680 raw word → target | 1A6B8 raw word → target |
|---:|---|---|
| 0 | FFFF84D8 → 12B58 | FFFFA69A → 14D52 |
| 1 | FFFF8502 → 12B82 | FFFFA6A6 → 14D5E |
| 2 | FFFF8528 → 12BA8 | FFFFAD02 → 153BA |
| 3 | FFFF8528 → 12BA8 | FFFFAD22 → 153DA |
| 4 | FFFF852E → 12BAE | FFFFAD42 → 153FA |
| 5 | FFFF8542 → 12BC2 | FFFFAD82 → 1543A |
| 6 | FFFF8514 → 12B94 | FFFFADC2 → 1547A |

原bytes：

```text
1A680: d884ffff0285ffff2885ffff2885ffff2e85ffff4285ffff1485ffff
1A6B8: 9aa6ffffa6a6ffff02adffff22adffff42adffff82adffffc2adffff
```

已逐target核對原始首指令寬度、bytes、r2解碼與舊artifact的storage／instruction boundary。未捕獲的case target由這次computed edge建立新的entry證據，不宣稱已完整走訪handler。特別是12B24的舊bounded span到12B82，只是當時已走訪範圍；不能用它截掉12BA8／12BC2等新target。完整hole／capture關係及raw首指令在JSON。

這些entry保留`target - table_base`語意。未來若搬移table或code，必須處理每筆相對值／語意relocation；本報告沒有把raw位移當作任意位置都有效的無reloc常數，也未產生native carrier。

## 191C6 的新用途與範圍

eb46b基線中它僅有`19BBA`取址／stack record用途；新direct-closure root1929A另有`19382/1938A/1949A/194A0/195D6/195DC`六條`JAL ra,191C6`，本報告自行從原word解碼displacement，沒有把舊materialized身份改寫成puredata。新producer後續可另提供191C6本體；新37-root整合的provider與artifact驗證屬其他審閱，不能混成eb46b已提供的內容。

[hostchecker.py](hostchecker.py)以靜態ELF／raw field核對24 UND、26引用、兩個有限domain與target邊界。它拒絕兩表各3個越界index，以及unsigned guard改signed、table target落入已證32-bit首指令中間、上界6改7三種raw mutation；mutation走同一proof核心而不只靠source hash拒絕。沒有CPU stepper或執行原RV32。

```powershell
python .\hostchecker.py <original.bin> <extension-eb46b3d5c531432a8406c2a844792041> <code-continuation-integration.json>
```

否定結論只限列明的eb46b code instruction boundaries或raw context，不涵蓋所有image引用、別名、ROM或任意外部跳入。兩個table的guard-fallthrough domain不證外部異常entry／mutable table／MMIO／fault／實機接受。1AAE8仍保留首次index與writer的未閉合條件，其他ROM參數、stored value與callback ABI均未知。未動native、experiment、D、publication或舊sealed scope；未聯網、執行／模擬目標或操作硬體。
