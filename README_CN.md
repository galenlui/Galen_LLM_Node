# 使用说明：本地LLM·提示词处理器（中文）

仓库：<https://github.com/galenlui/Galen_LLM_Node> · 文档站：<https://galenlui.github.io/Galen_LLM_Node/> · English: [README.md](README.md)

节点类名 `LLMTextProcessor_CN`，分类 `LLM Text Processor`。原来的英文节点
`Galen LLM Text Processor (EN)`（类名 `LLMTextProcessor_MOD`）保留不变，旧工作流照旧加载。

## 0. 让改动生效

改过插件代码后要**重启 ComfyUI**（不是只刷新页面）。启动控制台里应出现这一行，
它说明用的是哪套 llama.cpp：

```text
[LLM Text Processor] Using the llama.cpp build selected on the node: C:\...\llama-cli.exe
```

## 1. 添加节点

画布空白处右键 → `添加节点节点`（Add Node）→ 分类 `LLM Text Processor` →
`本地LLM·提示词处理器（中文）`；或者直接按 `Ctrl`/双击搜索框输入 **本地LLM** 或 **提示词**。

## 2. 最小可跑工作流（三步）

1. `模型` 下拉里选一个 GGUF（列表来自 `ComfyUI/models/LLM`，支持子文件夹；新放的模型按 `F5` 刷新）。
2. `用户提示词` 框里写你要让它做的事，例如 `把这句话扩写成中文生图提示词：海边日落，一个人`。
3. 点运行。第一个输出口 **提示词** 就是清洗干净的正文，直接连到下游（`CLIP Text Encode` 正向提示词、文本保存、或另一个 LLM 节点都行）。

纯文本任务不用管 `视觉投影 mmproj`（保持 `none`）。

## 3. `系统提示词` 怎么喂

只有这一个输入，没有预设下拉，优先级是：**连进来的文本 > 框里打的字 > 无**。

- **直接打**：写在框里即可。
- **连线**：从任何 STRING 输出（上游 LLM 节点的 `提示词`、Primitive 节点、Comfyroll / 班长 / Pixaroma 等文本节点、核心自带的 `String Concatenate`、`String Replace`、`String Trim`）拖到本节点 `系统提示词` 那一行 —— 新版 ComfyUI 里控件和接线点共存，鼠标悬停在该行会出现输入点，不用先"转换为输入"。连线后文本框会被连线接管。
- **想用 `models/LLM/prompts` 里的预设文件**：要么用英文老节点最底部的 `system_prompt_preset`，要么加一个"读文本/字符串"节点把文件内容连进来，或者干脆把预设内容粘进框里。留空（或连线内容为空）= 不加系统提示词。

注意系统提示词是要**算进上下文**的：实测一个 18KB 的预设 ≈ 4500 token，`上下文长度` 小于它就会报 `request (N tokens) exceeds the available context size`。你 `prompts` 目录里那个 260KB 的 MiniMax 预设更是需要几万级上下文，建议只挑其中一段用。

## 4. `llama.cpp 路径` 这个框

- 默认已填你本机现成的引擎：`C:\Users\galen\AppData\Local\LocModelData\engines\b12855-cuda-12.4`。
- 可以填**包含 `llama-cli.exe` 的文件夹**，也可以直接填 `llama-cli.exe` 的完整路径。
- 填错会直接报中文错误（`无效的 llama.cpp 路径…`），不会自动下载别的东西。
- **留空**＝回落到插件目录 `llama_setup.json` 的 `llama_dir` → 环境变量 → 都没有则按 `tag`/`backend` 自动下载到 `vendor/`（CUDA 13.5 约 630MB 下载、1GB 落盘；Vulkan 约 36MB）。
- 想让所有工作流默认换引擎：改 `llama_setup.json` 里的 `llama_dir`。这个路径是**存在工作流里**的，分享给别人时对方要么有同样的目录，要么清空该框改用自动下载。

## 5. 图片（多模态）

