# 1008a 静态来源契约（局部证据）

仅使用工具索引的 Python 标准库读取固定输入，不导入或执行任何输入脚本，不运行 target、编译器、硬件或外部分析工具。`probe.py` 固定完整输入 SHA-256，逐一记录前后 hash；`finally` 在分析异常时也进行后读取。两次读取不是原子快照，不能排除中间修改后恢复；hash 不证明外部真实性。

* 正式 unit 为 `src/native/receive/state_access.c:122` 的 `tsl9_state_get_1008a`；manifest 中 `state-access`/`ring-bank` 指向 origin `experiments/tsl9-state-access/src/state_access.v1.c`，两者 bytes 相同，无记录的 replacements。这里的 original 是项目记录的 origin，不声称是厂商原始源代码。
* 完整 definition LF SHA-256 为 `0cf260b85cbfe081876440ef0d7a1a8803fc16a08934c04e5952c47641042f5e`。`REGION` 标记 used、noinline、noreturn、aligned(2)；固定 a5/a0 寄存器、inline `auipc a5, 0x1fffc`、减 226、volatile uint32 读取、`KEEP` 空 asm memory clobber、inline `ret` 和 unreachable 是源码结构。原 unit 注释明确要求原 PC placement 和相邻 fallthrough，不证明普通独立 C ABI。PC-relative 标记是源码中的 AUIPC 和偏移，不证明实际链接地址或内存有效性。
* 固定 BIN 在**假设**基址 0x8000 时，`[0x1008a,0x10096)` 为 `97c7ff1f9387e7f188438280`；这里只固定窗口，不宣称本次编译或证明源码与窗口等价。
* `src/native/receive/state_events.c:562` 有直接 `R_RISCV_JAL` relocation 指向精确 symbol；前一行 `sw a0, 16(sp)`，后续区域加载栈值并左移。此局部片段本身没有调用条件，不推断更上游可达条件。`src/native/receive/ota_dispatch_146e8.inc:29` 是对不同名称 `tsl9_dispatch22_get_1008a` 的 JAL，之前有 `tsl9_dispatch22_leaf_d4e0` 调用及 mask/store；其别名绑定、调用条件和可达性未证明。这是两个固定文件内的直接文本引用，不是完整 xref/call graph。
* 未推断运行时行为、GP 有效性、内存所有权或硬件正确性；不批准 split 或集成。

## 重播

使用索引路径 `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe`，分别传 `-B` 和 `-O -B` 运行 `probe.py --self-test`。自测在内存中分别变异 offset、load 类型和 return asm，各自要求精确 source 结构检查及完整文件 pin 拒绝；绝不写回输入。两种模式自测通过且前后 inputs 相同。probe 始终输出 `passed: false`、`model_complete: false` 并退出 1；局部检查成功不代表全局证明。
