# 105c4：LLD relocatable addrsig 后续离线调查

**状态：未修复；INCOMPLETE_FAIL_CLOSED。** 结果缩小了触发范围，但没有 LLD 实现级根因，也没有满足现有 formal guards 的可用修复。本次没有 patch、删除或伪造任何 addrsig，也没有修改正式代码或 guards，没有 Git、网络、安装或 target 执行。

## 可重播及依赖

在仓库根目录，Windows、既有 NDK 和 Python 3 上运行：

```text
python -B experiments/v4160-105c4-addrsig-next-step/probe.py
python -OB experiments/v4160-105c4-addrsig-next-step/probe.py
python -B experiments/v4160-105c4-addrsig-next-step/test_probe.py
python -OB experiments/v4160-105c4-addrsig-next-step/test_probe.py
```

probe 即使完成观测也始终 exit 1、`passed=false`；异常同样 exit 1，但 `observation_complete=false` 并附错误。两种测试模式各启动 normal 和 `-O` 的真实 probe，逐项核对完整 link/readelf argv 矩阵；独立解析临时保存的真实 ELF，比较整个 final bytes、SHA-256、readelf 符号和有效 addrsig 的完整名字列表，不以报告自评代替。非空 addrsig 的名字不允许空白；零 entry 列表可以为空。sh_link=0 的 readelf 名字只作无效输出观察，不接受为有效名单。同步修改不同函数负例的 `same_address` 和 symbol value 后，验证仍因预期折叠条件被拒；单独禁用该条件后同一负例通过，以证明 guard 生效。

测试生成物暂存于本目录 `TemporaryDirectory`，结束清除，目录权限继承本机环境，不能保证对其他本机用户保密；不要在不可信共享目录运行。probe 可选 `--artifacts` 指定本实验目录下新建且为空的直接子目录，复制 `.o` 和 `.elf` 供独立检查，调用方负责清除；不要公开这些文件。最新 probe stdout 是每次运行产生的新即时结果，未保存到 observation 文件；可能含本机绝对路径、符号名和暂存目录，未做隐私清洗，不应直接发布。目录内的 `observation.json`、`observation-opt.json` 是先前过期的 historical stdout，包含绝对路径等敏感信息，不应发布；它们不含本版新增的 `addrsig_section` 字段，也不是可独立重建 ELF 的 fixture，记录的暂存路径已不存在。测试不会覆盖或新建 observation 文件。

本脚本 **local-only 依赖** pinned `experiments/v4160-105c4-addrsig-remap-next/probe.py` SHA-256 `2d2694fe76a4bf82c6e647b776fc47ffce17e4b064ad846bcd9ed5f9314dc529`，直接加载其 ELF parser、目标检查及输入/tool pins；不能脱离它和其依赖重播。该 parser 只支持有界 ELF32 RISC-V 子集，并非通用验证器。原 owner、leaf、manifest、BIN 的原始身份和 clang/ld.lld 固定路径及 hash 见前一实验 README；脚本执行前后复核。此处额外使用同一既有 NDK bin 中 `llvm-readelf.exe`，现场 SHA-256 `5bb69ac14e2e14d26516249f84ab94bf520812c156ae30618e0b094208d79a39`；脚本前后校验当次工具一致，但**没有固定该 readelf 历史 hash**。Python、OS、DLL、NDK resource headers，以及编译可能读取的项目/其他传递 include headers 均未逐一枚举或 pin；上列 source/tool hash 和 readelf 当次前后 hash 不足以固定完整编译依赖，也不能证明依赖或工具可信。readelf 不是独立信任根；测试的独立小型 ELF 解析器仍仅覆盖本实验的有界 ELF32 子集。快照非原子，假定无恶意并行修改。

## 本机工具观测

NDK Clang/LLD 均为 18.0.2。现场 `ld.lld --help` 记录在 JSON：列出 `--relocatable`/`-r`、`--icf=none/safe/all`、`--keep-unique`、`--unique`、`--emit-relocs`、`--discard-none`，没有专门列出 addrsig 重映选项；这不是对未列出选项或其他版本的结论。搜索已安装 NDK 内名称含 lld 的 `.md`/`.rst`/`.html` 以及文档中 `SHT_LLVM_ADDRSIG`、`llvm_addrsig`、`address-significance`，没有找到相关文档；不意味着上游没有资料。NDK `llvm-readelf --help` 支持 `--addrsig`；实测输入分别显示 112、111、1 个有名字的 entries，combined 报 112 个 entries，多数名字空白，exit 仍为 0。`--section-headers` 独立显示 combined `.llvm_addrsig` 的 Link 为 0，`.symtab` 为 section 204。combined 的显示还混有非空名字，不能把它们解释成有效符号身份；readelf 空名或 exit 0 不证明签名有效。

