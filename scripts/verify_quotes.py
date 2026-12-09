"""校验场景文档中"原剧片段"的台词是否逐字出自剧本，跟读句是否出自本课片段、
标注是否和原句逐词一致，并检查文档结构。
用法：python3 scripts/verify_quotes.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCENES = ROOT / "docs" / "scenes"
DATA = ROOT / "data" / "s01"

CLIP = re.compile(r"### 原剧片段（(S01E\d\d-\d\d)[^）]*）\s*```text\n(.*?)```", re.S)
SHADOW = re.compile(r"^\*\*跟读 \d\*\*：(.+)\n\n`([^`]+)`", re.M)


def norm(s):
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("**", "").replace("*", "")
    return re.sub(r"\s+", " ", s).strip()


def letters(s):
    return re.sub(r"[^a-z]", "", s.lower())


def check_shadow(text):
    """每个场景点：3 句跟读，原句出自本场景点的片段，标注去掉符号后和原句逐字母一致。"""
    problems = []
    sections = re.split(r"^## 场景点 ", text, flags=re.M)[1:]
    for i, sec in enumerate(sections, 1):
        sec = sec.split("\n## ")[0]
        clip = " ".join(body for _, body in CLIP.findall(sec))
        if "### 跟读训练" not in sec:
            problems.append(f"场景点 {i} 缺少：### 跟读训练")
            continue
        items = SHADOW.findall(sec.split("### 跟读训练")[1])
        if len(items) != 3:
            problems.append(f"场景点 {i} 跟读句数为 {len(items)}，应为 3")
        for orig, anno in items:
            if norm(orig) not in norm(clip):
                problems.append(f"场景点 {i} 跟读句不在本课片段中：{orig[:60]}")
            if letters(orig) != letters(anno):
                problems.append(f"场景点 {i} 标注和原句不一致：{anno[:60]}")
            if not re.search(r"\bI'[A-Z]+|[A-Z]{2,}", anno):
                problems.append(f"场景点 {i} 标注没有重读音节：{anno[:60]}")
    return problems


def check(doc):
    text = doc.read_text(encoding="utf-8")
    problems = []
    # 结构检查
    points = re.findall(r"^## 场景点 \d", text, re.M)
    if len(points) != 4:
        problems.append(f"场景点数量为 {len(points)}，应为 4")
    for head in ("## 本单元发音重点", "## 结业日", "## 表达卡", "<!-- TUTOR_PROTOCOL:BEGIN -->"):
        if head not in text:
            problems.append(f"缺少：{head}")
    quiz = text.split("### 回译测验")[-1].split("###")[0] if "### 回译测验" in text else ""
    n_quiz = len(re.findall(r"^\d+\. ", quiz, re.M))
    if n_quiz != 15:
        problems.append(f"回译测验题数为 {n_quiz}，应为 15")
    problems += check_shadow(text)
    # 台词检查
    clips = CLIP.findall(text)
    if len(clips) < 4:
        problems.append(f"只识别到 {len(clips)} 个原剧片段")
    for scene_id, body in clips:
        ep = DATA / f"e{scene_id[4:6]}.md"
        source = norm(ep.read_text(encoding="utf-8"))
        for line in body.splitlines():
            line = line.strip()
            if not line or line.startswith(("(", "[", "（")):
                continue
            for seg in re.split(r"\.\.\.|…", line):
                seg = norm(seg)
                if len(seg) < 12:
                    continue
                if seg not in source:
                    problems.append(f"[{scene_id}] 未在剧本中找到：{seg[:80]}")
    return problems


def main():
    total = 0
    for doc in sorted(SCENES.glob("[0-9][0-9]-*.md")):
        problems = check(doc)
        total += len(problems)
        print(f"{'OK ' if not problems else 'ERR'} {doc.name}")
        for p in problems:
            print(f"    {p}")
    print(f"\n共 {total} 个问题")


if __name__ == "__main__":
    main()