- `图片1 … 图片10` 都是可选的，接 `Load Image`（加载图像）即可；每个口也接受 ComfyUI 的批量图（batch 会逐张转成 PNG 一起送进同一次请求）。
- 连了图片就必须选 `视觉投影 mmproj`，而且要**和模型同系列**（选错会报 `mismatch between text model (n_embd=…) and mmproj (n_embd=…)`）。
- 每张图都要吃 token，图多时 `上下文长度` 和 `最大输出 token` 都要上调；带思考的模型更费输出 token。
- 本机这套引擎带 `mtmd.dll`，图片路径已实测可用；若换成没有 mtmd 的 llama.cpp 构建，控制台会提示图片可能不可用。

实测样例（2B 模型 + mmproj，336×336 测试图）：`图中有四种颜色：青色、绿色、黄色、红色。`，`[ Prompt: 75.1 t/s | Generation: 0.4 t/s ]`。

## 6. 三个输出口与 `输出净化`

| 输出口 | 内容 |
| --- | --- |
| **提示词** | 清洗后的正文，可直接下游使用 |
| **思考过程** | 模型的 thinking（没有则为空），不会混进第一个口 |
| **性能** | llama.cpp 的 `[ Prompt: … t/s \| Generation: … t/s ]` |

`输出净化` 三档：

- `严格`（默认）：去掉 `
`/`<thinking>` 这类思考标记、整段 ``` 代码块、包裹整段回答的引号（`“”` `「」`）、多余空行，**并删掉**"以下是优化后的提示词："这类开场白行、`# 优化后的提示词` 标题行、结尾"注：…"说明行。回答只有一行时不会被删空。
- `标准`：只做前半部分（标记、代码块、包裹引号、空行），开场白保留。
- `关闭`：模型给什么就是什么。

如果发现自己写的正文第一行被当成开场白删掉了，切回 `标准` 就行。

## 7. 16GB 显存（4070 Ti SUPER）的参数参考

| 模型 | 显存策略 | 建议 |
| --- | --- | --- |
| Qwen3.5-2B / 4B（Q8、BF16） | `gpu_layers`，`GPU 层数` 99 | `上下文长度` 8192–16384 |
| Qwen3.6-35B-A3B IQ2_M（11GB MoE） | `gpu_and_cpu_moe_layers` | `GPU 层数` 99、`CPU MoE 层数` 1–2，`上下文长度` 16384 起 |
| Ternary-Bonsai-2.5-27B Q2_0 | `gpu_and_cpu_moe_layers` | 同上；显存吃紧先降 `上下文长度` |

其他实用项：`思考模式`（`off` 出正文更快、`on`/`auto` 会把思考分到第二个口）、`随机种子`（`-1` 随机）、`超时（秒）`（大图/长上下文建议 900 起）、`启用处理`（关掉＝**不调模型**，直接把"用户提示词"原样送到第一个口，可当文本直通用）。

`附加参数` 只在确实需要时用，本机引擎已验证存在的写法举例：`--reasoning-budget 512`、`--image-min-tokens 256`、`--no-warmup`。

## 8. 报错对照

| 报错 | 处理 |
| --- | --- |
| `找不到模型 / model not found` | 模型文件被移动或删除；按 `F5` 刷新后重选 |
| `无效的 llama.cpp 路径` | `llama.cpp 路径` 填错；填文件夹或 `llama-cli.exe` 完整路径，留空则用配置文件/自动下载 |
| `request (…) exceeds the available context size` | 系统提示词或图片太多超出上下文：加大 `上下文长度` 或缩短系统提示词 |
| `mismatch between text model and mmproj` | `视觉投影 mmproj` 选成了别的模型的投影 |
| `llama.cpp timed out after …s` | 加大 `超时（秒）`，或降低 `最大输出 token` / `上下文长度` |
| 显存不足（CUDA out of memory） | 先降 `上下文长度`，再减 `GPU 层数` 或改 `cpu_moe_layers` 策略 |
| 界面里参数红框、位置错乱 | 那是旧版控件顺序留下的错位，按右侧"问题"面板重选一次即可；新加的输入项一律排在最后，不会再错位 |

## 9. 旧英文节点的说明

`system_prompt` 已变成可直接连线的文本框，预设下拉改名为 `system_prompt_preset` 并**移到节点最底部**（ComfyUI 按位置回填旧节点的控件值，插在中间会让后面所有字段错一格）。旧图里如果 `system_prompt` 的值正好是某个预设文件名（或 `none`），仍然会按预设加载，不用改线。
