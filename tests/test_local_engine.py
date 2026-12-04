"""Runs both nodes against a real GGUF on this machine.

Needs a llama.cpp build (llama_setup.json / LLM_TEXT_PROCESSOR_LLAMA_DIR) and at
least one model under ComfyUI/models/LLM; it prints a skip line when either is
missing. Everything else in this folder runs without a GPU.
"""
import re
import sys

import numpy as np

import comfy_stub

package = comfy_stub.load_plugin()
nodes_en = comfy_stub.module_of(package, "nodes")
nodes_cn = comfy_stub.module_of(package, "nodes_cn")
llama_binary = comfy_stub.module_of(package, "llama_binary")
folder_registry = comfy_stub.module_of(package, "folder_registry")

llama_dir = llama_binary.suggested_llama_dir()
model, mmproj = comfy_stub.find_gguf_pair()
if not llama_dir:
    print("skip: no usable llama.cpp folder (set llama_dir in llama_setup.json)")
    sys.exit(0)
if not model:
    print(f"skip: no GGUF model found under {comfy_stub.MODELS_DIR / 'LLM'}")
    sys.exit(0)

print(f"llama.cpp: {llama_dir}")
print(f"model    : {model}")
print(f"mmproj   : {mmproj or '(none)'}")

PERF_RE = re.compile(r"Prompt:.*t/s.*Generation:.*t/s")
failures = []


def expect(condition, message):
    if not condition:
        failures.append(message)
        print("FAIL:", message)
    else:
        print("ok  :", message)


params = dict(
    model=model,
    mmproj="none",
    system_prompt="你是提示词优化助手。只输出优化后的中文提示词正文，不要解释，不要前后缀。",
    prompt="把这句话扩写成中文生图提示词：海边日落，一个人。",
    max_tokens=96,
    temperature=0.7,
    top_p=0.8,
    top_k=20,
    repeat_penalty=1.0,
    ctx_size=8192,
    memory_mode="gpu_layers",
    n_gpu_layers=16,
    n_cpu_moe_layers=1,
    seed=2026,
    timeout_seconds=900,
    reasoning="off",
    extra_args="",
)

cn_node = nodes_cn.LLMTextProcessorCN()
prompt_out, reasoning_out, perf_out = cn_node.generate(llama_dir=llama_dir, **params)
print("\n提示词   :", repr(prompt_out))
print("思考过程 :", repr(reasoning_out[:80]))
print("性能     :", perf_out)
expect(bool(prompt_out), "the Chinese node returned prompt text")
expect("```" not in prompt_out, "prompt output has no code fence")
expect(not prompt_out.startswith("以下是"), "prompt output has no opening sentence")
expect(not prompt_out.startswith("#"), "prompt output has no markdown heading")
expect(PERF_RE.search(perf_out) is not None, "perf output carries the llama.cpp speeds")

en_node = nodes_en.LLMTextProcessor()
en_params = {k: v for k, v in params.items() if k not in ("system_prompt", "max_tokens")}
en_prompt, _, en_perf = en_node.generate(
    **en_params,
    system_prompt="用一句话回答。",
    system_prompt_preset="none",
    max_tokens=48,
)
print("\nRESPONSE :", repr(en_prompt))
expect(bool(en_prompt), "the English node returned text")
expect("```" not in en_prompt, "the English node prompt output is clean")

passthrough = en_node.generate(**{**params, "prompt": "直接透传", "enable_processing": False})
expect(passthrough == ("直接透传", "", ""), "enable_processing=False forwards the prompt")

try:
    cn_node.generate(**{**params, "max_tokens": 8}, llama_dir="C:/Windows")
    failures.append("a bad llama.cpp path did not raise")
except RuntimeError as error:
    expect("llama.cpp" in str(error), "a bad llama.cpp path raises a readable error")

if mmproj:


    class FakeImage:
        """Stands in for a ComfyUI IMAGE tensor: (H, W, C) float32 in 0..1."""

        def __init__(self, array):
            self._array = array

        def dim(self):
            return 3

        def detach(self):
            return self

        def cpu(self):
            return self

        def numpy(self):
            return self._array

        def __getitem__(self, key):
            return FakeImage(self._array[key])

    ramps = np.zeros((336, 336, 3), dtype=np.float32)
    ramps[..., 0] = np.linspace(0.0, 1.0, 336, dtype=np.float32)[None, :]
    ramps[..., 1] = np.linspace(1.0, 0.0, 336, dtype=np.float32)[:, None]
    ramps[:168, :168, 2] = 1.0

    vision_prompt, _, vision_perf = cn_node.generate(
        **{**params, "mmproj": mmproj, "ctx_size": 8192, "max_tokens": 64},
        llama_dir=llama_dir,
        image_1=FakeImage(ramps),
    )
    print("\nvision   :", repr(vision_prompt), vision_perf)
    expect(bool(vision_prompt), "image input through mmproj returned text")

else:
    print("\nskip: no model + mmproj pair, image path not exercised")

for failure in failures:
    print("FAIL:", failure)
print(f"\nlocal engine run: {'FAILED' if failures else 'OK'}")
sys.exit(1 if failures else 0)
