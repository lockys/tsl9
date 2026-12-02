# 0x14696 条件 taken 后继：静态字段

只读真实 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，PC 对应文件偏移 PC−0x8000。完整 BIN SHA-256 固定为 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，分析前、所用快照和分析后校验。另检查实际 `src/native/receive/ota_dispatch_1467a.inc` 前后 SHA-256 `74263d202b72215b9d8e917b6e5cd5e5d88081beb215300156cc10a7842d8b35`；不修改源文件。错误、未知或无效编码、截断、超限、hash 失败时标准输出为空，标准错误仅输出不含原始数据的诊断；成功时输出 JSON，`bounded_passed: true`。全局始终 `passed: false`、退出码 1，包括 Python `-O`。

以 0x14682 的 `bne x13,x14,+20` 取分支为条件，目标 0x14696。内联位解析器仅支持本窗口所需 RV32IMAC 子集，依序解码至首个控制转移（包含它）：raw 为小端指令数值，寄存器为 x 编号，imm 为字节偏移或指令值，`—` 表示不适用。

| PC | raw | op | rd | rs1 | rs2 | imm | load | store |
|---|---|---|---|---|---|---|---|---|
| 14696 | 4716 | c.lwsp | 14 | 2 | — | 68 | yes | no |
| 14698 | fffc06b7 | lui | 13 | — | — | 0xfffc0000 | no | no |
| 1469c | 0ff68693 | addi | 13 | 13 | — | 255 | no | no |
| 146a0 | 8f75 | c.and | 14 | 14 | 13 | — | no | no |
| 146a2 | 07a2 | c.slli | 15 | 15 | — | 8 | no | no |
| 146a4 | 8fd9 | c.or | 15 | 15 | 14 | — | no | no |
| 146a6 | c2be | c.swsp | — | 2 | 15 | 68 | no | yes |
| 146a8 | e43f80ef | jal | 1 | — | — | -29118 | no | no |

末条静态目标 0xd4ea。此处仅为条件静态代码路径，字节也可能是数据；入口可达性、分支结果、寄存器值、内存内容/有效性、ABI 与被调者行为均未证明或推断。未运行目标、模拟、使用硬件或编译器。

运行 `python -B experiments/v4160-opaque-14696-taken-turn27/test_survey.py` 和 `python -O -B` 同一文件；直接运行 `survey.py` 会按设计退出 1。测试逐个翻转真实字段、opcode 和偏移位，覆盖边界、未知编码及源/前后 hash 失败。
