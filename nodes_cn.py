"""Chinese-language local LLM node built on the same llama.cpp pipeline.

Differences from LLM-text-processor_MOD that the original graphs rely on:

- no preset dropdown: the system prompt is typed on the node or linked in;
- a llama.cpp path field on the node, so the engine folder is visible per graph;
- the first output is cleaned down to the prompt text itself.

New inputs are always appended at the end of the list: ComfyUI restores an
existing node's widget values by position, so inserting one in the middle would
shift every later value in graphs saved before it.
"""
from __future__ import annotations

import re

from .folder_registry import (
    NO_MMPROJ,
    full_mmproj_path,
    full_model_path,
    mmproj_options,
    model_options,
)
from .llama_binary import suggested_llama_dir
from .llama_cli import (
    MAX_LLAMA_SEED,
    build_command,
    run_llama_cli,
    split_extra_args,
)


CLEAN_MODES = ("严格", "标准", "关闭")
CLEAN_STANDARD = "标准"
CLEAN_STRICT = "严格"
CLEAN_OFF = "关闭"

THINK_TAG_RE = re.compile(
    r"<\s*(?:think|thinking|reason|reasoning|分析|思考)\s*>.*?<\s*/\s*(?:think|thinking|reason|reasoning|分析|思考)\s*>",
    re.IGNORECASE | re.DOTALL,
)
STRAY_THINK_TAG_RE = re.compile(r"<\s*/?\s*(?:think|thinking|reason|reasoning)\s*/?\s*>", re.IGNORECASE)
CODE_FENCE_RE = re.compile(r"^\s*```[^\n]*\n?(.*?)\n?\s*```\s*$", re.DOTALL)
# "以下是优化后的提示词：" / "# 优化后的提示词" style wrapper lines.
LEADING_WRAPPER_RE = re.compile(
    r"^\s*(?:#{1,6}\s*)?[^\n]{0,40}?(?:提示词|prompts?)[^\n]{0,24}?[:：]\s*$",
    re.IGNORECASE,
)
HEADING_WRAPPER_RE = re.compile(r"^\s*#{1,6}\s+[^\n]*?(?:提示词|prompts?)[^\n]*$", re.IGNORECASE)
TRAILING_NOTE_RE = re.compile(
    r"^\s*[（(]?\s*(?:注|说明|备注|解释|补充|以上|希望|提示|tips?|note)\s*[:：]?[^\n]*[)）]?\s*$",
    re.IGNORECASE,
)
QUOTE_PAIRS = (
    ('"', '"'),
    ("'", "'"),
    ("\u201c", "\u201d"),
    ("\u2018", "\u2019"),
    ("\u300c", "\u300d"),
    ("\u300e", "\u300f"),
)


def strip_code_fence(text: str) -> str:
    match = CODE_FENCE_RE.match(text.strip())
    return match.group(1).strip() if match else text


def strip_wrap_quotes(text: str) -> str:
    value = text.strip()
    while len(value) >= 2:
        for opening, closing in QUOTE_PAIRS:
            if value.startswith(opening) and value.endswith(closing):
                value = value[len(opening): len(value) - len(closing)].strip()
                break
        else:
            break
    return value


def _drop_wrapper_lines(lines: list[str]) -> list[str]:
    """Remove an opening "here is the prompt:" line and trailing notes, if any."""
    value = list(lines)
    while len(value) > 1 and not value[0].strip():
        value.pop(0)
    if len(value) > 1 and (LEADING_WRAPPER_RE.match(value[0]) or HEADING_WRAPPER_RE.match(value[0])):
        value.pop(0)
    while len(value) > 1 and TRAILING_NOTE_RE.match(value[-1].strip()):
        value.pop()
    return value


def _collapse_blank_runs(lines: list[str]) -> list[str]:
    kept: list[str] = []
    for line in lines:
        if line.strip():
            kept.append(line.rstrip())
        elif kept and kept[-1] != "":
            kept.append("")
    while kept and not kept[-1].strip():
        kept.pop()
    return kept


def clean_prompt_output(text: str, mode: str = CLEAN_STANDARD) -> str:
    """Reduce a model reply to the prompt text alone.

    标准 removes reasoning markup, ``` fences and wrapping quotes. 严格 also drops
    wrapper sentences such as "以下是优化后的提示词：" and closing notes. 关闭 only
    trims whitespace.
    """
    value = str(text or "")
    if mode == CLEAN_OFF:
        return value.strip()

    value = THINK_TAG_RE.sub("", value)
    value = STRAY_THINK_TAG_RE.sub("", value)
    value = strip_wrap_quotes(strip_code_fence(value).strip())

    lines = [line.rstrip() for line in value.splitlines()]
    if mode == CLEAN_STRICT:
        lines = _drop_wrapper_lines(lines)
    return "\n".join(_collapse_blank_runs(lines)).strip()