两个 formal profile（manifest 的完整 C11/C++17 参数）均 fresh 编译**整个原 formal owner 源文件**，以及由前一实验的精确唯一 BLOCK 删除生成的**完整 split owner 源文件**和 local candidate leaf。leaf 额外使用实验性 symbol rename 和 `-nostdinc`。三个输入 object 的 addrsig sh_link 均指向其 symtab；相应 entries 为 112、111、1。目标 symbol/section/参考 12 bytes 按前一实验检查。这里的「完整分区」仅指这个 owner 源文件的全部剩余内容及 leaf，不是全工程 formal objects，也不是正式批准的 source transform；leaf 的 C ABI/调用者一致性仍未证明。

| `ld.lld -r` 输入 | 输出 addrsig sh_link | entries | 观察 |
|---|---:|---:|---|
| 完整原 owner，单输入 | 0 | 112 | 仍复现 |
| 完整 split owner，单输入 | 0 | 111 | 仍复现 |
| leaf，单输入 | 0 | 1 | 仍复现 |
| split、leaf | 0 | 112 | raw 恰为两个输入 raw 顺序拼接 |
| leaf、split | 0 | 112 | raw 随输入顺序反转拼接 |

两种语言结果相同。下列为本机两种 profile 实际 addrsig raw hex（各行没有空格；并非有效的输出符号身份）：

```text
split      83018501870188018601840189018b018d018e018f018c018a01900192019401930191019501970199019a01960198019b019d019c019f01a001a101a301a501a601a401a801a201aa01ac01ae01b001b201b401b501b301ab01ad01af01b101b701b901bb01bc01ba01bf01c001c201c401c501c301c601c701c901ca01c801cb01cd01cc01ce01cf01d101d201d401d601d301d901d701d801d001dc01de01df01e001e101e201dd01e301e501e601e701e801e901ea01e401eb01ed01ef01f101f301ee01f401f601f801ec01f901f201fb01f501f001f701fc01fd01
leaf       05
split_leaf 83018501870188018601840189018b018d018e018f018c018a01900192019401930191019501970199019a01960198019b019d019c019f01a001a101a301a501a601a401a801a201aa01ac01ae01b001b201b401b501b301ab01ad01af01b101b701b901bb01bc01ba01bf01c001c201c401c501c301c601c701c901ca01c801cb01cd01cc01ce01cf01d101d201d401d601d301d901d701d801d001dc01de01df01e001e101e201dd01e301e501e601e701e801e901ea01e401eb01ed01ef01f101f301ee01f401f601f801ec01f901f201fb01f501f001f701fc01fd0105
leaf_split 0583018501870188018601840189018b018d018e018f018c018a01900192019401930191019501970199019a01960198019b019d019c019f01a001a101a301a501a601a401a801a201aa01ac01ae01b001b201b401b501b301ab01ad01af01b101b701b901bb01bc01ba01bf01c001c201c401c501c301c601c701c901ca01c801cb01cd01cc01ce01cf01d101d201d401d601d301d901d701d801d001dc01de01df01e001e101e201dd01e301e501e601e701e801e901ea01e401eb01ed01ef01f101f301ee01f401f601f801ec01f901f201fb01f501f001f701fc01fd01
```

测试独立解析 C/C++ 的 original、split、leaf、one_original、one_split、one_leaf、split_leaf、leaf_split 真实 ET_REL，核对报告中的 addrsig section 名称及完整 header metadata、raw、ULEB entry 数量和符号表 link，并比较两种输入顺序；单输入输出的 sh_link=0 不赋予有效符号身份。测试还伪造匹配的 readelf 与报告符号名、以及单输入报告中的 section 名称或同步修改 raw、entry 数量与 metadata，确认真实 ELF 能拒绝这些负例。三个选项输出亦独立检查 ET_REL、整文件 SHA-256、与普通输出的完整 bytes、全部 section header/名称及 section 内容 SHA-256、每个 addrsig 的 metadata 与 raw；`--unique` 的两段 raw 分别等于 split、leaf。NOBITS 无文件内容，其内容 hash 是空字节 hash；该检查不是通用 ELF 验证器。伪报告同步错填 raw、hash、section 名称或 addrsig 内容及其 hash，仍被真实文件拒绝。当前机器两种 profile 的 `--discard-none` / `--emit-relocs` SHA-256 为 `80f97123fe3114833a37f59005207a1e5f9c1b50efb53dec5d6437d876273204`，`--unique` 为 `d44faca1baae6de8c8e409b8ad579416c446da0355e7ede4d66f141e8b817610`；JSON 在 `option_trials` 中报告完整 section metadata、内容 hash 和 addrsig raw hex。

