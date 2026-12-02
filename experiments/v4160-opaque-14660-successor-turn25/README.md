# 0x14660 静态后继窗口

运行 `python -B experiments/v4160-opaque-14660-successor-turn25/test_survey.py`，也可用 `python -O -B`。直接运行 `survey.py` 始终 exit 1、`passed: false`；`bounded_passed` 仅表示本窗口检查。失败不输出部分结果。

只读 reference BIN，完整 SHA-256 前、快照、后均绑定 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；假设 file offset = PC − 0x8000。可选 source marker `src/native/receive/ota_dispatch_14636.inc` 前后检查，固定摘要只用于报告匹配与否，不作为二进制证据；不存在为 null。无编译、硬件、目标执行或 ISA 模拟。

0x1465c 编码为 `jal ra,0x82a8`，返回 PC 0x14660。仅假设 callee 返回且保持 sp 后分析；未知 slot 可写任意内存、破坏 caller-saved 寄存器，之前的 stack 内容不可假定。地址有效性、可达性和返回未被证明。

本地位解码从 0x14660 到首个 control transfer 0x14676（`jal ra,0x82a8`），逐条输出编码和操作数字段。0x14660、0x14664 分别读取 sp+42、sp+41 字节；0x14672 写 sp+64 半字；0x14668 仅计算 sp+36。栈值及其他寄存器值未知。模型不延伸到调用目标或下一窗口。仅实现窗口所需编码子集，遇到其他指令、截断、长编码或越界即停止，不宣称完整 RV32IMAC 反汇编。

测试直接改变真实编码的 opcode、rd、rs1、rs2、immediate 位并核对解码或拒绝，逐位突变 call/window 检查 pin；还验证截断、限制和 BIN/source 后检查失败不泄露数据。
