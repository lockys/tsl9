# 1471a 对 8a56 的静态来源契约

* 含 `tsl9_dispatch23_filter_8a56` 的正式文件是 `src/native/receive/ota_dispatch_1471a.inc:24`。它是 `tsl9_ota_dispatch_1471a` 函数体内 inline asm 字符串的 JAL **操作数**，不是该文件里的宏定义、函数定义或 alias 声明。函数带 naked、used 和 `.tsl9_ota_dispatch23` section；调用后 `c.j .Ldispatch23-0x682` 是依赖原布局的 continuation，不能当成普通独立 C 函数。完整函数 lexical node 的 LF SHA-256 为 `f018cd68371d219dbfc3c2b94c08eb2536f95b55ae652506e5cada57ab48245d`。
* `scripts/source-ota-epilogue.py:642-659` 静态文本把该 `.inc` 作为 C/C++ 输入，并在该独立过程的命令中指定 `--defsym=tsl9_dispatch23_filter_8a56=0x8a56`；本次没有运行它。这是脚本中的绝对符号赋值，不证明实际固件中的链接或与其他符号为 alias。两个固定 manifest 均无 `ota_dispatch_1471a` 或该操作数名称，因此不能声称有 manifest origin；目前确切可见的 unit 来源是上述 `.inc` 和脚本直接引用，其他来源未建立。
* 固定 BIN SHA-256 及所有输入 pin 见 `probe.py`。假设基址 0x8000，`[0x1471a,0x1473e)` bytes 为 `a6471317e5004981ca07c983d98fbec42306a104f54610189305000d2685ef40efb1b1ba`；其中 0x14738 的 `ef40efb1` 解码为 JAL ra、位移 -48354、目标 0x8a56。该局部参考不证明源码最终绑定、运行时可达性、callee 语义或源码与 BIN 整体等价。

## 重播与限制

使用工具索引的 `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe`，分别执行 `-B probe.py --self-test` 和 `-O -B probe.py --self-test`（路径指向本目录）。直接 guard 检查完整真实函数节点；在内存中修改参数、调用寄存器和 continuation 后各自必须被该 guard 拒绝，BIN 调用指令翻转一位必须被窗口 guard 拒绝，均不依赖文件 hash 检查。所有输入单独前后读取，包括参数、pin、结构错误时；失败也记录各自读取错误。快照非原子，不能排除中间改后恢复。两种模式自测通过、前后相同；CLI 有意始终返回 `passed: false`、`model_complete: false` 和退出码 1，不代表整体证明。无编译、target 执行、模拟或硬件操作。
