# V4.1.60：0x18e90 无 asm C 候选的原址编译实验

## 范围与历史

本实验选取固定 BIN 的完整 leaf `[0x18e90,0x18e98)`；[`v4160-18e90-direct-c`](../v4160-18e90-direct-c/README.md) 的候选只有静态检查。本实验首次针对 **这里的 `leaf.c` 无 asm C 候选和以下所测 flags** 重播真实 RV32 ET_REL 与原址 ET_EXEC；不是声称本研究首次出现 C 编译或原址链接。

此前已有 `experiments/tsl9-v4160-flash-entry-order/src/flash_native.c` 的 C + inline asm 宏成果：[`native-c.json`](../../analysis/v4160-flash-entry-order-2026-10-22/implementation/receipts/native-c.json) 记录 mode `c` 的原址 component link，其中 `status` 在 `0x18e90` 为 8 字节且与原始 bytes 相同。那不是本实验的无 asm 候选；component link 也不等于完整固件。这里不修改正式源码或已发布文件。

构建链角色须区分：flash-image 的 [`source-manifest.json`](../tsl9-v4160-flash-image-integration/source-manifest.json) 将原配置 `.text.tsl9v4160.direct_closure_18e90` 的 producer 记录为 [`direct_closure_native.c`](../tsl9-v4160-startup/src/direct_closure_native.c)，global alias 为 `__tsl9v4160_call_18e90`；替代的 `new_C_symbol` 是来自 [`flash_native.c`](../tsl9-v4160-flash-entry-order/src/flash_native.c) C/asm 宏实现的 `tsl9_flash_status_18e90`，manifest 同时记录该来源及 hash。这里的 producer 是该重建构建链的来源记录，不是对原始固件源码 owner 的证明，原始 owner 仍未知。

本实验 pin 的 [`src/native/receive/ota_runtime.c`](../../src/native/receive/ota_runtime.c) 属于另一份地址模型；脚本只固定其 hash，并不编译或链接它，也不能据此认定上述 flash-image 或正式 build 的 owner。本实验 map 仅验证隔离链接的 `leaf.o` 拥有 `.leaf`，不校验原映像、正式 build 的 owner，也未检查其他候选与它的互斥或冲突。若要整合或发布，须针对目标构建链核对 layout、最终 map 的 section／符号及唯一 owner、替换实现的互斥和 relocation 引用与解析，并核对最终映像；隔离实验不能替代这些检查。

## 编译结果

共用 `--target=riscv32-unknown-elf -std=c11 -pedantic-errors -march=rv32imac_zicsr -mabi=ilp32 -ffreestanding -fno-stack-protector -fno-pic`，分别测 `-Oz` 和 `-O1`。下表两种优化得到同样结果，列出各自独立读取的完整 section bytes：

| 额外 flags | ET_REL `.leaf` | 原址链接 `.leaf` | BIN `[0x18e90,0x18e98)` | 匹配 |
|---|---|---|---|---|
| 无 | `b7250240c8c58280` | `b7250240c8c58280` | `b7270240c8c78280` | 否 |
| `-ffixed-x11` | `3726024048c68280` | `3726024048c68280` | 同上 | 否 |
| `-ffixed-x11 -ffixed-x12 -ffixed-x13 -ffixed-x14` | `b7270240c8c78280` | `b7270240c8c78280` | 同上 | **是** |

`rasm2` 解码：BIN 和四寄存器固定 variant 为 `lui a5,0x40022; sw a0,12(a5); ret`；无额外 flags 使用 a1，单固定 x11 则使用 a2。四寄存器版本是独立的**实验性编译配置**，不是正式 profile 或已发现的固件 ABI；这里的匹配仅是隔离 leaf 的 8 字节，不能推及其他函数、完整镜像或部署。无额外 flags 的 blocker 是地址临时寄存器 a1 而非 a5；不因此推断其他无 asm 写法或配置不能匹配。

ET_REL 与 ET_EXEC 都检查无非空 relocation section，真实原址链接使用 `--no-relax`，而不是假定对象 bytes 等于链接结果。`leaf.c` 的函数体是 C11 表达式，无 asm、opcode 或人工字节；section/used/noinline 是 Clang 扩充，`uint32_t` 返回签名仅为模型。