故在这些输入上，**不需要多输入、特定输入顺序或特定 formal owner**；后面的空 addrsig 合成输入也复现 sh_link=0。这些是实测范围内的排除，不证明所有输入如此。`-r --icf=safe` 真实报 `-r and --icf may not be used together`。`-r --discard-none` 和 `-r --emit-relocs` 本次分别产生与普通 combined 完全相同的 object bytes；`-r --unique` 产生两个 addrsig sections，但两者 sh_link 仍为 0。这些尝试不构成修复。

## 可严格链接的 ICF 控件

独立编译 RISC-V `f` / `g` 两个实际 objects，再分别直接 final link 或先 `-r` 再 final link。final 均未允许 unresolved，成功时解析 ELF32 ET_EXEC、PT_LOAD 和无具名 undefined 符号；额外由 readelf 检查 file/program headers 与 symbols。没有运行这些 ELF。表中「合并」表示输出两个真实 symbol 的地址相同；输出还记录 LLD 的 fold 日志，不能把空 `.text` 的折叠误认为函数折叠。

| 实际输入 | 直接 none | 直接 safe | 直接 all | `-r` 后 safe | `-r` 后 all |
|---|---|---|---|---|---|
| 两个相同函数，地址未取 | 不合并 | 合并 | 合并 | 不合并 + 警告 | 合并 |
| 两个相同函数，分别有全局指针取地址 | 不合并 | 不合并 | 合并 | 不合并 + 警告 | 合并 |
| **真实负控**：第二函数返回不同值 | 不合并 | 不合并 | 不合并 | 不合并 + 警告 | 不合并 |

输入 addrsig 分别为空、`f`/`g`、为空；其 sh_link 正确。`-r` 输出即使 addrsig 为空仍为 0。staged safe 的警告原文指出 `conservatively ignores SHT_LLVM_ADDRSIG ... with sh_link=0 (likely created using objcopy or ld -r)`。这说明该场景中直接 final safe 与 staged safe 的折叠行为确实不同；不证明固件实际运行行为，也不等于证明所有版本的处理相同。不同函数负控是真实重新编译、真实链接，不是修改报告字段；测试另对报告注入错误，验证检查器拒绝。

## 完整 owner / split 的 final link 边界

对整个 original object、split+leaf 直接输入、及 `-r` combined，均分别尝试 `--icf=none/safe`：**严格 unresolved 检查全部失败**。例如直接 split+leaf 的诊断包含 `tsl9_feature_state_records_provider_ebac`、`tsl9_queue_clear_820c` 等；完整诊断出现在该次 probe 的 stdout；历史 JSON 不代表最新结果。将 `--unresolved-symbols=ignore-all` 加入后可产生 ET_EXEC，用来观察工具而非认定有效完整固件。直接 safe 没有 addrsig 警告，staged safe 有上述警告；本次忽略 unresolved 的 direct 与 staged final 完整文件 SHA-256 相同，原 owner 与 split+leaf 不同。直接 safe 的日志也列出两个空 `.text` section 的合并；不得说没有任何 fold。默认布局、未解析引用和未证明的 ABI 排除正式等价结论。

## 静态假设、未解决的精确阻塞

现有证据支持的**现象级定位**：本机 LLD `-r` 产出无有效 symtab link 的 addrsig；final safe 对此警告并保守处理。输出 raw 随输入拼接而符号序号变化，单纯数值查表不可当作身份。推测是该 LLD 的 relocatable 输出路径没有生成可关联输出符号表的 addrsig，但尚未读取对应 LLD 实现或独立规范，因此不能断言设计意图、缺陷机制、sh_link=0 在所有情形的规范意义，或提出源码级修复。

**阻塞**：当前离线指定 LLD 没有找到能保持并正确重映 addrsig 的已验证 `-r` 选项；`-r --icf=safe` 直接被拒绝；直接 final 虽避免此中间对象问题，但真实完整 owner / split 分区的严格链接缺少其他正式依赖，且不是满足现有 ET_REL 比较 guards 的替代物。合成有效 ELF 只证明差异可观测。需要可审查的 LLD 对应实现或另一个已验证的可重映工具链，以及完整正式依赖/构建与不放宽 guards 的回归验证，才能继续；本次按约束不下载、不安装，也未声称已修复。
