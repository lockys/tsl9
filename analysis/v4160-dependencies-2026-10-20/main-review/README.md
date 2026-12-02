# ID2966 main 入口與一層啟動 CFG 證據

**下一個可增加的真實本體：`0x9008..0x901A` 的 18B main wrapper。** 八條原始指令、兩個直接 callee；沒有本地條件分支、直接 data／MMIO 引用或不可判斷的指令邊界。本報告只提供原始證據，沒有生成 main 元件。

固定來源為 `exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76800B，SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。Raw image 以既有 vector/reset 證據的 `0x8000` 地址模型解讀；r2 的 `-m` 本身不是實體載入位址證明。

## main 的精確邊界與完整本地 CFG

main file offset `0x1008..0x101A`，原 bytes：`411106c69124eff02f97b240014541018280`。SHA256 `87dd87b4471d5281a6185185b66e454ac79136553f837e3c9a3c2abdfb85ead5`。

| VA | offset | bytes | 指令／控制流 |
|---|---|---|---|
| `0x9008` | `0x0` | `4111` | `addi sp, sp, -16` |
| `0x900A` | `0x2` | `06c6` | `sw ra, 12(sp)` |
| `0x900C` | `0x4` | `9124` | `jal 0x9250` |
| `0x900E` | `0x6` | `eff02f97` | `jal ra, 0x8180` |
| `0x9012` | `0xA` | `b240` | `lw ra, 12(sp)` |
| `0x9014` | `0xC` | `0145` | `li a0, 0` |
| `0x9016` | `0xE` | `4101` | `addi sp, sp, 16` |
| `0x9018` | `0x10` | `8280` | `ret` |

```mermaid
flowchart TD
  E[9008: SP減16，保存entry時ra] --> C1[900C: C.JAL 9250]
  C1 -->|callee若返回| C2[900E: JAL 8180]
  C2 -->|callee若返回| R[9012: 還原entry時ra，a0=0，SP加16，RET]
  C2 -.-> L[8180本地CFG：無RET的重複迴圈]
