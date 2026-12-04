"""Guards the widget order rule: ComfyUI restores an existing node's widgets_values
by position, so new inputs must be appended and never inserted in the middle.

Checks both nodes against the input list of the previous release. No GPU, no network.
"""
import sys

import comfy_stub

package = comfy_stub.load_plugin()
nodes_en = comfy_stub.module_of(package, "nodes")
nodes_cn = comfy_stub.module_of(package, "nodes_cn")

WIDGET_TYPES = {"STRING", "INT", "FLOAT", "BOOLEAN"}


def widget_names(class_def):
    defs = class_def.INPUT_TYPES()
    names = []
    for group in ("required", "optional"):
        for name, info in defs[group].items():
            kind = info[0]
            if isinstance(kind, list):
                names.append(name)
            elif isinstance(kind, str) and any(part in WIDGET_TYPES for part in kind.split(",")):
                names.append(name)
    return names


# The input list of the release this repo started from. Anything the old node had
# must stay at the same index in the new node.
OLD_EN_WIDGETS = [
    "model", "mmproj", "system_prompt", "prompt", "max_tokens", "temperature", "top_p",
    "top_k", "repeat_penalty", "ctx_size", "memory_mode", "n_gpu_layers", "n_cpu_moe_layers",
    "seed", "timeout_seconds", "reasoning", "enable_processing", "extra_args",
]

en_widgets = widget_names(nodes_en.LLMTextProcessor)
failures = []

for index, name in enumerate(OLD_EN_WIDGETS):
    if en_widgets[index] != name:
        failures.append(f"English node index {index}: was {name}, now {en_widgets[index]}")

added_en = [name for name in en_widgets[len(OLD_EN_WIDGETS):]]
print("English node widgets:", len(en_widgets))
print("  appended at the end:", added_en)

cn_widgets = widget_names(nodes_cn.LLMTextProcessorCN)
print("Chinese node widgets:", len(cn_widgets))
print("  ", cn_widgets)

if "system_prompt_preset" in cn_widgets:
    failures.append("Chinese node must not expose system_prompt_preset")
for name in ("system_prompt", "llama_dir", "output_clean"):
    if name not in cn_widgets:
        failures.append(f"Chinese node is missing {name}")
if [name for name in cn_widgets if name.startswith("image_") and name != "image_1"] and \
        cn_widgets.index("image_1") < cn_widgets.index("llama_dir"):
    failures.append("image inputs of the Chinese node must stay after the scalar inputs")

for name in ("提示词", "思考过程", "性能"):
    if name not in nodes_cn.LLMTextProcessorCN.RETURN_NAMES:
        failures.append(f"Chinese node output {name} missing")

# Old graphs that picked a preset file must still resolve it through the text box.
folder_registry = comfy_stub.module_of(package, "folder_registry")
if folder_registry.resolve_system_prompt("none", "none") is not None:
    failures.append("none must mean no system prompt")
if folder_registry.resolve_system_prompt("", "none") is not None:
    failures.append("empty text plus none must mean no system prompt")
if folder_registry.resolve_system_prompt("直接输入的文本", "none") != "直接输入的文本":
    failures.append("typed text must win over the preset")
presets = folder_registry.system_prompt_options()
if len(presets) > 1:
    preset_name = presets[1]
    resolved = folder_registry.resolve_system_prompt(preset_name, "none")
    if not resolved:
        failures.append(f"preset file name {preset_name} must still load as a preset")
    else:
        print(f"  old graph preset {preset_name} resolves to {len(resolved)} characters")
else:
    print("  no preset files under models/LLM/prompts on this machine, skipped that case")

for failure in failures:
    print("FAIL:", failure)
print(f"\nwidget order check: {'FAILED' if failures else 'OK'}")
sys.exit(1 if failures else 0)
