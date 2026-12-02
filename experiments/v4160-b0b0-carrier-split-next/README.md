# B0B0：formal owner split × formal reset_data carrier（未完成）

**结论：`INCOMPLETE_FAIL_CLOSED`，不是正式 integration、ABI 等价、可执行固件或硬件行为证明。** 本目录仅做离线编译、ET_REL 选择性链接和 ELF 静态检查；没有运行、模拟或烧录 target，也没有安装、联网、Git 或修改正式代码。`verify.py` 即使所有有限检查完成也故意返回 1；测试包装通过返回 0。`run-normal.txt`、`run-O.txt` 是本次完整观察输出（两份相同），对象和链接结果是目录内临时文件，正常完成时由临时目录上下文清理；超时或强制中断不保证清理。

## 实验及具体结果

- 同时 pin 两份完整 manifest、正式 `src/native/receive/record_helpers.c` 及 origin（都为 SHA-256 `deebd11bf4d9f852eade96fb581004ae2edbbbc14e3fbd11c5811bcd64e9e2f6`），正式 `src/native/startup/reset_data.c` 及 origin（`02aad93670679ef0c8c472dc998e3d41963ba33d280a5ec6baa336a3173ed1ec`）、leaf、整份 BIN、ELF reader、split/carrier verifier、编译器、linker、`stdint.h`。路径和其他 digest 在脚本及其 pinned 依赖中。manifest 两个 profile 的 C11/C++17 flags 用于 full owner、split 和 full data；leaf 是单独的 medany/no-pic 实验 profile，固定 x11–x14，不是正式 profile。使用受限 `-nostdinc` header snapshot，四个编译的 `-H` trace 均要求恰好是 pinned `stdint.h`，每次编译后重验。其余工具依赖、环境和并发替换不受这些 pin 证明。
- 原始完整 owner 有 68 个 REGION 函数。只在临时副本删去完整 B0B0 函数；引用 pinned split verifier 的比较：在它规定的边界内，67 个保留函数 bytes、SHF_ALLOC sections、保留 RELA 有序事实、symbols 一致；删去函数 section 的 RELA 为零。该比较并不覆盖所有非分配 section payload、group 和 addrsig（下面另行观察），不证明运行语义。真实 full data object 中 carrier 和 128-byte initializer 按前一实验检查。
- 为测试真实重名冲突，leaf 在临时源码中改名为 `tsl9_record_dispatch_provider_b0b0`，C++ 显式使用 `extern "C"`。原始 owner + 此 leaf 的 `ld.lld -r` 对 C/C++ 均实际报 duplicate symbol；split owner + leaf + full data 的 `-r` 成功，但合并 ET_REL 仍有 **19 个 undefined names**：`destination` 与另外 18 个外部依赖，完整列表见两份 run 输出。`-r` 成功不意味这些引用闭合。
- `-r --gc-sections -u tsl9_record_dispatch_provider_b0b0 -u tsl9_runtime_reset_ram` 选出 leaf `.text` 和真实 full data object 的 `.bss.tsl9_reset_ram`（NOBITS，35160 bytes），其他 owner/data sections 被丢弃。检查 ET_REL 的两条 relocation：offset 0 type 23 指向 undefined `destination`，offset 4 type 25 指向原始 `.Lpcrel_hi0`。未使用 ABS data。最终 linker script 仅为实验把 RAM section 放在 `0x20004000`，定义 **section-relative** `destination = tsl9_runtime_reset_ram + 0x7eeb`，text 放在 `0xb0b0`；`--emit-relocs --no-relax` 结果无 undefined、无 PT_LOAD，text 的 10 bytes 恰为 pinned BIN 偏移 `[0x30b0,0x30ba)`：`97170020a38da7e28280`。最终两条 relocations 和 named local anchor 均核对。地址与放置是受控假设，不能证明正式链接图、RAM 权限或设备物理映射。
- 输入、combined、selected 各个 object 本次均无 SHT_GROUP；因此不存在本次样本中已观察到的 group 冲突，**不证明其他单元、组合或正式 build 没有 group**。实际 owner/split/leaf/data 的 `.llvm_addrsig` 使用自身 symtab 的 ULEB 索引解码：owner 列表移除 B0B0 后逐项等于 split，leaf 列表是 `destination`，data 列表是 initializer、RAM、stack。combined 和 selected 中 LLD 输出的 `.llvm_addrsig` 非空但 `sh_link = 0`，原始 bytes 见 run 输出；本实验不能按它绑定输出 symtab 来证明对应关系或证明其对下游链接器无影响，故 addrsig 正式处理仍阻断认可，而非断言 LLD 一定错误。
- 两份额外 pinned 的正式 caller 源码中，`action_dispatch.c:3141,3155,3169` 对 B0B0 各有 `R_RISCV_JAL`，分别是 `jal zero`；`record_field_transitions.c:2848` 有一条 `jal ra`。这些是**仅这两份文件**的源码引用，未编译、未链接到本次 selected object，不能当成全局调用图或已解决的跨单元引用。三条尾跳前源码分别设置 a0=1/2/4，第四条设置 a0=4；实际调用上下文和其他引用仍未闭合。
- ABI 障碍可明确定位：正式 owner 声明 `REGION void ...(void)`，`REGION` 带 `noreturn`、寄存器绑定与内联指令；候选是普通 C `uint32_t(uint32_t)`，写 volatile byte 并返回参数。相同导出符号、C linkage 和十字节不证明两种类型、noreturn、寄存器活跃性、尾跳、回址、调用者约束或 C/C++ 调用契约可替换。实验指定 x11–x14 保留也不是正式 profile。

