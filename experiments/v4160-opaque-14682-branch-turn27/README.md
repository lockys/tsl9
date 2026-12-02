# 0x14682 条件分支静态检查

以地址减去 0x8000 索引完整的固定 SHA-256 BIN，分别读取 `[0x1467a,0x14686)`、顺序侧 `[0x14686,0x14696)` 和目标侧 `[0x14696,0x146ac)`。后两者仅核对原始字节，不解码或执行。BIN 和 `src/native/receive/ota_dispatch_1467a.inc` 均固定本地摘要，读取前、快照、读取后校验；后检失败静默退出。源码标记仅与实际列出的四条指令比较，不声称编译产物等价。

静态解码依次为 `lbu a3,38(sp)`（rd=x13，rs1=x2，即时数 +38）、`c.li a4,8`（rd=x14，rs1=x0）、`c.li a5,1`，以及 `bne a3,a4,+20`（rs1=x13，rs2=x14，无 rd）。分支 PC 0x14682，顺序地址 0x14686，不相等时目标 0x14696。前一未知 slot 可能写内存，故栈字节及分支结果未知；这些字节也未证明被执行或可达。

运行 `python -B experiments/v4160-opaque-14682-branch-turn27/test_survey.py` 和 `python -O -B experiments/v4160-opaque-14682-branch-turn27/test_survey.py`。测试逐位突变三个实际窗口、合成负立即数、边界、源码标记及后检失败。直接运行 `survey.py` 正常与 `-O` 均固定返回 1、顶层 `passed: false`；`bounded_passed` 只表示本地静态检查。无目标执行、模拟、硬件或编译器。
