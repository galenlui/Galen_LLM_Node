---
layout: default
title: Galen_LLM_Node
---

# Galen_LLM_Node

ComfyUI 本地 LLM 节点，跑在本机 llama.cpp 上：**提示词改写 / 扩写、图片描述、翻译、信息抽取**，
最多 10 个图片输入（多模态 `mmproj`），第一个输出口只给**纯净提示词正文**。

| 项目 | 说明 |
| --- | --- |
| 英文节点 | `Galen LLM Text Processor (EN)` — 带预设系统提示词文件 |
| 中文节点 | `本地LLM·提示词处理器（中文）` — 单一可连线的 `系统提示词`、节点内 `llama.cpp 路径`、`输出净化` |
| 底层 | llama.cpp `b12948`（CUDA 13.5 / Vulkan），或直接复用机器上已有的 llama.cpp |
| 体积 | 仓库约 123 KB，零二进制；权重自行放入 `ComfyUI/models/LLM` |
| 授权 | GPL-3.0-or-later，衍生自 KingManiya 的 ComfyUI-LLM-text-processor |

## 安装

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/galenlui/Galen_LLM_Node.git
```

重启 ComfyUI，节点在分类 `LLM Text Processor` 下。只有 `numpy` 和 `pillow` 两个依赖，
ComfyUI 自带，无需额外安装。

## 快速开始（3 步）

1. `模型` 里选一个 `ComfyUI/models/LLM` 下的 GGUF（新放入的模型按 `F5` 刷新）
2. `用户提示词` 写要它做的事；需要系统提示词就把文本 / String 节点连到 `系统提示词`，或直接填写
3. 运行，取 `提示词` 输出口接下游。`输出净化` 默认「严格」，会去掉思考标记、``` 代码块、包裹引号，
   以及“以下是优化后的提示词：”这类开场白和结尾说明

llama.cpp 位置：`llama.cpp 路径` 填包含 `llama-cli.exe` 的文件夹（也可直接填 exe）；
留空则回落到 `llama_setup.json` / 环境变量，都没有时自动下载。

## 文档

- [README_CN.md 中文使用说明](https://github.com/galenlui/Galen_LLM_Node/blob/main/README_CN.md) — 连线方法、`输出净化` 三档、16 GB 显存参数建议、报错对照
- [README.md (English)](https://github.com/galenlui/Galen_LLM_Node#readme) — 功能、llama.cpp 版本与后端选择、磁盘占用
- [CHANGELOG](https://github.com/galenlui/Galen_LLM_Node/blob/main/CHANGELOG.md) ·
  [tests/](https://github.com/galenlui/Galen_LLM_Node/tree/main/tests) ·
  [CI 状态](https://github.com/galenlui/Galen_LLM_Node/actions)

## Comfy Registry

发布到 [registry.comfy.org](https://registry.comfy.org) 后即可用 ComfyUI Manager 安装，
或：

```bash
comfy node install galen-llm-node
```