## 0x9c2c / 0x18ec4 的静态边界

BIN 长 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，假设线性映射 base `0x8000`，leaf offset `0x10e90`。脚本固定并解码完整 caller `[0x9c0a,0x9c4a)` 和 erase `[0x18ec4,0x18ef2)` 窗口；独立计算 `jal ra`：`0x9c26 → 0x18e90`、`0x9c2c → 0x18ec4`。关键静态指令：

- `0x9c14` 保存原始 a1 到 `12(sp)`，`0x9c22` 装入 a0=49，`0x9c26` 调用 leaf；`0x9c2a` 将 s1 复制到 a0，`0x9c2c` 调用 erase。
- erase 的 `0x18ec4` 是 `lui a5,0x40022`，先重建 a5；其完整窗口只使用 a0、a3、a4、a5，不读取或写入 a1，poll 回边 `0x18ee4 → 0x18ee0`，`0x18ef0` 返回。
- 正常返回 caller 后，`0x9c30` 从 `12(sp)` 重载 a1，再于 `0x9c34` 调用下一函数。

因此，**仅在正常入口、leaf 和 erase 正常返回、无中断、无 fault、栈内容及相关内存没有外部干扰等条件下**，上述调用链中的 erase 不会消费 baseline leaf 留下的不同 a1，caller 后续又重载 a1；erase 入口也覆盖此前不同的 a5。这排除该路径上这一特定 a1 传递影响，而非证明完整动态等价。其他 caller、异常入口、异步观察、fault 前缀、自定义契约和可达性仍未知；标准 RV32 ILP32 将这些寄存器列为 caller-saved，不能单凭标准 ABI 假设真实固件遵守它。

正常指令执行时，BIN 和 baseline 序列均向数值地址 `0x4002200c` 写入 a0 的 32 位值并保留 a0，但 baseline 改写 a1 而非 a5；单固定 x11 还改写 a2。整数转指针依赖实现，还需要适当对齐、有效可访问的 32 位 volatile 对象及相关实现/硬件约定，否则 C 行为不成立或可能 fault。volatile 不保证总线事务、原子性、同步或时序。本实验未验证动态等价、原始 C、硬件效果或总镜像可替换性。

## 可重播验证

从仓库根目录，用本机 Python（`-O` 指 Python 优化，不是候选的 `-O1`）：

```text
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-next-c-leaf-native/verify.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O experiments/v4160-next-c-leaf-native/verify.py
```

两次 exit 0；`checks_passed:true` 表示验证及负控成功，不表示每个配置都匹配。各配置的 `match`、完整命令、版本、hash、bytes 与负控见 `results.txt`、`results-opt.txt`。脚本固定 BIN、正式 `src/native/receive/ota_runtime.c`、旧直接候选、本实验源及 NDK Clang/LLD/readelf 18.0.2、indexed rasm2 6.2.4 的 SHA-256，前后复读并打印 verifier hash；hash 只标识本机文件，不认证来源。

对每个配置，检查真实 ELF32 little-endian RISC-V ET_REL/ET_EXEC 身份、flags、唯一 allocated leaf、section 边界、无非空 relocation section、`leaf` 符号、链接 map owner 与原址唯一 RX 映射，并分别比较 ET_REL 和链接结果与固定预期、BIN；重编译并原址链接将写入地址改为 `0x40022008` 的 C 负控，对候选和 BIN 均拒绝。另有真实链接 ELF 内容突变、截断、错误地址，以及 caller/erase 窗口突变与错误调用目标负控。检查使用显式异常，不依赖 `assert`。

ELF parser 面向本机工具输出，并非通用对抗性验证器；不验证全部物理重叠或完整 image。临时对象仅在本目录创建并自动删除；工具调用设置隔离临时路径与 30 秒 timeout，Windows timeout 不保证清除子进程；假定工具、依赖和文件系统未遭并行篡改。本实验没有网络、安装、Git、目标执行、模拟或硬件访问。
