# RF_Tx 候選窗口：HEX 離線重解碼

來源：WCH 公開 SDK Dec2023 V1.31，官方 commit ec059e0b18046b111ee850e44f105fcd095e775c 的 wchble_rom.hex；整個 Intel HEX SHA-256 11d849ac3333535b31dae1941afd8d59fa99ad7760de5c1e64bdfcc8c0024bb5，已實際核對。使用 experiments/tsl9-resident-initial-data-prefix/audit-v1.py 的 sparse_hex 解析 HEX，直接取位址 0x64e0e 至 0x64e29（包含 0x64e28 的完整指令），未使用 carrier 作解碼輸入；取出的臨時檔以 radare2 6.2.4、RISC-V 32、映射基址 0x64e0e、pDj 28 @ 0x64e0e 離線解碼。

| 地址 | radare2 mnemonic 與操作數 | 既有 listing |
|---|---|---|
| 0x64e0e | lw a0, 32(s0) | 相同 |
| 0x64e10 | beqz s8, 0x64ee0 | 相同 |
| 0x64e14 | sb s7, 0(a0) | 相同 |
| 0x64e18 | fsd fs1, 32(a0) | qk.c.sb s1, 1(a0) |
| 0x64e1a | mv a2, s1 | 相同 |
| 0x64e1c | mv a1, s8 | 相同 |
| 0x64e1e | addi a0, a0, 2 | 相同 |
| 0x64e20 | auipc ra, 0x1ff9b | 相同 |
| 0x64e24 | jalr 1298(ra) | 相同 |
| 0x64e28 | lw a5, 32(s0) | 相同 |

既有 listing：experiments/tsl9-original-RF-tx-path/evidence-v1.json，按地址逐項比較。唯一差異 0x64e18：通用 radare2 顯示標準 RISC-V 浮點指令；listing 記錄 WCH 擴充指令。此次未使用支援 WCH 的獨立 decoder，故不把 radare2 的 fsd 當成該候選目標實際語義，也不宣稱獨立確認 qk.c.sb。兩者指令長度均為 2。其餘九項地址及顯示相同。

此為公開 SDK 參考候選，不證明設備 resident 身分或實際執行；無設備操作。
