"""Unit test for the 输出净化 rules of the Chinese node. No GPU, no network."""
import sys

import comfy_stub

package = comfy_stub.load_plugin()
nodes_cn = comfy_stub.module_of(package, "nodes_cn")

STRICT = nodes_cn.CLEAN_STRICT
STANDARD = nodes_cn.CLEAN_STANDARD
OFF = nodes_cn.CLEAN_OFF

cases = [
    ("fence + wrapping quotes",
     "```markdown\n\u201c这是一段纯净的中文提示词：夕阳、海边、逆光。\u201d\n```",
     STRICT,
     "这是一段纯净的中文提示词：夕阳、海边、逆光。"),
    ("opening line and trailing note",
     "以下是优化后的提示词：\n\n夕阳下的海岸线，逆光人像，35mm。\n\n注：以上参数可按需要调整。",
     STRICT,
     "夕阳下的海岸线，逆光人像，35mm。"),
    ("markdown heading wrapper",
     "# 优化后的提示词\n\n复古胶片质感，暖色调，街道夜景。",
     STRICT,
     "复古胶片质感，暖色调，街道夜景。"),
    ("thinking tags inside a fence",
     "```\n<thinking>先想一下</thinking>\n冷色调，雪原，广角。\n```",
     STRICT,
     "冷色调，雪原，广角。"),
    ("standard keeps the opening line",
     "以下是优化后的提示词：\n\n冷色调，雪原，广角。",
     STANDARD,
     "以下是优化后的提示词：\n\n冷色调，雪原，广角。"),
    ("off keeps everything",
     "```text\n冷色调。\n```",
     OFF,
     "```text\n冷色调。\n```"),
    ("single line reply is never emptied",
     "请严格遵循以下指令优化您的提示词：",
     STRICT,
     "请严格遵循以下指令优化您的提示词："),
    ("blank runs collapse",
     "第一段。\n\n\n\n\n第二段。",
     STRICT,
     "第一段。\n\n第二段。"),
    ("corner bracket quotes",
     "\u300c冷色调，雪原，广角。\u300d",
     STRICT,
     "冷色调，雪原，广角。"),
    ("list body survives strict mode",
     "以下是提示词：\n\n- 主体：海边少女\n- 光线：逆光\n- 构图：35mm\n\n注：可按需修改。",
     STRICT,
     "- 主体：海边少女\n- 光线：逆光\n- 构图：35mm"),
]

failures = 0
for name, raw, mode, expected in cases:
    got = nodes_cn.clean_prompt_output(raw, mode)
    if got != expected:
        failures += 1
        print(f"FAIL {name} [{mode}]\n  expected: {expected!r}\n  got     : {got!r}")
    else:
        print(f"ok   {name} [{mode}]")

print(f"\n{len(cases) - failures}/{len(cases)} cleaning cases passed")
sys.exit(1 if failures else 0)
