# R79 額外 code pointers 與19A6C有限view

四個位址 `8E12,9DFA,13D4A,13D9C` 都有可證的scheduled-callback用途，並非只因位址「看起來像code」。14個HI/LO使用中，11個把該位址作a0傳給9102；3個把13D9C作a0傳給908E取消。證據綁immutable canonical的精確selected PCs，以及已驗證R78 native metadata；沒有重做另一worker的35／36-entry CFG，也不以其可變count作oracle。

| 目標 | HI PCs | 精確consumer |
| --- | --- | --- |
| `8E12` | `9CB4,9D48,13E38,1479E,14828` | 9102；14828走`14830→14086`共享call，沒有lexical fallthrough |
| `9DFA` | `9CC8` | `9CD0→9102` |
| `13D4A` | `134B8,13528,135A8` | 9102，call前a3由s0提供 |
| `13D9C` | `13C0E,1407E` | 9102；13C18為原tail transfer |
| `13D9C` | `13F5A,13F8A,149F2` | 908E，callback identity取消key |

9102的原slot base是`2000BE08`，15個slot／stride12。它在9144或91FA把a0 word寫到slot+4，把a3（delay分支保存為s4）寫到slot+8；offset0是flag byte。8FF8 eventconsumer於901E把slot+4讀到a3、9026把slot+8讀到a0，9036直接`jalr a3`。這條store→load→indirect call局部資料流已足以證明callback角色。flag0時先清slot+4／+8再call；native callback return未用來宣稱成功，consumer形成剩餘event mask返回。

908E於90A4/90A6以slot+4和傳入a0比較，匹配時清pointer／argument並走ROM stop-task slot。這些三個site本身只是取消identity用途，13D9C另有兩個registration site，才形成完整callback用途佐證。更新或取消時，非零argument可能傳給ROM+104的候選deallocator（9192／90BC）；因此不能把a3任意猜成永遠borrowed或所有權轉移，也不能捏造C prototype。實際slot aliasing、ROM scheduler接受、event送達、callback是否真正執行與timing均未證。

R78實際native artifact的707個FUNC origin map中，四個目標都沒有entry或containing body。可提出以這四個地址為根的有限code-only CFG與必要closure，再綁真FUNC。不能把raw原PC常數塞入provider，或把先前host model當原機body。此包不讀這四個目標body、不自行選函式尾端、不重複另一worker的code proposal。

## 19A6C

15358/1535C把`19A6C`形成a1；15356給a2=12，15360給a0=current sp+4，15362呼叫已重建的原19944 copy helper。15336配置32B stack frame，目的地是frame bytes4..15，saved ra位於28..31；兩條counter分支都join15356，copy後15368以sp+4呼叫12864。這是實際native copy operand證據，不依賴ROM memcpy ABI；資料內容／用途／source object type仍未知。

可提出有前提的12B view **`[19A6C,19A78)`**，恰好到既有19A78 descriptor起點，沒有選取payload或把鄰近地址當object extent。前提是有效stack frame、目的span不wrap，且aligned fastpath的dst至少20；正常已映射stack符合該數值條件仍須由實際runtime前提建立，不能由未知stack gap自行推定。

原19944保留raw32計算 `(end&~3)-32`（1998C），在19990判斷是否略過36B批次。對4-aligned source與有效、不wrap、dst>=20的aligned目的地，該值為dst-20且<=dst，因此走三個word／12B的小copy；若source/destination alignment不同則是byte路徑。若任意raw dst為0/4/8/12/16，減32會underflow且該判斷不成立，不能宣稱任意raw SP也只讀12B。這是靜態整數反例，沒有執行或模擬copy loop。physical stack有效性、原copy之任意overlap／wrap行為及後續12864的payload意義不在本輪已證範圍。

`contract.json`保留每個HI／sink／role、scheduler局部witness及條件view；`evidence.json`只保存selected canonical code rows、native metadata與整數條件。沒有新原BIN、19A6C data、ROM、BOOT、identity或secret內容讀取，沒有工具安裝／compiler／r2／target／network／hardware操作，沒有產品或舊seal改動。`target_ready=false`，callback invocation／ROM callability／BOOT／IRQ／stack／OTA仍未證。六檔封存後停止修改，`audit.py --verify`僅回讀hash。
