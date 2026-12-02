# R72：87C4 callback獨立靜態契約

**87C4..8A3C＝632B／217指令**。capture內bytes的獨立control／memory-width／PC-immediate解碼通過；CFG217nodes／232edges，16個conditional、10個local jump、15個2B indirect call，沒有direct call，所有指令在「opaque calls正常返回」抽象下可達。共同RET在8834，RET後仍有大量可達blocks，不能在8836截斷函式。

[逐指令／控制邊／ROM load證據](static-evidence.json)與[分路徑契約](contract.json)保留具體PC。原capture的schema誤寫callbackAEEC；本包按bounds／count／digest識別87C4，保留原JSON不改。父方另存schema校準檔，本worker未讀新副本。這輪沒有讀原BIN、canonical、任何table／payload內容或fresh-r2；非control／memory的算術mnemonic仍是保留producer觀察，沒有冒稱逐一重新解所有mnemonic。

## 優先順序與完整回傳

1. 87C6／87E0將a1低16位作signed-extension；**bit15優先**，不是bit31。87F0等ROM邊界處理後回完整s0 XOR8000。
2. bit3其次，在任何task-byte gate之前，8A34使用entry raw a0、a1=0、a2=19A78，然後回完整s0 XOR8。
3. 883E的LBU GP156與**完整entry a0**比較，匹配選index0；否則LBU GP160與完整保存a0比較，匹配選index1。都不匹配回0，兩者都匹配時index0優先；不能先截a0為byte。
4. 有效slot後依bit0、bit1、bit2順序，一次只處理一個；回完整保存s0 XOR1／2／4。沒有認得的bit則回0，即使還有high bits。

frame48保存ra與s0..s9，offset4..47各4B，offset0..3未由本體初始化。s0始終保存完整a1；不是uint16 event mask。所有正常返回走共同restore，但ROM不返回或破壞saved-register約定時，此靜態契約不保證進展。

## 不能簡化的讀寫與ROM邊界

- GP156／160是LBU；slot欄位GP158＋4×index是LHU。GP136僅作傳入地址。89B0的GP42是query後的fresh LHU，不能預讀其opaque內容。
- bit0路徑先讀record兩個LHU，再呼叫8890；該回傳要求**full a0==1**。bit1中的8976則只看**a0 bit0**，raw3在兩處的結果不同。
- bit0的remaining先wrap low16再sign-extend；非正就清record+2。之後的raw返回值減3再zero-extend low16，沒有新增最小MTU guard：raw0／1／2會wrap，raw3會形成0length。原碼的SH、SB10及後續ROM邊界照序保留。
- bit1的8954 **先SW returned pointer（即使0）**，8956才判null。8946與8960兩次length LHU跨opaque call各自fresh；copy-like ROM4004C的ABI／單位／retention未知。
- 失敗路徑重新LBU byte後減一並SB，原非零測試不能取代之後的fresh load；provider若改成0，低8減法會變255。成功status路徑也在ROM400D4後重新讀cursor與length，再SH low16之和。

本體有15個indirect callsite、16個fresh函式指標loadsite（89A8可由899E或89EE載入的指標進入）。機器證據逐一列4006C／4012C／40068／4013C／400B8／40050／40128／4004C／40058／400D4／401A8／401A4的raw slot operands與load PCs。這些名稱只是數值邊界，沒有替ROM函式命名成已證的allocation／free／send，也未推定實際執行。

## 原生source／relocation義務

五組AUIPC／ADDI：8870/8874與891C/8920→2000B18C；88BA/88BE與8934/8938→2000BDF8；8A2A/8A2E→19A78。沒有external direct-call relocation；預期有5個HI23＋5個own-anchor LO24。原值BDF8只是地址point，不是新的buffer extent；19A78只准地址，不讀內容。

父方計畫沿用 `__tsl9_ble_state`、新增zero-size `__tsl9_ram_2000bdf8` point，以及保留opaque UND `__tsl9_ble_const_19a78`；這些是source計畫，**本worker未編譯或檢查新的物件**，也不宣稱UND必然下降。未來C11／C++17應保留RV32 naked basic-asm、48B frame、全部非relocated bits、local branches與raw32 status；不得新增invalid-handle／size guard或偽造成功。

retained8E82有8ED0／8F5A／8F6C三組87C4地址HI及各自LO，後續各交給opaque ROM40080邊界（8ED8／8F62／8F78）。它們應綁同一個真FUNC，但地址供應不證明callback invocation／ABI。caller另外已保留2000B18C身分，未涉及讀其資料。

baseline為實際R71：400files／264inputs、memory180UND；manifest `699cfc16fcfe0b769b7ad9b8819dbd7578010953d0fbc7af0f0d1bdbf2859854`，verification `df4f6350ac1e5769561366dd0c98e2b9dea5d903bf8671118d637df834a4e13d`。本包只有靜態查核及未執行的未來反例條件，沒有compile、target execution／emulation、網路、硬體或既有檔案寫入。[final-audit](final-audit.json)列來源與六檔hash；不把靜態可達性當BLE、OTA、物理provider或啟動成功。
