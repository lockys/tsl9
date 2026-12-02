# R67：18CAA identity-reader 的 bounded code契約

新批准的完整範圍恰為 **`18CAA..18CDC`，50B／14指令**。單一fresh r2、canonical、parent capture與原始code slice逐項相符；CFG為14節點／13 sequential edges，唯一出口為 `RET18CDA`。沒有call、conditional、stack、AUIPC／PC pair或檢查邏輯。

這是原code的讀寫語義核對，**沒有讀取任何實際識別值、資料來源位置、ROM／secret／version內容或下一函式**，沒有target execution／emulation／compile／hardware／network，也沒有替代identity、provider stub或bypass。完整機器證據在 [static-evidence.json](static-evidence.json)，契約在 [contract.json](contract.json)。

## 兩次32-bit load與六次byte stores

`18CAA` 以LUI令a4=`1FFFF000`。下列記憶體地址只是指令內的numeric operands，**不是本輪讀出的內容或硬體型號證明**。設兩次執行時讀值分別為未知X、Y：

1. `18CAE` 以 **LW32／4 bytes** 讀來源 `1FFFF7E8` 到a5。
2. `18CB6/18CBA/18CC4/18CC8` 依序SB到a0+0／1／2／3，值為X的低至高四個byte。
3. **前四次stores完成後**，`18CCC` 才以LW32／4 bytes讀 `1FFFF7EC`。
4. `18CD0/18CD6` 依序SB到a0+4／5，值為Y的低兩個byte。

不可把它改成預先讀兩個word、一次64-bit load、第二次LH16、memcpy或調換stores。即使六個輸出bytes看似相同，原存取寬度／次序、來源與destination可能alias的效果、以及incidental register都不同。沒有假設硬體來源可寫或不可寫，也沒有實際測試這些位置。

正常完成時，a0仍是原destination pointer；a3=`X>>16`（**完整16 bits**），a4=`1FFFF000`，a5=`Y>>8`（**完整24 bits**）。最後a5不是僅有輸出byte的8-bit值。RA／SP／GP及a1/a2/a6/a7、s0..s11、t0..t6不改。這些是原register effects，不是對一般C caller的完整SDK ABI承諾。

a0必須能承受原六次byte writes；原函式沒有null／bounds／alignment guard，也沒有將a0保存至全域或傳到其他callee。此範圍沒有身分／授權驗證，但不能因此推導或修改下游checks；本輪不讀、不繞過、不製造成功結果。

## C11／C++17：exact basic-asm carrier

可採RV32-only、naked、stable C linkage的basic assembly body。以下是**待父方實作／原生編譯核驗的契約範例**，本輪沒有編譯或執行它。`void(void)`是raw entry-register carrier，entry a0依原caller安排，並非可讓普通C caller省略destination的安全SDK：

```c
#if !defined(__riscv) || __riscv_xlen != 32
#error RV32 only; no host identity substitute
#endif
#ifdef __cplusplus
extern "C" {
#endif
__attribute__((naked, used,
               section(".text.tsl9_runtime_unported_18caa")))
void tsl9_runtime_unported_18caa(void) {
  __asm__ volatile(
    ".option push\n.option norelax\n.option rvc\n"
    "lui a4,0x1ffff\n"
    "lw a5,2024(a4)\n"
    "srli a3,a5,8\n"
    "sb a5,0(a0)\n"
    "sb a3,1(a0)\n"
    "srli a3,a5,16\n"
    "srli a5,a5,24\n"
    "sb a3,2(a0)\n"
    "sb a5,3(a0)\n"
    "lw a5,2028(a4)\n"
    "sb a5,4(a0)\n"
    "srli a5,a5,8\n"
    "sb a5,5(a0)\n"
    "ret\n.option pop\n");
}
#ifdef __cplusplus
}
#endif
```

不加入C locals、formal parameter操作、C return、普通prologue／epilogue、provider callback、替代值或新checks。RVC必須保持兩個a5原地SRLI及RET的2B形式；其餘原指令寬度也須逐byte核驗。未來native unit應實測50B／14ops、一個public FUNC、0reloc／0UND、沒有allocated writable data；2-byte alignment與section placement也要在R66式layout auditor中核對。這些是**未執行的預期**，不是本輪build結果。

即使該葉函式未來能關閉一個UND，其硬編碼source-memory provider／實體存取與下游驗證仍未因此獲證；沒有可燒錄BIN或裝置成功聲明。

## 來源與範圍保護

[audit_static.py](audit_static.py) 只從original carrier讀取／hash准入的50B，scope digest為 `5ea71cc5060b528919272111556388a084fe65e49474efa62683825e4df2eedf`。本輪**未重新hash整個original BIN**；carrier全檔身分只引用parent retained metadata。它將50B code建成own temporary carrier，以virtual base18CAA供唯一r2 pass，立即移除temporary file，讓decoder不必接觸其他original bytes。canonical metadata身分與工具／source guards分開記錄；沒有讀資料來源內容。

進度訊息曾把單次讀取誤寫為「32位元組」，隨即更正為「32位元／4 bytes」。實際code／raw／producer／JSON從未有32-byte access，沒有因此變更證據或重跑producer。

基線仍為R66 live：374files／253inputs，manifest SHA256=`e3353091e572d32f8a0d13571cd3add5169e06dd465daae91c26b9299b2571c4`。只寫本包6個非build檔案，不修改產品／父stage／helper或舊封存。[final-audit.json](final-audit.json) 核對metadata guards、同一50B raw scope與所有成員後一次封存；之後停止修改。
