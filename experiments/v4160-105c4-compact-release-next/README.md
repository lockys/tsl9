# 0x105c4 离线 leaf object 重播

在 Windows 上从仓库根目录运行（不使用 Git、网络、安装或执行 target）：

```text
python -B experiments/v4160-105c4-compact-release-next/verify.py
python -B experiments/v4160-105c4-compact-release-next/verify.py --test
python -OB experiments/v4160-105c4-compact-release-next/verify.py --test
```

第一条成功时 exit 0、stdout 为 JSON、stderr 为空；失败 exit 1、stdout 为空、stderr 为诊断。JSON 的 argv 含本机和临时目录路径，发布前应去识别。除 `--test` 外不接受参数。`--test` 以固定的完整 unittest ID 检查发现、开始和成功的测试集合及数量，任何 skip、expected failure、unexpected success 或错误均失败。测试与检查同在 `verify.py`，直接运行源码而不是 import 本项目的模块或读取其 pyc；`-B` 不写 pyc。Python 标准库和其加载机制仍属信任边界。

## 必要输入与边界

脚本前后重读并强制 SHA-256 pin：

| 输入 | SHA-256 |
|---|---|
| `src/source-build-manifest.json` | `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739` |
| `experiments/v4160-new-leaf-turn/leaf.c` | `e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff` |
| `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` | `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` |
| `C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe` | `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6` |

另需 Python 3 标准库、Windows、可写临时目录、subprocess 和 clang 的动态依赖；它们不做 pin。哈希固定身份，不证明来源或已发布；假设无恶意并行修改。除上表中按路径和哈希指定的 `experiments/v4160-new-leaf-turn/leaf.c` 外，无需其他 experiment；也无需第三方包、linker、ELF 外部工具或历史 receipt。脚本使用固定 clang 路径，不搜索或安装工具。

## 检查内容与限制

从已 pin manifest 获取 `queue-consumer-a0-a5` 的完整有序 C11/C++17 参数，编译已 pin source 的临时快照，每次编译后检查快照。追加实验性符号 rename 和 `-nostdinc`，使用隔离环境、stdin DEVNULL、60 秒 timeout；必须 exit 0 且 stdout/stderr 为空。两种语言还分别以 `-DNEGATIVE` 实际编译 source 的 `==5` 分支，须结构合格但因字节不符被拒绝。结束时复验原始输入及 clang，临时目录自动清理。

标准库 ELF 解析器仅针对此 clang 的 ELF32 little-endian RISC-V ET_REL：检查边界、section inventory、allocatable 内容、无 relocation、`.leaf` 和唯一 GLOBAL FUNC、addrsig、symtab 元数据、全零 symbol 0 和 `sh_info` 的 local/non-local 分区；并在假设 BIN base 为 `0x8000` 的映射下，比较 `[0x105c4,0x105d0)` 对应的 12 bytes。此映射不表示原始地址或函数边界已独立确认；函数字节匹配也不是执行证据。报告 leaf 与整个 object 的 SHA-256；object hash 是观测值，不是额外 pin。解析器并非通用对抗性 ELF 验证器。

`--test` 实际拦截编译 argv 并独立读取/pin 输入、独立抽取 object section，核对完整有序 flags、快照、对象 hash 与 BIN；对四个真实 object 做 symtab 原始字节变异，还测试 section/symbol/relocation/数据错误、输入和 clang 缺失或 hash 不符、编译后 pin、快照污染、stdio/失败/timeout、CLI；normal 和 `-O` 都运行全部测试。测试自身会分别启动 normal 和 `-O` 的源码验证器。

本次现场重播 C 和 C++ 的 `.leaf` 为 `034535007115133515008280`，SHA-256 `1a6fc39c99d02ec06c68795a2a9823f2e9b296a66a4572eea549eed337af4ae3`；两个 `==5` 负例产生 `034535006d15133515008280` 并被拒绝。请以每次实际运行结果为准。

**`LOCAL_EVIDENCE_SUCCESS` 仅表示本次 leaf object 局部检查成功。** rename 不证明正式 remap/owner；没有原址链接或执行，不证明 ABI、运行行为、完整 BIN、全图或正式集成。
