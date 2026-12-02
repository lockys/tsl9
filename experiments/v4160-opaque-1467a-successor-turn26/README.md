# 0x1467a 静态后继窗口

`survey.py` 只对固定 SHA-256 的真实 reference BIN 按 PC − 0x8000 解码，不执行目标、模拟或编译。全 BIN 在读取前、所分析快照及读取后检验；实际存在的 `src/native/receive/ota_dispatch_1467a.inc` 也以前后摘要及本地固定摘要校验。后检失败不输出任何内容。直接运行始终 exit 1、全局 `passed: false`；`bounded_passed` 仅表示局部验证，未知指令或边界错误则为 false。

前一条指令为 0x14676 `jal ra, 0x82a8`，顺序返回地址 0x1467a。条件性假设 callee 确实返回且恢复 sp；外部 slot 可以修改任意内存与 caller-saved 寄存器。静态字节可能是数据，入口与运行时可达性均未独立证明，地址有效性和分支结果未知。

局部解码：0x1467a `lbu a3,38(sp)`；0x1467e `c.li a4,8`；0x14680 `c.li a5,1`；0x14682 `bne a3,a4,0x14696`，到首个控制转移为止。输出包含逐条 PC、原始编码、长度、寄存器、立即数及目标；非转移的 target 为 null。并未分析分支两侧或调用目标。

测试：`python -B experiments/v4160-opaque-1467a-successor-turn26/test_survey.py`，以及 `python -O -B` 同一文件。测试真实 opcode/寄存器/立即数位突变、截断、对齐、长编码、未知编码、遍历上限和后检静默失败。
