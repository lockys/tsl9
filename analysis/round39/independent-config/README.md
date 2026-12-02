# R39：四段設定wrapper與record初始化

[fresh static](static-evidence.json)核對固定Runtime／canonical／新r2：四個完整body共72條／194B，分別9D76..9D9E（40B）、9D9E..9DC0（34B）、9E2C..9E66（58B）、14A54..14A92（62B）。[契約](contract.json)分開confirmed／inference／unknown。Flash controller六個body由另一獨立問題深入審查；此處查caller與上下層邊界，[unit](unit-evidence.json)與[十物件平台](platform-evidence.json)已通過獨立C／C++編譯及ELF驗證。

## 9D76 save wrapper

先讀ROM slot4004C，配置272B frame、保存ra於SP+268。a1取原input a0，a2=8，a0=SP，在9D88 JALR opaque ROM。這只能確認raw operands，不能把8稱成bytecount或已證明的copy ABI，也沒有本地完整清零272B frame。

返回後明設a0=literal0x08077B00、a1=SP，9D94以2B C.JAL呼9B6C。a2沒有重新設定，不能把先前ROM入參8當Flash writer長度。其他register是opaque ROM留下的狀態。writer返回後只restore ra／SP並ret，不做status gate或a0轉換。272B frame不等於全部272B內容已初始化；writer實際讀取extent與效果交由peer證據。

## 9D9E load wrapper

同樣先載ROM4004C，再配置32B frame、ra存SP+28；a0=SP、a1=literal0x08077B00、a2=8，在9DB4 JALR。返回先restore ra，再LW a0=SP+0、a1=SP+4，最後restore SP／ret。

這只證明兩個raw return registers與兩次word load，不能自行宣稱uint64 prototype、八byte copy已完成或ROM覆寫extent。0x08077B00是可見operand，尚未證明實體Flash mapping／partition。

## 9E2C gate與修正順序

配置32B frame後先SB GP+177=0，再save ra。9E34以2B C.JAL呼load wrapper；依序SW a0到SP+8、LBU SP+9、SW a1到SP+12，不能任意併成另一個64-bit struct操作。

只有byte9==16且byte12==0才跳過save。其他情況依序SB16到SP+9、a0=SP+8、SB0到SP+12，再由9E5A以2B C.JAL呼save wrapper；其他六個資料bytes不在此修正。

兩路接著都在9E5C用4B JAL ra呼935C，之前沒有新argument setup。這個callee保持explicit unknown；repair path可能留下writer的raw register state，不能捏造成兩路傳同一組已知參數。不讀935C／9312／9298或身分資料鏈。

## 14A54 record初始寫入

16B frame保存s0+8／ra+12。14A5E／14A62的AUIPC／ADDI計出s0=0x2000C790，10B半開區間至0x2000C79A，原BSS範圍內。新code須HI23到`__tsl9_config_records`、LO24回指own HI，不能保留舊PC立即數。這只證明原identity coverage，沒有配置新storage或證明lifetime／alias。

ROM40048在14A6E接收a0=recordbase、a1=0、a2=10，ABI／units／fill effects仍未知。返回後本地依序SH0xFFFE到+2、SB0到+4、SB0到+5、SH0xFFFE到+6、SB0到+8、SB0到+9。不能合成不同寬度寫入；bytes0／1沒有本地post-ROM寫入，不能據此稱已清零。

最後a5=-2、restore ra／s0／SP，a0保持opaque ROM留下的狀態。原record位址是aligned，但新版symbol的alignment／配置仍是final-link義務。

## 原生整合證據

[RED](stub-red.json)在C／C++各編出十個4B MRET、十個body失敗；GREEN兩語unit各3388B、2個public definitions、2個明列UND（records與935C）、11relocs。十個body171條／456B，本scope四個194B；只遮罩必須重新連結的code／PC立即數並逐一核對actualtarget，其餘byte精確相同。

十物件C28256B、C++28376B，21 definitions／26UND／192relocs，原100函式與9個raw object SHA保留；兩個原init public caller解析到58B／62B STT_FUNC。MEPC與62個vector pointers仍通過，沒有用dummy解除缺口。剩餘16個callee及10個layout/data義務，935C仍在未知項目內。[驗證與限制](verification.md)列出hash與重現方式。

[最後live audit](final-audit.json)通過63個source guard、30個object SHA／fresh ELF及snapshot／文件連結。static／RED／unit的R38／224files／4df9…對照已封prior-product；platform實際在R39／229files／94c790cde3b0653856f0c9fa39c810b5b2a240cae1502bbf07979ed716bffda2完成，對照live current。每份producer的phase如實保留，其他source guard未放寬。

所有prototype、Flash配置、stack extent與實體ROM身份未確認。無網路／API／安裝、原BIN執行或模擬、target執行、硬體或Flash操作，未讀排除body，未處理UID／VIN。