```

保留兩個 call-return continuation，沒有因第二 callee 的已見 loop 就刪掉 main 的 epilogue。main 本地 CFG 沒有抵達 `0x901A` 以後的分支，`0x9018` RET 無 fallthrough；後面新 prologue 開始的 `0x901A` callback-table 函式不屬於 main。這不是把某次 550B 反組譯視窗當整個 main。

| Native relocation offset | 角色 | target |
|---|---|---|
| `0x4` | R_RISCV_RVC_JUMP (45)，原編碼為 C.JAL，保留 ra link 語意 | `0x9250` |
| `0x6` | R_RISCV_JAL (17)，原 rd=ra | `0x8180` |

獨立 main 元件的外部 code 義務應有兩項，而非把這兩個 target 數字填作 provider。原整合九個 UND 若只用這個真本體替換 main，會因新增兩個 callee 而變成十個局部 UND；不應為降低數量合成它們。沒有額外直接資料 provider。

## reset → main 的 resident-ROM handoff 限制

| source PC | raw bytes | 原始數值事實 |
|---|---|---|
| `0x18724/0x18728` | `9712ffff9382428e` | AUIPC/ADDI 得 main address `0x9008` |
| `0x1872C` | `73901234` | 將該值寫入 CSR `mepc` |
| `0x18730` | `6f70120d` | JAL x0 到 `0x40000`，不建立新的 ra |

這保留已觀察 reset／ROM 引用，不證明 ROM 本體、mret／handoff 行為或 main entry 的 ra 值。main 若走到 RET，是回到 entry 時保存的 ra；不能套用 host 的 main-return ABI。

## 第一個 callee：`0x9250` 的連續呼叫視窗

`0x9250..0x9290` 共 64B；SHA256 `9c9a241ad1ffb34eab4267c3368c9b5cbd459e1d9f111621eb4716087f8cf60b`。14 個直接 call 按下表順序出現；只有 callee 正常返回才會繼續下一項。稱為「初始化鏈」只是因它在 main 的持續 loop 之前被呼叫的順序推論，個別函式角色未經本輪證實。

| source PC | raw bytes | direct target |
|---|---|---|
| `0x9254` | `eff0005e` | `0x18834` |
| `0x9258` | `ef00a07e` | `0x9A42` |
| `0x925C` | `ef00014e` | `0x1973C` |
| `0x9260` | `ef00d04e` | `0x9F4C` |
| `0x9264` | `ef90f075` | `0x131C2` |
| `0x9268` | `0531` | `0x8E88` |
| `0x926A` | `ef00500e` | `0x9B4E` |
| `0x926E` | `ed25` | `0x9958` |
| `0x9270` | `ef00304a` | `0x9F12` |
| `0x9274` | `ef90f031` | `0x12D92` |
| `0x9278` | `efb03021` | `0x14C8A` |
| `0x927C` | `efc0a022` | `0x154A6` |
| `0x9280` | `efd0105c` | `0x17040` |
| `0x9284` | `efe0e011` | `0x173A2` |
| `0x928C` | `6fe0b016` | `0x17BF6`（JAL x0 tail transfer） |

末尾在還原 ra／SP 後 tail-jump `0x17BF6`，沒有落入 `0x9290`。因此 64B 是完整的連續 call-chain 視窗，不是已閉合 `0x9250` 全部跨地址函式語意；遠端 tail 目的本體與其 return／data 義務仍需另追。此視窗本身沒有直接 data／MMIO 引用；不等於其 callees 沒有。

## 第二個 callee：`0x8180` 的閉合本地 loop

`0x8180..0x81AA` 共 42B，15 指令；SHA256 `c440bafcc9fdbe370d24fbcd3bd0c67e8162ceaa776a64ea6f34f1d509b6f72f`。保存 ra/s0/s1/s2 並配置 16B stack 後設 s0=`0xAAAA`、s1=`0x40003000`、s2=`0x20000000`；`0x8198..0x81A8` 重複下列順序：

| source PC | raw bytes | 行為／義務 |
|---|---|---|
| `0x8198` | `83270900` | 讀取 `*(uint32_t*)0x20000000` 的 runtime pointer |
| `0x819C` | `8297` | C.JALR a5；pointer value／目標／ABI未知 |
| `0x819E` | `efe05066` | direct call `0x17002` |
| `0x81A2` | `efa0702b` | direct call `0x12C58` |
| `0x81A6` | `80c0` | 4B store：`0xAAAA` 寫到 `0x40003000` |
| `0x81A8` | `c5bf` | C.J 到 `0x8198` |

沒有 RET／直接離開 loop 的路徑。若三個 call 都返回，就反覆執行上述序列；未知 callee 的不返回、非標準返回、外部非同步行為不在這份本地 CFG 證明範圍內。`0x81AA` 的 GP-load／RET 不由 loop fallthrough 抵達，不能為了找到 first RET 把它併入。

MMIO 寫入只命名數值位址與值，不猜測外設身分、watchdog／scheduler／BLE角色或物理效應。RAM0 slot 不在既有 `0x20004000` carrier 範圍，不能視為已提供真資料；此層增加一處新的動態 call，不會解決上一輪四個動態 pointer 義務。

## 可重做證據與停止界限

`inspect-main.py` 以固定 hash 原 BIN 呼叫離線 r2 `pDj`，另外依原 bits 決定每條 2／4B width，獨立解 direct call/jump immediate、return register及精確邊界；三份 `*-r2.json`、`review.json` 保存 instruction partition、source PC、bytes、CFG edges 與 replay 命令。僅靜態工具被執行，沒有 r2 ESIL／模擬或 RV32執行。

本輪停止於 main 完整本地 CFG 加兩個直接 callee 的一層視窗與明示依賴；沒有把 14 個初始化 callee、遠端 tail17BF6、17002／12C58 或 ROM／動態 targets 宣稱閉合。RAM0/4/8、原四個動態 pointer、initializer raw pointers、IRQ ABI、實體 MCU／RAM／stack／MMIO、BOOT/root、完整映像及 OTA 仍未知。

`review.json` SHA256：`75cedc57669ee398bd3c583a0e02662b3504d347bd31960422f6870c25bac6d5`。
