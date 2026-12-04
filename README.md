# Galen_LLM_Node

[![CI](https://github.com/galenlui/Galen_LLM_Node/actions/workflows/ci.yml/badge.svg)](https://github.com/galenlui/Galen_LLM_Node/actions/workflows/ci.yml)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)

Docs site: <https://galenlui.github.io/Galen_LLM_Node/> · 中文用法: [README_CN.md](README_CN.md)

Local LLM nodes for ComfyUI running on [llama.cpp](https://github.com/ggml-org/llama.cpp):
prompt writing and rewriting, translation, captioning, extraction and other text work
with the GGUF models you already have. Models are discovered from
`ComfyUI/models/LLM`, and up to **10 image inputs** (each accepting a ComfyUI batch)
feed multimodal models that use an external `mmproj`.

Two nodes are registered:

| Node | Interface | Notes |
| --- | --- | --- |
| `Galen LLM Text Processor (EN)` | English | the general node, including preset system prompts read from text files |
| `本地LLM·提示词处理器（中文）` | 中文 | one connectable 系统提示词 field, a `llama.cpp 路径` field, and 输出净化 so the first output socket carries the prompt text alone |

- 新节点的中文用法（连线、参数建议、报错对照）见 [README_CN.md](README_CN.md)。
- This repository continues [ComfyUI-LLM-text-processor-MOD](https://github.com/Eklipsis/ComfyUI-LLM-text-processor-MOD), itself a modification of [ComfyUI-LLM-text-processor](https://github.com/KingManiya/ComfyUI-LLM-text-processor) v1.3.0 by [KingManiya](https://github.com/KingManiya). Licensing and upstream attribution are recorded in [NOTICE](NOTICE); what changed here is in [CHANGELOG.md](CHANGELOG.md).

## What this version adds

- **10 image inputs** (`image_1` through `image_10`) instead of a single `image` input. Each input accepts a single image or a ComfyUI image batch.
- **Connectable system prompt.** On both nodes `system_prompt` is a text box: type the prompt, or link a String / text node straight into it. On the English node the old file presets moved to `system_prompt_preset` and keep working.
- **Reuse an existing llama.cpp build** through the node's path field, `llama_setup.json` or an environment variable, in which case the plugin stores no binaries at all. Otherwise llama.cpp **b12948** (CUDA 13.5, or Vulkan) is downloaded automatically.
- **Chinese node with clean output**: reasoning and llama.cpp speed go to their own sockets, and 输出净化 strips fences, wrapping quotes and "以下是优化后的提示词：" style wrappers from the prompt output.
- New inputs are always appended last, so graphs saved before they existed keep restoring every other value in the right field.

## Token & Context Recommendations for Multiple Images

When using several image inputs, especially with reasoning-enabled models, increase your generation limits:

| Setting | Recommended Minimum |
| --- | --- |
| `max_tokens` | **4096 or 8192 and above** |
| `ctx_size` | **16384 or above** |

This is particularly important when `reasoning` is set to `on` or `auto`, because the model can spend a significant portion of the token budget on reasoning before producing the final answer.

For example, when using the [Qwen3.5-9B-Uncensored-HauhauCS-Aggressive](https://huggingface.co/HauhauCS/Qwen3.5-9B-Uncensored-HauhauCS-Aggressive) model with multiple images and reasoning enabled, a `max_tokens` of 2048 is often insufficient. Start with 4096 or 8192 and a `ctx_size` of 16384 or higher.

## Features

- Text generation and text transformation with local GGUF models
- **Up to 10 optional image inputs** for multimodal llama.cpp models that use `mmproj`
- Separate `RESPONSE` and `REASONING` outputs
- System prompt typed on the node, linked in from a text node, or loaded from a preset file
- Recursive model discovery from `ComfyUI/models/LLM`
- Automatic llama.cpp setup on Windows x64, on the CUDA 13.5 or the Vulkan backend
- Download progress logs, archive size verification and automatic retries during setup
- Size-controlled install: only the pinned llama.cpp release is kept, and the release tools this node never runs are removed after install
- Advanced llama.cpp options for users who need them
- Optional `enable_processing` toggle for switching between node processing and direct passthrough

## Supported Model Families

Works with local GGUF models for Qwen, Gemma 4, gpt-oss, and other llama.cpp-compatible families.

Common examples:

- Qwen text and vision families such as `Qwen3-VL`, `Qwen3.5`, and `Qwen3.6`
- Gemma 4 GGUF models such as `gemma-4-E2B`, `gemma-4-E4B`, `gemma-4-26b-a4b`, and `gemma-4-31b`
- OpenAI `gpt-oss-20b` and `gpt-oss-120b`

Notes:

- For image workflows, choose a matching `mmproj` file from the same model family when the GGUF release provides one.
- Gemma 4 text generation works well. Vision support depends on the specific GGUF and `mmproj` release, and can be less reliable on some Windows CUDA setups.
- In this node, `gpt-oss` is used as a text model through llama.cpp-compatible GGUF releases.

## Installation

### Git clone

Open a terminal in `ComfyUI/custom_nodes` and run:

```bash
git clone https://github.com/galenlui/Galen_LLM_Node.git
```

Portable launchers such as ComfyUI-aki use the same layout, for example
`<ComfyUI-aki-root>\ComfyUI\custom_nodes\Galen_LLM_Node`.

Restart ComfyUI. The nodes appear under:

```text
LLM Text Processor -> Galen LLM Text Processor (EN)
LLM Text Processor -> 本地LLM·提示词处理器（中文）
```

The node's module tag (the small label at the bottom of the node) reads
`Galen_LLM_Node`, which is the folder name under `custom_nodes`.

`numpy` and `Pillow` are the only python dependencies and both ship with a normal
ComfyUI install; they are listed in `requirements.txt`.

### Point the node at llama.cpp

Nothing has to be downloaded if a llama.cpp build already exists on the machine:
fill its folder in the Chinese node's `llama.cpp 路径` field, or copy
`llama_setup.example.json` to `llama_setup.json` and set `llama_dir` there. With
neither, the node downloads the pinned release on first run — see
[llama.cpp](#llamacpp). No model weights are ever downloaded.

### ComfyUI Manager

After this repository is published to the Comfy Registry it can be installed from
ComfyUI Manager as `Galen_LLM_Node`. Until then use the git clone above; the
`[tool.comfy] PublisherId` in `pyproject.toml` has to match your registry
publisher before publishing.

## Repository layout

```text
Galen_LLM_Node/
  __init__.py            registers both nodes
  nodes.py               Galen LLM Text Processor (EN)
  nodes_cn.py            本地LLM·提示词处理器（中文）
  llama_cli.py           builds the llama-cli command, runs it, parses the reply
  llama_binary.py        finds or installs llama.cpp (node field / config / download)
  folder_registry.py     models/LLM scanning, system prompt presets
  llama_setup.example.json  machine-local settings template (copy to llama_setup.json)
  tests/                 offline suite + a local-engine run, see tests/README.md
  .github/workflows/ci.yml  runs the offline tests on every push
  README.md README_CN.md CHANGELOG.md NOTICE LICENSE
  pyproject.toml requirements.txt .gitignore .gitattributes
```

`vendor/` (downloaded llama.cpp), `models/`, `__pycache__/` and `llama_setup.json`
are git-ignored, so the repository stays a few dozen kilobytes.

## llama.cpp

The node runs `llama-cli` from an official llama.cpp build. There are two ways to
get one, and the node uses the first that is available:

1. **Reuse a build already on this machine** — nothing is downloaded. Point
   `llama_dir` in `llama_setup.json` (or `LLM_TEXT_PROCESSOR_LLAMA_DIR`) at the
   folder that contains `llama-cli.exe`.
2. **Managed install** — the node downloads the pinned release into
   `vendor/llama.cpp/<tag>/<backend>/` on the first run and reuses it afterwards.

Nothing has to be installed by hand on Windows x64 (CUDA 13 or Vulkan). Other
platforms work through option 1 by pointing at any llama.cpp build for that
platform. The extension only ever deals with llama.cpp; it never downloads model
weights.

During a managed install the console shows download progress, total size and
speed, so a slow connection does not look like a freeze. Each archive is checked
against its published size before extraction, and failed downloads are retried.
Because the two CUDA archives are tracked separately, an interrupted install only
re-downloads the archive that is still missing.

### Reusing an existing build (no download)

`llama_setup.json`, next to `__init__.py`:

```json
{
  "llama_dir": "C:/Users/galen/AppData/Local/LocModelData/engines/b12855-cuda-12.4",
  "backend": "cuda",
  "tag": "b12948"
}
```

- `llama_dir` — a folder containing `llama-cli.exe` and its `ggml-*` backend
  libraries. `mtmd.dll` is needed for image inputs. While this folder is valid the
  plugin keeps **0 MB** of binaries of its own.
- `backend` and `tag` — used only when `llama_dir` is empty or unusable; they say
  which release the managed install should fetch.
- Set `llama_dir` to `""`, or `LLM_TEXT_PROCESSOR_LLAMA_DIR=""`, to go back to the
  managed download.

The folder is checked locally, with no network call, so an engine that another app
updates or removes is picked up on the next run. If it becomes unusable the node
logs the reason and falls back to the managed install instead of failing the
workflow.

### Choosing the version and the backend

The pinned managed release is **`b12948`**. Settings can come from
`llama_setup.json` or from environment variables, which win over the file. Both
are read on every run, so restarting ComfyUI is enough to apply them.

| Setting | Environment variable | Values | Default |
| --- | --- | --- | --- |
| existing llama.cpp folder | `LLM_TEXT_PROCESSOR_LLAMA_DIR` | path, or empty to disable | unset |
| release to install | `LLM_TEXT_PROCESSOR_LLAMA_TAG` | `b12948`, another tag, or `latest` | `b12948` |
| backend to install | `LLM_TEXT_PROCESSOR_BACKEND` | `cuda`, `vulkan`, `auto` | `auto` (CUDA when `nvidia-smi` exists) |

Both managed backends can live side by side. Selecting one that is not on disk
downloads it, and if that download fails the node falls back to a backend that is
already installed rather than failing the workflow.

### Disk footprint

| Setup | Download | Kept in the plugin folder |
| --- | --- | --- |
| `llama_dir` reuse | none | 0 MB |
| Managed CUDA 13.5 | ~630 MB (llama archive + cuBLAS/cudart archive) | ~1.0 GB |
| Managed Vulkan | ~36 MB | ~35 MB |

cuBLAS is the bulk of a CUDA install and `ggml-cuda.dll` needs it, which is why a
CUDA build cannot be made small. What the node does control is everything around
it:

- only the pinned release folder is kept — installing a new tag deletes the older
  `vendor/llama.cpp/*` folders and any interrupted download folder, so the plugin
  does not accumulate one copy per update;
- every archive member this node never launches (`llama-server`, `llama-bench`,
  `llama-imatrix`, `llama-quantize`, the RPC server, the example CLIs and their
  `-impl.dll` helpers) is removed right after extraction;
- `vendor/` and `llama_setup.json` are git-ignored, so the published plugin stays
  a few dozen kilobytes and each user downloads binaries at most once.

Set `GITHUB_TOKEN` (or `GH_TOKEN`) if your network hits the GitHub release API
rate limit; the installer also falls back to the public release page by itself.

## Model Placement

Put your GGUF files anywhere under:

```text
ComfyUI/models/LLM
```

Example:

```text
ComfyUI/models/LLM/My-Model/model-q4_k_m.gguf
ComfyUI/models/LLM/My-Model/mmproj-bf16.gguf
```

The `model` dropdown shows model `.gguf` files. The `mmproj` dropdown shows vision projector files and `none`.

For image workflows, choose the `mmproj` file that belongs to the selected model. You can connect up to 10 separate image inputs (`image_1` through `image_10`); each input accepts either a single image or a ComfyUI image batch. All connected images are sent together in the same llama.cpp request.

## System Prompt

`system_prompt` is a text box, and it is filled in one of three ways, in order of
precedence:

1. **Connect a text node.** Drag a String / text output onto the `system_prompt`
   input. The linked text becomes the system prompt, so a prompt that another node
   builds at run time can be fed straight in.
2. **Type it on the node.** Whatever you write in the box is used as the system
   prompt.
3. **Pick a preset file.** Leave the box empty and choose a file from
   `system_prompt_preset`.

`none` in both places runs the model without a system prompt.

Presets are plain text files in:

```text
ComfyUI/models/LLM/prompts
```

Example:

```text
ComfyUI/models/LLM/prompts/captioner.txt
```

Each top-level `.txt` file appears in the `system_prompt_preset` dropdown.

Graphs saved before the text box existed keep working: a `system_prompt` value
that is exactly a preset file name (or `none`) still loads that preset file.

## Recommended Settings

These presets are a good starting point for common models and tasks.

### Qwen

Qwen starting presets:

| Model family / use case | `reasoning` | `temperature` | `top_p` | `top_k` | `repeat_penalty` |
| --- | --- | ---: | ---: | ---: | ---: |
| Qwen3-VL Instruct | `off` | 0.7 | 0.8 | 20 | 1.0 |
| Qwen3-VL Thinking | `on` | 0.6 | 0.95 | 20 | 1.0 |
| Qwen3.5 / Qwen3.6 thinking, general tasks | `on` | 1.0 | 0.95 | 20 | 1.0 |
| Qwen3.5 / Qwen3.6 thinking, precise coding | `on` | 0.6 | 0.95 | 20 | 1.0 |
| Qwen3.5 / Qwen3.6 instruct, general tasks | `off` | 0.7 | 0.8 | 20 | 1.0 |
| Qwen3.5 / Qwen3.6 instruct, reasoning tasks | `off` | 1.0 | 1.0 | 40 | 1.0 |

Reference: [Qwen3 docs](https://github.com/QwenLM/Qwen3/blob/main/docs/source/getting_started/quickstart.md)

### Gemma 4

Gemma 4 starting preset:

| Model family / use case | `reasoning` | `temperature` | `top_p` | `top_k` | `repeat_penalty` |
| --- | --- | ---: | ---: | ---: | ---: |
| Gemma 4 `it` models, general tasks | `off` | 1.0 | 0.95 | 64 | 1.0 |
| Gemma 4 `it` models, reasoning tasks | `on` | 1.0 | 0.95 | 64 | 1.0 |
| Gemma 4 multimodal tasks | `off` | 1.0 | 0.95 | 64 | 1.0 |

Common Gemma 4 variants:

- `gemma-4-E2B`
- `gemma-4-E4B`
- `gemma-4-26b-a4b`
- `gemma-4-31b`

Gemma 4 supports configurable thinking modes across the family. For simple prompt writing, translation, captioning, and extraction, start with `reasoning=off`. For harder reasoning or coding tasks, try `reasoning=on`.

Reference:

- [Gemma 4 model overview](https://ai.google.dev/gemma/docs/core)
- [Gemma 4 E4B model card](https://huggingface.co/google/gemma-4-E4B)

### gpt-oss

gpt-oss starting preset:

| Model family / use case | `reasoning` | `temperature` | `top_p` | `top_k` | `repeat_penalty` |
| --- | --- | ---: | ---: | ---: | ---: |
| `gpt-oss-20b`, direct answers and lower-latency local tasks | `off` | 1.0 | 1.0 | 20 | 1.0 |
| `gpt-oss-20b`, reasoning-heavy tasks | `on` | 1.0 | 1.0 | 20 | 1.0 |
| `gpt-oss-120b`, general purpose and stronger reasoning | `on` | 1.0 | 1.0 | 20 | 1.0 |

Use the preset as shown. Leave the other values at default unless you already know you want different sampling.

Common gpt-oss variants:

- `gpt-oss-20b`
- `gpt-oss-120b`

OpenAI describes `gpt-oss-20b` as the lower-latency option for local or specialized use cases, and `gpt-oss-120b` as the larger option for production, general purpose, and higher-reasoning workloads.

OpenAI also documents configurable reasoning effort for `gpt-oss`. This node does not expose the native low / medium / high control directly, so the presets above use the simpler `reasoning` toggle available here: start with `off` for direct answers, and try `on` for harder reasoning tasks.

Reference: [gpt-oss docs](https://github.com/openai/gpt-oss)

## 中文节点 / Chinese node: `本地LLM·提示词处理器（中文）`

The plugin registers a second, Chinese-interface node next to the English one, aimed
at prompt-writing workflows. The English node is untouched, so existing graphs keep
loading exactly as before.

| 输入 | 说明 |
| --- | --- |
| 模型 / 视觉投影 mmproj | 和英文节点一样，扫描 `ComfyUI/models/LLM` 下的 GGUF |
| 系统提示词 | 直接填写，或把文本 / String 节点连线进来。**没有预设下拉**，这一个输入就是全部 |
| 用户提示词 | 连同图片一起送给模型的正文 |
| llama.cpp 路径 | 节点上直接填本机 llama.cpp：填包含 `llama-cli.exe` 的文件夹，或直接填 `llama-cli.exe`。留空则回落到 `llama_setup.json` / 环境变量，都没有时按版本和后端自动下载 |
| 最大输出 token / 温度 / top_p / top_k / 重复惩罚 / 上下文长度 / 思考模式 / 随机种子 / 超时（秒） | 与英文节点相同，中文标签和悬浮说明 |
| 显存策略 / GPU 层数 / CPU MoE 层数 | `auto` / `gpu_layers` / `cpu_moe_layers` / `gpu_and_cpu_moe_layers`，默认 `gpu_layers` + 99 层 |
| 输出净化 | `严格`（默认）/ `标准` / `关闭`，见下 |
| 图片1 … 图片10 | 可选图片输入，支持单图或 ComfyUI 批量 |
| 启用处理 / 附加参数 | 关闭时直接把“用户提示词”送到第一个输出口；附加参数是给 llama.cpp 的高级选项 |

三个输出口：**提示词**、**思考过程**、**性能**。第一个口只给清洗后的纯文本，可以直接
接下游生图节点：

- `标准`：去掉 think / thinking 这类思考标记、整段 ``` 代码块、以及包裹整段回答的引号（`“”` `「」` 等），并压掉多余空行；
- `严格`：在 `标准` 之上，再删掉“以下是优化后的提示词：”这种开场白行、`# 优化后的提示词` 这类标题行和结尾的“注：……”说明行。如果回答本身只有一行，就不会被删空；
- `关闭`：模型输出什么就是什么。

If a legitimate first line gets removed, switch 输出净化 back to `标准`.

## Node Inputs

| Input | Description |
| --- | --- |
| `model` | GGUF model file from `ComfyUI/models/LLM`. |
| `mmproj` | Vision projector GGUF. Required when using one or more image inputs. |
| `system_prompt` | System prompt text. Type it on the node, or connect a String / text node to this input. Used whenever it is not empty. |
| `system_prompt_preset` | Prompt preset from `models/LLM/prompts`, used when the `system_prompt` text is empty. `none` = no preset. |
| `prompt` | User prompt sent to the selected model. |
| `max_tokens` | Maximum generated tokens. |
| `temperature` | Sampling temperature. Lower values are more deterministic. |
| `top_p` | Nucleus sampling threshold. |
| `top_k` | Top-K sampling cutoff. |
| `repeat_penalty` | Penalty for repeated tokens. |
| `ctx_size` | Context window size. Larger values use more memory. |
| `memory_mode` | Advanced memory placement mode: `auto`, `gpu_layers`, `cpu_moe_layers`, or `gpu_and_cpu_moe_layers`. |
| `n_gpu_layers` | Used only in `gpu_layers` and `gpu_and_cpu_moe_layers` modes. |
| `n_cpu_moe_layers` | Used only in `cpu_moe_layers` and `gpu_and_cpu_moe_layers` modes. |
| `seed` | Random seed. Use `-1` for a random seed. |
| `timeout_seconds` | Maximum runtime before generation is stopped. |
| `reasoning` | Reasoning output mode: `auto`, `on`, or `off`. |
| `image_1` | Optional image input 1. Accepts a single image or a ComfyUI batch. |
| `image_2` | Optional image input 2. Accepts a single image or a ComfyUI batch. |
| `image_3` | Optional image input 3. Accepts a single image or a ComfyUI batch. |
| `image_4` | Optional image input 4. Accepts a single image or a ComfyUI batch. |
| `image_5` | Optional image input 5. Accepts a single image or a ComfyUI batch. |
| `image_6` | Optional image input 6. Accepts a single image or a ComfyUI batch. |
| `image_7` | Optional image input 7. Accepts a single image or a ComfyUI batch. |
| `image_8` | Optional image input 8. Accepts a single image or a ComfyUI batch. |
| `image_9` | Optional image input 9. Accepts a single image or a ComfyUI batch. |
| `image_10` | Optional image input 10. Accepts a single image or a ComfyUI batch. |
| `enable_processing` | When enabled, the node runs normally. When disabled, the node forwards `prompt` directly to `RESPONSE` and skips all model checks and llama.cpp execution. |
| `extra_args` | Optional advanced llama.cpp parameters. Leave empty for normal use. |

## Node Outputs

| Output | Description |
| --- | --- |
| `RESPONSE` | Final model response with reasoning blocks removed, or the input `prompt` when `enable_processing` is disabled. |
| `REASONING` | Extracted reasoning when present in model output. Empty when `enable_processing` is disabled. |
| `PERF` | Prompt and generation speed reported by llama.cpp. Empty when `enable_processing` is disabled. |

## Troubleshooting

### No models appear

Place at least one `.gguf` model under:

```text
ComfyUI/models/LLM
```

Then refresh or restart ComfyUI.

### Image input fails

Make sure `mmproj` is not set to `none` and that the projector belongs to the same model family as the selected GGUF model. A reused llama.cpp folder also needs its `mtmd` library (`mtmd.dll`); the node logs a warning when it is missing.

### request exceeds the available context size

The system prompt counts towards the context window, and long preset files can be several thousand tokens on their own. Raise `ctx_size` until the request fits; the llama.cpp message reports both numbers.

### llama.cpp setup fails

The console prints the build that was picked, for example:

```text
[LLM Text Processor] Using the llama.cpp build already on this machine: ...\llama-cli.exe
```

- If the configured `llama_dir` folder is wrong, the node logs the reason and falls back to the managed install instead of failing.
- For a managed install, check internet and GitHub access, then run the node again. Downloads are verified against their published size, retried, and only an archive that is still missing is fetched.
- Set `GITHUB_TOKEN` (or `GH_TOKEN`) when the GitHub release API rate limit is the problem.

### Unsupported platform

Managed downloads support Windows x64 with CUDA 13 or Vulkan. Anywhere else, point `llama_dir` in `llama_setup.json` (or `LLM_TEXT_PROCESSOR_LLAMA_DIR`) at a llama.cpp build for that platform; the node only needs its `llama-cli`.

### Out of memory

Lower `ctx_size` first. If that is not enough, use a smaller model, a smaller quant, or adjust memory placement.

### Generation takes too long

Try lowering `max_tokens`, reducing `ctx_size`, using a smaller GGUF model, or increasing `timeout_seconds`.

Use `extra_args` only if you already know which llama.cpp options your setup needs.

### Response is empty or cut off

Increase `max_tokens`. This is especially important when `reasoning` is set to `on` or `auto`, because the model can spend part of the token budget on reasoning before it reaches the final answer. When using multiple images, see the [Token & Context Recommendations](#token--context-recommendations-for-multiple-images) section above.

## Credits

- **Current repository:** [galenlui](https://github.com/galenlui) — llama.cpp b12948 / Vulkan, reuse of a local llama.cpp build, connectable system prompt, and the Chinese node with cleaned output
- **MOD it continues:** [ComfyUI-LLM-text-processor-MOD](https://github.com/Eklipsis/ComfyUI-LLM-text-processor-MOD) by [Eklipsis](https://github.com/Eklipsis) (Comfy Registry PublisherID: `stevelasmin4real`)
- **Original node:** [ComfyUI-LLM-text-processor](https://github.com/KingManiya/ComfyUI-LLM-text-processor) v1.3.0 by [KingManiya](https://github.com/KingManiya)
- [ComfyUI](https://github.com/comfyanonymous/ComfyUI)
- [llama.cpp](https://github.com/ggml-org/llama.cpp)
- [Qwen](https://github.com/QwenLM/Qwen3)
- [Gemma](https://ai.google.dev/gemma/docs)
- [gpt-oss](https://github.com/openai/gpt-oss)

## License

This project is licensed under the GNU General Public License v3.0. See [LICENSE](LICENSE) for details.