## 真实负例

每种语言都执行：完整 owner + 候选重名实际链接拒绝；缺真实 carrier 的实际最终链接拒绝并核对 carrier 名；将真实 selected object 首条 relocation type 改为 22 后由 selected relocation 检查拒绝；将真实最终 ELF 的 text 一字节变异由 BIN 比较拒绝；改地址偏移为 `0x7eec` 后真实重链接并因 BIN bytes 不同拒绝；分别将真实最终 ELF 的 `destination` 与候选函数的 `st_other` 改为 2，分别由对应 metadata 检查拒绝；将真实 owner addrsig 末尾 ULEB 改成截断编码后由解码器拒绝；将真实 data addrsig 首个索引改成同一 symtab 中有效的 stack 索引，或将其 section header 长度截为 0，均由精确列表检查拒绝；分别把 combined、selected 的真实 addrsig section header 长度截为 0，或将 `sh_link` 改为 1，由输出 metadata 检查拒绝；将真实 owner 的 `.comment` section type 改成 SHT_GROUP 后由无 group 策略拒绝（这是 section-header 突变，不是合法 group 语义测试）。另有对完整 owner 源函数体的真实字节变异，要求精确 split guard 拒绝。这些检查不是假设的失败返回，也不是针对所有 ELF 的健壮性证明。

## 重播和范围

在 repo 根目录、现有 Windows NDK 路径可用时：

```text
python -I -B -X utf8 experiments/v4160-b0b0-carrier-split-next/test_verify.py
python -I -B -O -X utf8 experiments/v4160-b0b0-carrier-split-next/test_verify.py
```

两次各 1 项测试通过、无 skip；每次均实际重编译 C11/C++17 full owner、split、full data 和 leaf，执行正向链接和负例；核对 stdout JSON、失败关闭退出码和固定脚本 hash。`-O` 是 Python 优化模式，不是编译器优化矩阵；编译优化来自相应 profile。直接运行 `verify.py` 也可复现记录，但完成时按设计退出 1，错误时 stdout 为空且 stderr 为 `INCOMPLETE_FAIL_CLOSED`。

