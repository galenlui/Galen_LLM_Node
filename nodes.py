from __future__ import annotations

from .folder_registry import (
    NO_MMPROJ,
    NO_SYSTEM_PROMPT,
    full_mmproj_path,
    full_model_path,
    mmproj_options,
    model_options,
    resolve_system_prompt,
    system_prompt_options,
)
from .llama_cli import (
    MAX_LLAMA_SEED,
    build_command,
    run_llama_cli,
    split_extra_args,
)


class LLMTextProcessor:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (model_options(), {
                    "tooltip": "GGUF model loaded from ComfyUI/models/LLM. mmproj files are hidden from this list.",
                }),
                "mmproj": (mmproj_options(), {
                    "default": NO_MMPROJ,
                    "tooltip": "Vision projector GGUF. Required when one or more images are connected.",
                }),
                "system_prompt": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "System prompt text. Type it here, or connect a String / text node to this input. Leave it empty to use the preset file selected at the bottom of the node.",
                }),
                "prompt": ("STRING", {
                    "default": "Describe this image in detail.",
                    "multiline": True,
                    "dynamicPrompts": True,
                    "tooltip": "User prompt sent to the selected model.",
                }),
                "max_tokens": ("INT", {
                    "default": 2048,
                    "min": 1,
                    "max": 32768,
                    "tooltip": "Maximum number of tokens to generate.",
                }),
                "temperature": ("FLOAT", {
                    "default": 0.7,
                    "min": 0.0,
                    "max": 2.0,
                    "step": 0.05,
                    "tooltip": "Sampling temperature. Lower is more deterministic.",
                }),
                "top_p": ("FLOAT", {
                    "default": 0.8,
                    "min": 0.0,
                    "max": 1.0,
                    "step": 0.01,
                    "tooltip": "Nucleus sampling threshold.",
                }),
                "top_k": ("INT", {
                    "default": 20,
                    "min": 1,
                    "max": 1000,
                    "tooltip": "Top-K sampling cutoff.",
                }),
                "repeat_penalty": ("FLOAT", {
                    "default": 1.0,
                    "min": 0.0,
                    "max": 3.0,
                    "step": 0.01,
                    "tooltip": "Penalty applied to repeated tokens.",
                }),
                "ctx_size": ("INT", {
                    "default": 8192,
                    "min": 512,
                    "max": 1048576,
                    "step": 512,
                    "tooltip": "Context window size in tokens. Use a value supported by the selected GGUF; larger context uses more VRAM.",
                }),
                "memory_mode": ([
                    "auto",
                    "gpu_layers",
                    "cpu_moe_layers",
                    "gpu_and_cpu_moe_layers",
                ], {
                    "default": "auto",
                    "tooltip": "Advanced memory placement mode: auto, gpu_layers, cpu_moe_layers, or gpu_and_cpu_moe_layers.",
                    "advanced": True,
                }),
                "n_gpu_layers": ("INT", {
                    "default": 99,
                    "min": -1,
                    "max": 999,
                    "tooltip": "Used only in gpu_layers and gpu_and_cpu_moe_layers modes. Number of model layers to place on the GPU.",
                    "advanced": True,
                }),
                "n_cpu_moe_layers": ("INT", {
                    "default": 1,
                    "min": 1,
                    "max": 999,
                    "tooltip": "Used only in cpu_moe_layers and gpu_and_cpu_moe_layers modes. Number of MoE layers to keep on the CPU.",
                    "advanced": True,
                }),
                "seed": ("INT", {
                    "default": 1,
                    "min": -1,
                    "max": MAX_LLAMA_SEED,
                    "tooltip": "Random seed. Use -1 for a random seed.",
                }),
                "timeout_seconds": ("INT", {
                    "default": 300,
                    "min": 10,
                    "max": 3600,
                    "tooltip": "Maximum time to wait before generation is stopped.",
                }),
                "reasoning": (["auto", "on", "off"], {
                    "default": "off",
                    "tooltip": "Reasoning output mode.",
                }),
            },
            "optional": {
                "image_1": ("IMAGE", {
                    "tooltip": "Optional image input 1. A single image or ComfyUI batch is passed to llama.cpp.",
                }),
                "image_2": ("IMAGE", {
                    "tooltip": "Optional image input 2. A single image or ComfyUI batch is passed to llama.cpp.",
                }),
                "image_3": ("IMAGE", {
                    "tooltip": "Optional image input 3. A single image or ComfyUI batch is passed to llama.cpp.",
                }),
                "image_4": ("IMAGE", {
                    "tooltip": "Optional image input 4. A single image or ComfyUI batch is passed to llama.cpp.",
                }),
                "image_5": ("IMAGE", {
                    "tooltip": "Optional image input 5. A single image or ComfyUI batch is passed to llama.cpp.",
                }),
                "image_6": ("IMAGE", {
                    "tooltip": "Optional image input 6. A single image or ComfyUI batch is passed to llama.cpp.",
                }),
                "image_7": ("IMAGE", {
                    "tooltip": "Optional image input 7. A single image or ComfyUI batch is passed to llama.cpp.",
                }),
                "image_8": ("IMAGE", {
                    "tooltip": "Optional image input 8. A single image or ComfyUI batch is passed to llama.cpp.",
                }),
                "image_9": ("IMAGE", {
                    "tooltip": "Optional image input 9. A single image or ComfyUI batch is passed to llama.cpp.",
                }),
                "image_10": ("IMAGE", {
                    "tooltip": "Optional image input 10. A single image or ComfyUI batch is passed to llama.cpp.",
                }),
                "enable_processing": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "When enabled, run normal node processing. When disabled, forward the input prompt directly as RESPONSE.",
                    "advanced": True,
                }),
                "extra_args": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "Optional advanced llama.cpp parameters. Leave empty for normal use.",
                }),
                # Declared last on purpose: ComfyUI restores an existing node's
                # widgets_values by position, so a new widget placed in the middle
                # would shift every value after it in graphs saved before it
                # existed. Appending keeps old graphs loading unchanged.
                "system_prompt_preset": (system_prompt_options(), {
                    "default": NO_SYSTEM_PROMPT,
                    "tooltip": "System prompt preset from ComfyUI/models/LLM/prompts. Used only when the system_prompt text is empty. A system_prompt value that names one of these files still loads it.",
                }),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("RESPONSE", "REASONING", "PERF")
    OUTPUT_TOOLTIPS = (
        "Final model response with reasoning blocks removed.",
        "Extracted reasoning when present in model output.",
        "llama.cpp prompt and generation speed.",
    )
    FUNCTION = "generate"
    CATEGORY = "LLM Text Processor"
    TITLE = "Galen LLM Text Processor (EN)"

    @classmethod
    def VALIDATE_INPUTS(
        cls,
        model,
        mmproj,
        system_prompt,
    ):
        return True

    def generate(
        self,
        model: str,
        mmproj: str,
        system_prompt: str,
        prompt: str,
        max_tokens: int,
        temperature: float,
        top_p: float,
        top_k: int,
        repeat_penalty: float,
        ctx_size: int,
        memory_mode: str,
        n_gpu_layers: int,
        n_cpu_moe_layers: int,
        seed: int,
        timeout_seconds: int,
        reasoning: str,
        image_1=None,
        image_2=None,
        image_3=None,
        image_4=None,
        image_5=None,
        image_6=None,
        image_7=None,
        image_8=None,
        image_9=None,
        image_10=None,
        system_prompt_preset: str = NO_SYSTEM_PROMPT,
        enable_processing: bool = True,
        extra_args: str = "",
    ):
        if not enable_processing:
            return (prompt, "", "")

        current_models = model_options()
        current_mmprojs = mmproj_options()

        if model not in current_models:
            raise ValueError(f"Model not found: {model}")

        if mmproj not in current_mmprojs:
            raise ValueError(f"mmproj not found: {mmproj}")

        # Text typed on the node, or linked from a text node, wins over the
        # preset dropdown. A value that is exactly a preset file name still
        # loads that file, so graphs saved before the text input existed keep
        # working unchanged.
        system_prompt_text = resolve_system_prompt(system_prompt, system_prompt_preset)

        model_path = full_model_path(model)
        mmproj_path = full_mmproj_path(mmproj)
        parsed_extra_args = split_extra_args(extra_args)

        images = [
            img for img in [
                image_1, image_2, image_3, image_4, image_5,
                image_6, image_7, image_8, image_9, image_10,
            ]
            if img is not None
        ]

        command, cleanup_paths = build_command(
            model_path=model_path,
            mmproj_path=mmproj_path,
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
        )
        response, reasoning_text, perf = run_llama_cli(
            command=command,
            timeout_seconds=timeout_seconds,
            cleanup_paths=cleanup_paths,
        )
        return (response, reasoning_text, perf)


NODE_CLASS_MAPPINGS = {"LLMTextProcessor_MOD": LLMTextProcessor}
NODE_DISPLAY_NAME_MAPPINGS = {"LLMTextProcessor_MOD": "Galen LLM Text Processor (EN)"}
