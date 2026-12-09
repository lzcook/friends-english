"""把 docs/scenes/_tutor_protocol.md 嵌入每个场景文档的 TUTOR_PROTOCOL 标记之间。
可重复运行：修改导师规则后再跑一次即可同步到所有场景文档。
用法：python3 scripts/embed_protocol.py
"""
import re
from pathlib import Path

SCENES = Path(__file__).resolve().parent.parent / "docs" / "scenes"
BEGIN, END = "<!-- TUTOR_PROTOCOL:BEGIN -->", "<!-- TUTOR_PROTOCOL:END -->"
BLOCK = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END), re.S)

protocol = (SCENES / "_tutor_protocol.md").read_text(encoding="utf-8").strip()
for doc in sorted(SCENES.glob("[0-9][0-9]-*.md")):
    text = doc.read_text(encoding="utf-8")
    if BEGIN not in text:
        print(f"跳过（无标记）：{doc.name}")
        continue
    doc.write_text(BLOCK.sub(lambda _: f"{BEGIN}\n{protocol}\n{END}", text), encoding="utf-8")
    print(f"已更新：{doc.name}")
