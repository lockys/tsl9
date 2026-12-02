# LLE邊界與原始IRQ呼叫契約

固定Runtime SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc，VA=fileOffset+8000。LLE明確入口8490的bytes1971為C.ADDI16SP -128；canonical848E開始的illegal record跨過8490，不能把該線性切割當成入口解碼。fresh r2在8490重同步可完整覆蓋64指令／134B，8492開始63條與canonical交叉相符。BB18492的4指令／12B也一致。canonical檔保持原SHA，這不是全映像重新分析或全部錯誤已修復的宣稱。

BB原C.JALR a5的raw encoding隱含rd=ra；r2 ESIL在此顯示錯誤link register，不能據此改變新程式。主C/C++輸出與raw原始body完全相同，另以ISA欄位及反組譯審查。LLE84D2使用原32-bit jalr ra,0(a0)，故新asm只在此暫關compressed encoding，其他原有壓縮格式保持。

LLE29個保存槽為ra／tp／t0..t2／s0..s1／a0..a7／s2..s11／t3..t6，sp+4起每4B至116。sp+0及120..127保持未寫。gp不在保存組內，callback保護gp與中斷間同步仍是執行前提，不能改成任意host callback。呼叫前a1=gp+384、a0=該處讀出的target，其他raw operands保持原指令效果；不由這段推定高階C prototype。

已追到初始化路徑922E呼8E82，8E82前段呼19736，1973A從RAM20000008讀pointer，再於19740寫384(gp)。這條路要求前序初始化返回，並不證實原機已執行或pointer有效。BB直接從20000004讀取。兩個entry都無nullguard與自行保存CSR的分支，新程式沒有添加會改變原行為的保護。

BB沒有普通C的software save prologue，不能以一般interrupt attribute或標準RISC-V範例推斷安全。核心／PFIC自動context、CSR模式、nested IRQ、callback是否改動gp／mepc/mstatus、ROM安裝與vector routing均仍需獨立證據。此輪只靜態核對並編譯，從未呼叫IRQ或以模擬器執行。
