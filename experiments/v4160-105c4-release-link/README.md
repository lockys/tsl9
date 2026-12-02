# 0x105c4：可独立发布的离线 link replay

本目录只含重播工具和测试，不读取原实验或历史 receipt；需同时具备下列已公开仓库输入及本机工具链。没有执行、模拟或安装目标，也不调用 Git 或网络。不复制原大 probe。

## 运行（Windows，仓库根目录）

先在 PowerShell 中明确设置工具目录（示例假设 `ANDROID_SDK_ROOT` 已指向现有 SDK；也可直接指定其他绝对路径）：

```powershell
$env:TSL9_NDK_BIN = Join-Path $env:ANDROID_SDK_ROOT 'ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'
```

`TSL9_NDK_BIN` 必须是已存在的绝对目录，其中的 `clang.exe`、`ld.lld.exe` 必须匹配下表的 literal SHA-256；未设置、相对路径、目录不存在、工具缺失或 hash 不符均 fail closed，不回退到其他路径。测试也从此变量读取并独立校验工具与 pin；子进程显式传递该变量。

```text
python -B experiments/v4160-105c4-release-link/replay.py
python -OB experiments/v4160-105c4-release-link/replay.py
python -B experiments/v4160-105c4-release-link/test_replay.py
python -OB experiments/v4160-105c4-release-link/test_replay.py
```

Replay **永远 exit 1**，JSON `status=INCOMPLETE_FAIL_CLOSED`、`passed=false`；仅在本次局部检查完成时 `checks_passed=true`。失败也返回 exit 1，但 `checks_passed=false` 且有 `error`（包含缺失文件、pin、子进程、timeout 或解析诊断）。不可只看退出码。测试在两种 Python 模式各运行七项，拒绝 skip；各自还在正常及优化模式启动禁止工具调用的 CLI 参数拒绝测试。测试输出记录真实缺失符号链接的 returncode、stderr 和输出是否存在。JSON 中 argv 及链接诊断可能含本机和临时路径，公开前须去识别。Replay 和测试显式创建的临时目录均位于本目录，正常退出时自动清理；失败或中断时仍可能遗留，请检查并手动移除，勿纳入 Git。系统及外部工具可能另有自身临时文件。

## 输入及信任边界

下列四个仓库文件及两个工具的完整 bytes 在前后均重新读取并强制 SHA-256；缺失或不符即失败：

| 输入 | SHA-256 |
|---|---|
| `src/source-build-manifest.json` | `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739` |
| `experiments/v4160-new-leaf-turn/leaf.c` | `e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff` |
| `src/native/receive/feature_state_records.c` | `19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3` |
| `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` | `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` |
| NDK `clang.exe` | `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6` |
| NDK `ld.lld.exe` | `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f` |

工具可置于任何符合要求的位置，但必须匹配所列 pin；其他版本需自行审阅并修改 pin，且不保证完整 ELF hash 相同。还需要 Windows、Python 3/stdlib、可写目录和 subprocess；owner 的 `<stdint.h>` 使用 clang resource headers。Python、OS、文件系统、resource headers 和工具动态依赖未固定；假设无恶意并行修改，重复读不是原子快照。hash 是身份固定，不认证来源或工具可信度。测试的错误候选及未定义符号均为 `test_replay.py` 内受控模型，不读取额外未发布文件。测试内另有独立 literal pin 表，精确对照 probe 的四项输入和两项工具，并验证更改、缺项及增项会被拒绝。每个测试开始时及实际工具 subprocess 前均校验 pin 表；每次工具调用前，独立 guard 还按测试中的 literal pin 读取四个仓库文件的当前原始 bytes 和绝对环境目录中两个工具的 hash，校验工具路径及 stdin 为 DEVNULL。输入缺失、不可读或不匹配即不启动；对每个输入分别 mock 缺失和修改，并对 clang 与 LLD 验证工具调用数为零；本机临时目录的两个不同假工具亦以 mock 验证零调用。该 guard 也区分工具与仅用于 CLI 参数拒绝测试的 Python 子进程，后者在加载 probe 前禁用工具 subprocess。

## 重播的范围

读取 pinned manifest 的 `queue-consumer-a0-a5` 完整有序 C11/C++17 profile，真正编译 candidate 快照（另加实验性符号 rename 与 `-nostdinc`），使用 `ld.lld --no-relax --fatal-warnings --no-undefined` 原址链接。目标输出和 owner 均为 ELF32 little-endian RISC-V；拒绝 PT_LOAD。编译器和链接器必须 exit 0 且 stdout/stderr 为空。严格 link 在测试中另以本目录受控的未定义符号模型实际触发错误，验证非零退出码、具名诊断及无输出；模拟 exit 0 加 stderr 或假输出不能作为失败证据。

候选的 object、linked ELF 按固定工具链验证完整 SHA-256，检查 section inventory、无 relocation section、目标 section/symbol 元数据和 12 bytes，分别为 `4be6126f10b851cc7729d4579fccb9c66330b5fa604b861881e48e863a8e440c`、`fe4b3f31080ee42012ff0ce963d7f5a8a75804ada7232c3b8718bf1d00976988`。针对完整 object/ELF 的 pin 是严格回归，不是对所有等效工具链的要求。独立 fresh 编译整个 pinned owner，检查目标 section、符号、无目标 section relocation 和 bytes；源中仍有 `PORT`/`LIVE`/`__asm__` 见证，没有替换正式 owner。candidate 和 owner 不被视为整个 object 或 ABI 等价。

BIN 长度 76800，按**假定**线性 base `0x8000` 抽取 `[0x105c4,0x105d0)`，两种语言的 candidate object、linked ELF 和 owner target 都须等于 `034535007115133515008280`。两种语言的 `-DNEGATIVE`（`==5`）实际编译及链接，object 与 linked ELF 均须因 bytes 差异拒绝。

解析器设有 `struct` 读取前边界检查和 symbol table 结构 guard：entry size、`sh_info` 范围、全零 symbol 0 及 local/non-local 分区；它是限定格式的观察器，不是通用或对抗性 ELF 验证器。测试在真实 object/ELF 原始字节上改变 target byte、section flags、symbol type、symbol 0、`sh_info`、partition、section table offset、PT_LOAD、非 leaf byte 和截断；另在真正编译/链接后注入损坏，确认不能回报 `checks_passed`。测试拦截实际 argv、独立固定有序 profile/输入 hash 并独立读取 section/symbol，与报告及参考 bytes 对照；同时覆盖工具环境变量缺失、空值、相对路径、无效目录、工具缺失及 hash 不符，输入缺失、前后 hash 变化、错误候选模型、工具故障、删除或伪造编译/链接输出、timeout、错误 CLI 和诊断。测试直接读取并编译 probe 源码，子进程也使用 `-B`，不依赖旧 pyc。

这是不含 PT_LOAD 的观察 ELF，不是可载入的完整固件或 EFI；地址映射、所有指针和硬件上的 C 语义、ABI、caller、relocation/addrsig 全图等价、正式 remap/split、正式 guard、live 行为和完整 BIN 均未证明。实验性 rename 不代表可替换 owner，也不能据此放宽正式 guard。
