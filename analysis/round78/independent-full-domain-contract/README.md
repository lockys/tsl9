# R78 five lookup raw-domain contract

本提案只使用已保留 R77 native source／ELF metadata／layout、已封存的來源身分與 reset source-range metadata。沒有選取新的原 BIN／canonical／payload／identity／ROM／BOOT 內容，沒有編譯、重跑 producer、執行／模擬 target、網路或硬體。五個symbol在實際 memory ELF仍為UND，各只有一個current HI23引用，後接一個own-anchor LO24；`proposal.json` 列完整引用及consumer body／來源行號。

**三個 current explicit-load views 有不依賴小狀態不變量的有限整數域；另外兩項不能據此供應。** 這不是原物件allocation證明，也不界定未知ROM／外部provider任意讀取。

| Symbol／原base | 已保留來源與first-read前公式 | 完整raw直接讀域 |
|---|---|---|
| `__tsl9_opaque_address_1a18c` | HI104D0；row由byte非零判斷成0／17；104EC先LBU(row)，104F4 fresh GP328 LBU，再104FA LBU(row+index+1) | byte offsets0..273，**274B**，`[1A18C,1A29E)` |
| `__tsl9_opaque_address_1a7c8` | HIA074；A06C fresh GP184 LBU，A070乘2，A07E LHU | 256個halfwords／512B，`[1A7C8,1A9C8)` |
| `__tsl9_rf_queue_lookup`／1A76C | HI1760E；17606 fresh GP370 LBU，1760A乘4，17618 LW | 256個words／1024B，`[1A76C,1AB6C)` |
| `__tsl9_opaque_address_19d10` | HICDAC；fresh state byte乘16＋record low-counter增1後`&15`；CDB8 LBU | offsets0..4095／4096B，`[19D10,1AD10)`；來源不足**272B** |
| `__tsl9_ble_event_ro_1a2d0` | HI11EB8；11EC8 fresh GP332..335 byte，pointer=`base+6*(2*i+counter)`；11EE0 JALR使用raw a2=6 | 原碼只證pointer運算，**未知真正讀取寬度／units／retention**，不能把6當byte count |

前兩個乘／shift的輸入都是LBU的0..255，A18C row只可能0或17，全部運算無32-bit overflow。halfword／word的base與步距保持2／4對齊。整數checker枚舉512個A18C組合、256個halfword／word index，沒有執行RV32。RF的1762E signed REM7與A18C的10504 mask發生在read之後，均未拿來縮小first-read範圍。

三個有效view在artifact `[8000,1AC00)` 內；halfword512B完全包含於RF1024B。因此物理source-byte聯集為兩個disjoint intervals：`[1A18C,1A29E)`274B＋`[1A76C,1AB6C)`1024B，**合計1298B**。現有RO3455B中的15個groups與它們重疊180B（前段119B、RF段61B），只按RO計尚需1118B。另既有opaque initializer的numeric LMA `[1A7E0,1A868)`136B完全位於RF段內，與前述180B互不重疊；將此role也計入，真正未被既有role覆蓋的是**982B**。本審查未讀initializer內容。

後續若准入這三view，必須保存既有symbols的type／size／original VA／bytes，讓同一個source byte只配置一次。不能把較大的RF carrier與既有initializer固定output section無條件重疊，也不能僅增加數個相互覆蓋的RO allocation。initializer的source／copy角色與既有view必須明確共用並另外驗證。這裡只提供interval契約，沒有改linker／C source、binding或產品，也沒有進行marker screen／payload capture；這些仍需後續明示scope。

D10不能以raw域重建完整provider：來源可覆蓋3824B，第一個來源外row為239（offset3824對1AC00），row255／record4=14時在CDB8會要求1AD0F，最後end為1AD10。可滿足此靜態路徑的metadata條件是enable=1、phase=255、countdown=2；CDDA只把`a4&7`寫入a3，沒有截小a4。65536個row／record4整數組合的offset聯集確為4096B。這不證明硬體上的實際可達性或physical fault；只是不能從本artifact提供缺少的272B，不能補零、假bytes、移動mask或改原比較來消除缺口。

1A2D0的首個ROM invocation前，i=0，counter為fresh byte，所以pointer offsets只能為0..1530、stride6；沒有已證的callee讀取長度。後續i0..3還以ROM保存s4／s5／s7／s8／s9／s10為前提，不能用標準callee-saved習慣當resident-ROM證據。只有在額外假設「loop registers保持＋raw6代表6bytes」時，pointer starts的聯集0..1566才推出1572B hypothetical span `[1A2D0,1A8F4)`；這不是准入或binding提案。11ED8每次fresh載入ROM4003C function pointer；11EE0後11EE8另讀counter，再increment／store／clear，不能把後置狀態當first-read invariant。pointer經a1傳入ROM，ownership／retention與ABI仍未知。

Pointer lifetime亦有界核對：A18C的a4在104FA被loaded byte覆寫；A7C8的a5在A07E被LHU覆寫、offset a4在A082重設；RF的a3在17618被LW覆寫、offset a2在1761A重設，a3在17632已縮成upper16再到ROM40058 invocation。這些direct source pointers沒有因此沿原register向後逃逸，但data-derived欄位會送入原record／ROM路徑，不能推論外部provider只讀此有限window。D10的a4 pointer保留到CDC0 tail→12864→8214，821A在舊a4任何使用前將它覆寫；一般memory-validity／noninterference與異步／外部行為仍保留。1A2D0是真正pointer-argument escape，不能套用前述無逃逸結論。

`analyze.py` 可重現ELF引用／LO anchors、retained-source指令guards、整數聯集、source coverage與重疊分類；不讀新的data。來源artifact76800B／固定SHA32639d…的身分來自已封存metadata，沒有重讀原BIN。`proposal.json` 保存精確PC／source lines、公式、反例、全部intervals與guards。SCOPE只綁本輪初始**2373B** append-only prefix，SHA `f227897d4b97fb35508bb78d5692c3dfcfb26c13d4cc37d608dfaf08a6b3f7a2`；後續准入不回填為本提案當時的授權。`final-audit.json` 列其餘三檔bytes／SHA，自己不自我hash；四檔封存後停止修改，`target_ready=false`。
