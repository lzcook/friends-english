"""从中英文剧本 md 中提取英文部分，按场景编号，输出：
- data/s01/eXX.md：英文剧本，每个场景带编号 [S01E01-03]
- data/s01/scene_index.tsv：场景索引（编号、台词行数、场景描述、开头台词）
用法：python3 scripts/extract_scenes.py <剧本目录> <输出目录>
"""
import re
import sys
from pathlib import Path

CJK = re.compile(r"[一-鿿]")
SCENE = re.compile(r"^\[Scene[:：]?\s*(.*)\]?$", re.I)
HYPERLINK = re.compile(r'HYPERLINK "[^"]*"(?:\s*\\+l\s*"[^"]*")?\s*')
DIALOG = re.compile(r"^(?:\*\*)?([A-Z][\w .'&/-]{0,40}?)(?:\*\*)?:(?:\*\*)?\s*(.*)$")


def english_part(text):
    lines = text.splitlines()
    out = []
    for i, line in enumerate(lines):
        if i > 0 and CJK.search(line):
            break
        out.append(line)
    return out


def main(src, dst):
    src, dst = Path(src), Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    index = ["scene_id\tlines\tdescription\tfirst_line"]
    for f in sorted(src.glob("*.md")):
        ep = f.name[:3]
        sid_prefix = f"S{ep[0].zfill(2)}E{ep[1:]}"
        lines = english_part(f.read_text(encoding="utf-8"))
        title = lines[0].strip("* ")
        out = [f"# {title}", ""]
        scene_no, scene = 0, None

        def open_scene(desc):
            nonlocal scene_no, scene
            if scene:
                index.append("\t".join([scene["id"], str(scene["n"]), scene["desc"], scene["first"]]))
            scene_no += 1
            scene = {"id": f"{sid_prefix}-{scene_no:02d}", "n": 0, "desc": desc, "first": ""}
            out.extend(["", f"## [{scene['id']}] {desc}", ""])

        for raw in lines[1:]:
            line = HYPERLINK.sub("", raw).strip()
            if not line:
                continue
            m = SCENE.match(line)
            if m:
                open_scene(m.group(1).rstrip("]").strip())
                continue
            if scene is None:
                open_scene("(opening)")
            if line in ("Commercial Break", "Opening Credits", "Closing Credits", "End"):
                continue
            d = DIALOG.match(line)
            if d and not line.startswith("("):
                speaker, said = d.group(1).strip(), d.group(2).strip()
                out.append(f"{speaker}: {said}")
                scene["n"] += 1
                if not scene["first"]:
                    scene["first"] = f"{speaker}: {said}"[:90]
            else:
                out.append(line.replace("**", ""))
        if scene:
            index.append("\t".join([scene["id"], str(scene["n"]), scene["desc"], scene["first"]]))
        (dst / f"e{ep[1:]}.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    (dst / "scene_index.tsv").write_text("\n".join(index) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