工具路径固定为 `C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe` 与同目录 `ld.lld.exe`，以及相对该 NDK 的 `lib/clang/18/include/stdint.h`；由于当前 pinned verifier 依赖及此脚本的路径约束，其他位置不能直接重播，未提供路径覆盖。工具 subprocess 禁止 stdin；每次调用的 `subprocess.run` 设置 `timeout=120`，这不是 verifier 的硬截止时间。测试包装对直接运行的 verifier 设置 `timeout=240`，每次完整运行最多按顺序调用 20 次工具，不能把单次 120 秒当成总上限。**Windows 超时风险：**超时时 `subprocess.run` 只终止其直接子进程，不保证终止后裔；后裔若仍持有 stdout/stderr pipe，超时后的收集等待可能继续阻塞，因此 120 秒和 240 秒均不保证实际返回时间的硬上限。包装超时时，正在运行的 clang/LLD 或其后代可能残留；内部工具超时也不保证清理进程树。强制中断可能留下临时目录，240 秒包装不保证进程树或临时文件清理。这里不尝试枚举或终止其他进程，不声称完整清理；正常完成时由临时目录上下文负责清理。本机 hash 是身份 pin，不是工具可信来源证明，也不是沙箱。

### 本次实际传递输入与限制

以下路径均相对 repo 根目录；列出当前代码路径实际读取或执行的输入，而非单独运行依赖 verifier 时的全部输入：

- `experiments/v4160-b0b0-formal-carrier-link/verify.py`（`05380b8f68469eac84148b4238bb6ba9ba1738a6785a43d930f6b7b04747ef61`）和 `experiments/v4160-b0b0-record-unit-split/verify.py`（`f7675ad917980ed87cc69ba3c19e486d55698d23d4b86f854078803df8a4adb2`）按 hash 读取并执行；split 的 `compare` → `facts` 再读取并执行 `experiments/v4160-b0b0-rela-order-guard/guard.py`（`b21ed6d1909b2cd5b51642fdf3449f5b9ae59a20891ac1f8c28f08eb080045d8`）。carrier 的 `inputs` 读取并执行 `analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py`（`00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141`）。split verifier 独立 `run` 用的 flags 脚本在此路径未执行。
- 完整 `src/source-manifest.json`（`30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479`）、`src/source-build-manifest.json`（`466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739`）；owner 的 `src/native/receive/record_helpers.c` 和 `experiments/tsl9-record-helpers/src/record_helpers.v1.c`（均为上述 owner hash）；data 的 `src/native/startup/reset_data.c` 和 `experiments/tsl9-runtime-reset-clock/src/reset_data.c`（均为上述 data hash）。
- `experiments/v4160-b0b0-symbolic-c/leaf.c`（`290336e8361500a563b725efed97714de0b293587fb79a3a2a762f2cc214d1ba`）、`firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`（`0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，76800 bytes）；caller `src/native/receive/action_dispatch.c`（`9e90217aa02b7e20fdd444a7a637d60c18a9b4da364c4337fe1004012aa06f23`）和 `src/native/receive/record_field_transitions.c`（`857edc12c65cd1090dca7ac2e0536b30d46277d7784ba771c894a31450f01c6a`）。
- clang（`047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`）、LLD（`fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`）、`stdint.h`（`7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34`）。Python、标准库、Windows 环境、工具运行时及其动态依赖未全部 pin。

这些外部目录中的脚本、guard、数据和工具是**当前工作树/本机依赖，不是已证明发布或可独立分发的依赖集合**。hash 不消除 TOCTOU：例如工具校验与启动之间、临时文件读写及并发替换仍有窗口；哈希前后校验也不能证明执行期间未被替换。不得将本结果视作无竞争或封闭发布包证明。

未完成：真实全图 callers/providers 的 ET_REL 链接及保留依赖；正式 linker script、RAM 所有权和布局；ABI/寄存器活跃性与双语言类型兼容；group 和 addrsig 下游语义；完整 relocation/元数据等价、固件 image 与运行行为。不得将局部 matched bytes 宣称为正式集成成功。
