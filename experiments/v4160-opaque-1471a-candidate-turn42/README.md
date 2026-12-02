# 1471a 局部纯 C 候选

仅静态读取固定 BIN、项目 source 和本目录 candidate；不运行 target、模拟器、C 编译器或 C 代码。BIN 假定基址 0x8000，窗口 `[0x1471a,0x14738)` 结束于 JAL 之前；source 的 JAL 仅作边界。完整文件 SHA-256 和固定窗口、source 指令序列、candidate 精确结构由 probe 独立固定。source 与 BIN 对应关系是静态证据，不是编译等价证明。之前 1008a 调用的 a0 结果是任意输入 `call_result`，不推定其值或调用可达性。

入口输入是 frame[72..76]、call_result、s1、target_sp；返回所有本窗口修改寄存器 a0-a5。顺序为 LE32 读 frame+72，a4 = call_result 左移 14 截断，a5 = 原值低 14 位或 a4，LE32 写 frame+72，再写 frame+76 为 call_result 右移 18 的低字节；a3=29、a2=target_sp+48 模 2^32、a1=208、a0=s1。其他寄存器不变。frame+48 的目标地址是无符号 32 位数，不是宿主指针，绝不解引用。JAL、其返回地址及后续均不在范围。

ISO C 条件：实现提供 uint32_t、uintmax_t 且 CHAR_BIT=8；frame 指向至少 77 个有效可读写 unsigned char 的连续对象；frame 不与结果对象或调用者在观察期间依赖的其他对象重叠，普通非 volatile 内存、无并发/信号访问、无 MMIO、无异常或中间观察，允许将目标单次 32 位访问分解成字节操作。目标小端，目标对应地址可访问，且不因对齐或地址环绕产生异常；这些是条件不是已验证事实。C 的局部字节读写次序与目标宽访问的原子性不同，C operand 求值次序也不保证四次字节读的顺序；仅在上述不可观察条件下比较。uintmax_t 承载位移，截断到 uint32_t 表示模 2^32。

使用索引 Python 运行 `-B -m unittest discover -s experiments/v4160-opaque-1471a-candidate-turn42`，及同命令加 `-O`。probe 正常、self-test、错误参数均输出 passed=false 并退出 1；这是局部静态候选而非完整证明。所有输入独立前后读取、记录失败及 hash；两次读取非原子，不能排除中间修改后恢复，hash 也不能证明外部真实性。