class LLMTextProcessorCN:
    @classmethod
    def INPUT_TYPES(cls):
        image_inputs = {
            f"image_{index}": ("IMAGE", {
                "tooltip": f"可选图片输入 {index}，支持单张图或 ComfyUI 批量图，全部一起送给 llama.cpp。",
                "display_name": f"图片{index}",
            })
            for index in range(1, 11)
        }
        return {
            "required": {
                "model": (model_options(), {
                    "tooltip": "从 ComfyUI/models/LLM 里扫描到的 GGUF 模型（mmproj 文件不在这里）。",
                    "display_name": "模型",
                }),
                "mmproj": (mmproj_options(), {
                    "default": NO_MMPROJ,
                    "tooltip": "视觉投影 GGUF。连了图片时必须选一个，且要和模型同系列。",
                    "display_name": "视觉投影 mmproj",
                }),
                "system_prompt": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "系统提示词：直接填写，或把文本/String 节点连到本输入。留空则不加系统提示词。",
                    "display_name": "系统提示词",
                }),
                "prompt": ("STRING", {
                    "default": "请根据图片内容，输出优化后的中文生图提示词。",
                    "multiline": True,
                    "tooltip": "用户提示词，和本节点连入的图片一起发送给模型。",
                    "display_name": "用户提示词",
                }),
                "llama_dir": ("STRING", {
                    "default": suggested_llama_dir(),
                    "multiline": False,
                    "tooltip": (
                        "本机 llama.cpp 位置：填包含 llama-cli.exe 的文件夹，或直接填 llama-cli.exe 路径。"
                        "留空则使用 llama_setup.json / 环境变量指定的位置，都没有时自动下载 llama.cpp。"
                    ),
                    "display_name": "llama.cpp 路径",
                    "advanced": True,
                }),
                "max_tokens": ("INT", {
                    "default": 2048,
                    "min": 1,
                    "max": 32768,
                    "tooltip": "最多生成多少 token。",
                    "display_name": "最大输出 token",
                }),
                "temperature": ("FLOAT", {
                    "default": 0.7,
                    "min": 0.0,
                    "max": 2.0,
                    "step": 0.05,
                    "tooltip": "采样温度，越小越稳定。",
                    "display_name": "温度",
                }),
                "top_p": ("FLOAT", {
                    "default": 0.8,
                    "min": 0.0,
                    "max": 1.0,
                    "step": 0.01,
                    "tooltip": "Nucleus 采样阈值。",
                    "display_name": "Top-P",
                }),
                "top_k": ("INT", {
                    "default": 20,
                    "min": 1,
                    "max": 1000,
                    "tooltip": "Top-K 采样截断。",
                    "display_name": "Top-K",
                }),
                "repeat_penalty": ("FLOAT", {
                    "default": 1.0,
                    "min": 0.0,
                    "max": 3.0,
                    "step": 0.01,
                    "tooltip": "重复惩罚。",
                    "display_name": "重复惩罚",
                }),
                "ctx_size": ("INT", {
                    "default": 16384,
                    "min": 512,
                    "max": 1048576,
                    "step": 512,
                    "tooltip": "上下文长度。系统提示词和图片都算在里面，太小会报 request exceeds the available context size。",
                    "display_name": "上下文长度",
                }),
                "memory_mode": ([
                    "auto",
                    "gpu_layers",
                    "cpu_moe_layers",
                    "gpu_and_cpu_moe_layers",
                ], {
                    "default": "gpu_layers",
                    "tooltip": "显存放置策略：auto / gpu_layers / cpu_moe_layers / gpu_and_cpu_moe_layers。",
                    "display_name": "显存策略",
                    "advanced": True,
                }),
                "n_gpu_layers": ("INT", {
                    "default": 99,
                    "min": -1,
                    "max": 999,
                    "tooltip": "仅在 gpu_layers 和 gpu_and_cpu_moe_layers 下生效：放多少层到显卡。",
                    "display_name": "GPU 层数",
                    "advanced": True,
                }),
                "n_cpu_moe_layers": ("INT", {
                    "default": 1,
                    "min": 1,
                    "max": 999,
                    "tooltip": "仅在 cpu_moe_layers 和 gpu_and_cpu_moe_layers 下生效：留多少层 MoE 在内存里。",
                    "display_name": "CPU MoE 层数",
                    "advanced": True,
                }),
                "seed": ("INT", {
                    "default": 1,
                    "min": -1,
                    "max": MAX_LLAMA_SEED,
                    "tooltip": "随机种子，-1 为随机。",
                    "display_name": "随机种子",
                }),
                "timeout_seconds": ("INT", {
                    "default": 900,
                    "min": 10,
                    "max": 3600,
                    "tooltip": "超过这个时间就中断本次生成。",
                    "display_name": "超时（秒）",
                }),
                "reasoning": (["auto", "on", "off"], {
                    "default": "off",
                    "tooltip": "是否让模型输出思考内容；思考文字会被分到第二个输出口。",
                    "display_name": "思考模式",
                }),
                "output_clean": (list(CLEAN_MODES), {
                    "default": CLEAN_STRICT,
                    "tooltip": (
                        "输出净化：严格=去掉思考标记、代码块、包裹引号，以及“以下是优化后的提示词：”这类开场白和结尾说明；"
                        "标准=只去掉标记、代码块和包裹引号；关闭=原样输出。"
                    ),
                    "display_name": "输出净化",
                }),
            },
            "optional": {
                **image_inputs,
                "enable_processing": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "关闭时不调用模型，直接把“用户提示词”原样送到第一个输出口。",
                    "display_name": "启用处理",
                    "advanced": True,
                }),
                "extra_args": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "进阶用法：附加的 llama.cpp 参数，普通使用留空。",
                    "display_name": "附加参数",
                    "advanced": True,
                }),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("提示词", "思考过程", "性能")
    OUTPUT_TOOLTIPS = (
        "清洗后的纯提示词文本，可直接接到下游生图节点。",
        "模型输出的思考内容（没有思考时为空）。",
        "llama.cpp 报告的预处理与生成速度。",
    )
    FUNCTION = "generate"
    CATEGORY = "LLM Text Processor"
    TITLE = "本地LLM·提示词处理器（中文）"
    DESCRIPTION = (
        "本地 llama.cpp 文本/多模态处理节点：系统提示词可直接填或连线，"
        "第一个输出口只给纯净的提示词文本。"
    )

    @classmethod
    def VALIDATE_INPUTS(cls, model, mmproj, system_prompt):
        return True

    def generate(
        self,
        model: str,
        mmproj: str,
        system_prompt: str,
        prompt: str,
        llama_dir: str = "",
        max_tokens: int = 2048,
        temperature: float = 0.7,
        top_p: float = 0.8,
        top_k: int = 20,
        repeat_penalty: float = 1.0,
        ctx_size: int = 16384,
        memory_mode: str = "gpu_layers",
        n_gpu_layers: int = 99,
        n_cpu_moe_layers: int = 1,
        seed: int = 1,
        timeout_seconds: int = 900,
        reasoning: str = "off",
        output_clean: str = CLEAN_STRICT,
        enable_processing: bool = True,
        extra_args: str = "",
        **image_inputs,
    ):
        if not enable_processing:
            return (str(prompt or ""), "", "")

        current_models = model_options()
        current_mmprojs = mmproj_options()

        if model not in current_models:
            raise ValueError(f"找不到模型 / model not found: {model}")

        if mmproj not in current_mmprojs:
            raise ValueError(f"找不到 mmproj / mmproj not found: {mmproj}")

        images = [
            image_inputs[f"image_{index}"]
            for index in range(1, 11)
            if image_inputs.get(f"image_{index}") is not None
        ]

        system_prompt_text = str(system_prompt or "").strip() or None
        parsed_extra_args = split_extra_args(extra_args)

        command, cleanup_paths = build_command(
            model_path=full_model_path(model),
            mmproj_path=full_mmproj_path(mmproj),
            system_prompt_text=system_prompt_text,
            images=images,
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
            repeat_penalty=repeat_penalty,
            ctx_size=ctx_size,
            memory_mode=memory_mode,
            n_gpu_layers=n_gpu_layers,
            n_cpu_moe_layers=n_cpu_moe_layers,
            seed=seed,
            reasoning=reasoning,
            extra_args=parsed_extra_args,
            llama_dir=llama_dir,
        )
        response, reasoning_text, perf = run_llama_cli(
            command=command,
            timeout_seconds=timeout_seconds,
            cleanup_paths=cleanup_paths,
        )
        return (
            clean_prompt_output(response, output_clean),
            reasoning_text,
            perf,
        )


NODE_CLASS_MAPPINGS = {"LLMTextProcessor_CN": LLMTextProcessorCN}
NODE_DISPLAY_NAME_MAPPINGS = {"LLMTextProcessor_CN": "本地LLM·提示词处理器（中文）"}
