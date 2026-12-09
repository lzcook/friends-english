"""把使用说明、跟读方法和 12 个场景文档合并成一个可离线阅读的网页 site/index.html。
依赖 pandoc（brew install pandoc）。
用法：python3 scripts/build_html.py
"""
import html
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCENES = ROOT / "docs" / "scenes"
OUT = ROOT / "site" / "index.html"

PROTOCOL = re.compile(r"<!-- TUTOR_PROTOCOL:BEGIN -->.*?<!-- TUTOR_PROTOCOL:END -->\n*", re.S)
ANSWER_SECTIONS = ("### 理解题", "### 练习", "### 回译测验")


def repo_url():
    try:
        url = subprocess.run(["git", "remote", "get-url", "origin"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ""
    return re.sub(r"\.git$", "", url.replace("git@github.com:", "https://github.com/"))


def hide_answers(md):
    """理解题、练习、回译测验里，"——" 之后和"（参考：……）"包起来，网页上点一下才显示。"""
    out, in_answers = [], False
    for line in md.splitlines():
        if line.startswith("#"):
            in_answers = line.startswith(ANSWER_SECTIONS)
        elif in_answers:
            line = re.sub(r"^(\s*\d+\. .*?) —— (.+)$", r'\1 <span class="ans">\2</span>', line)
            line = re.sub(r"（(参考：.+?)）", r'<span class="ans">\1</span>', line)
        out.append(line)
    return "\n".join(out)


def section(sid, title, md, cls="doc"):
    return f'<section class="{cls}" id="{sid}" data-title="{html.escape(title)}">\n\n{md}\n\n</section>\n'


def build_markdown():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    url = repo_url()
    if url:
        readme = readme.replace("](../../issues)", f"]({url}/issues)")
    intro = readme.split("\n## 12 个场景")[0]
    usage = (SCENES / "README.md").read_text(encoding="utf-8")
    usage = usage.split("\n## 维护")[0]
    intro = intro.replace("](docs/shadowing.md)", "](#shadowing)")
    usage = usage.replace("](../shadowing.md)", "](#shadowing)")
    parts = [
        section("intro", "课程介绍", intro),
        section("usage", "使用说明", usage),
        section("shadowing", "跟读与发音", (ROOT / "docs" / "shadowing.md").read_text(encoding="utf-8")),
    ]
    for doc in sorted(SCENES.glob("[0-9][0-9]-*.md")):
        md = PROTOCOL.sub("", doc.read_text(encoding="utf-8"))
        title = md.splitlines()[0].lstrip("# ").strip()
        parts.append(section(f"scene-{doc.name[:2]}", title, hide_answers(md), "doc scene"))
    protocol = (SCENES / "_tutor_protocol.md").read_text(encoding="utf-8")
    protocol = protocol.replace("## 给 AI 导师的指令（请先读完这一节再开始）",
                                "# 附录：AI 导师规则\n\n每份场景文档开头都嵌入了这份规则，把场景文档整份发给 AI 即可。")
    parts.append(section("protocol", "附录：AI 导师规则", protocol))
    return "\n".join(parts)


def main():
    body = subprocess.run(["pandoc", "-f", "gfm", "-t", "html5", "--wrap=none"],
                          input=build_markdown(), capture_output=True, text=True, check=True).stdout
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(TEMPLATE.replace("{{BODY}}", body), encoding="utf-8")
    print(f"已生成：{OUT.relative_to(ROOT)}（{OUT.stat().st_size // 1024} KB）")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:,">
<title>跟着《老友记》学英语：生活对话与雅思口语</title>
<style>
:root {
  --bg: #faf8f4; --panel: #ffffff; --ink: #1d1b22; --muted: #6b6676; --line: #e6e1d8;
  --accent: #5b4b8a; --accent-soft: #efeaf8; --stress: #b4441c; --stress-soft: #fbeee6;
  --ok: #2f7d4f; --code: #f3f0ea;
  --sans: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Segoe UI", sans-serif;
  --serif: "Iowan Old Style", "Charter", Georgia, "Songti SC", serif;
  --mono: "SF Mono", Menlo, Consolas, monospace;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #17161b; --panel: #201f26; --ink: #e9e6ef; --muted: #9a95a6; --line: #34323d;
    --accent: #b4a6e6; --accent-soft: #2c2840; --stress: #f0a37c; --stress-soft: #3a261d;
    --ok: #6cc391; --code: #2a2932;
  }
}
* { box-sizing: border-box; }
html { scroll-padding-top: 64px; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 16px/1.75 var(--sans); }
a { color: var(--accent); }

/* 布局 */
.topbar { position: fixed; inset: 0 0 auto 0; height: 52px; display: flex; align-items: center; gap: 12px;
  padding: 0 16px; background: color-mix(in srgb, var(--bg) 88%, transparent); backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--line); z-index: 20; }
.topbar .brand { font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.topbar .spacer { flex: 1; }
.topbar button, .topbar select { font: 13px var(--sans); color: var(--ink); background: var(--panel);
  border: 1px solid var(--line); border-radius: 6px; padding: 5px 10px; cursor: pointer; }
.topbar button[aria-pressed="true"] { background: var(--accent); border-color: var(--accent); color: var(--bg); }
.topbar label { font-size: 13px; color: var(--muted); display: flex; align-items: center; gap: 6px; }
#menuBtn { display: none; }
nav.toc { position: fixed; top: 52px; bottom: 0; left: 0; width: 270px; overflow-y: auto;
  padding: 16px 12px 40px; border-right: 1px solid var(--line); background: var(--bg); z-index: 10; }
nav.toc a { display: flex; justify-content: space-between; gap: 8px; padding: 4px 10px; border-radius: 6px;
  color: var(--ink); text-decoration: none; font-size: 14px; }
nav.toc a:hover { background: var(--accent-soft); }
nav.toc a.active { background: var(--accent-soft); color: var(--accent); font-weight: 600; }
nav.toc .sub { display: none; margin: 2px 0 6px 10px; border-left: 1px solid var(--line); }
nav.toc .group.open .sub { display: block; }
nav.toc .sub a { font-size: 13px; color: var(--muted); }
nav.toc .sub a.done::after { content: "已完成"; font-size: 11px; color: var(--ok); }
nav.toc .count { font-size: 11px; color: var(--muted); font-weight: 400; }
main { margin-left: 270px; padding: 72px 32px 120px; }
.doc { max-width: 780px; margin: 0 auto 72px; }

/* 正文 */
h1 { font-size: 30px; line-height: 1.3; margin: 0 0 16px; padding-top: 24px; border-top: 3px solid var(--accent); }
h2 { font-size: 22px; margin: 48px 0 12px; padding-bottom: 6px; border-bottom: 1px solid var(--line); }
h3 { font-size: 17px; margin: 28px 0 8px; color: var(--accent); }
blockquote { margin: 12px 0; padding: 8px 16px; background: var(--accent-soft); border-left: 3px solid var(--accent);
  border-radius: 0 6px 6px 0; color: var(--ink); }
blockquote p { margin: 4px 0; }
hr { border: 0; height: 0; margin: 40px 0; }
table { border-collapse: collapse; width: 100%; margin: 12px 0; font-size: 14.5px; }
th, td { border: 1px solid var(--line); padding: 6px 10px; text-align: left; vertical-align: top; }
th { background: var(--code); }
code { font: 0.88em var(--mono); background: var(--code); padding: 1px 5px; border-radius: 4px; }
pre { background: var(--code); padding: 12px 14px; border-radius: 8px; overflow-x: auto; line-height: 1.5; }
pre code { background: none; padding: 0; }
li { margin: 3px 0; }

/* 语域标签 */
code.tag { font: 600 11px var(--sans); text-transform: uppercase; letter-spacing: .04em; padding: 2px 7px; border-radius: 99px; }
code.tag-neutral { background: #e3f1e8; color: #23683f; }
code.tag-informal { background: #fdf0d8; color: #8a5a0b; }
code.tag-slang { background: #f6e1e1; color: #93302f; }
@media (prefers-color-scheme: dark) {
  code.tag-neutral { background: #1f3a2a; color: #8fd5aa; }
  code.tag-informal { background: #3d311a; color: #f0c674; }
  code.tag-slang { background: #3e2223; color: #f0a0a0; }
}

/* 表达卡片 */
.expr { background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: 4px 18px 8px; margin: 14px 0; }
.expr > p:first-child { font-size: 17px; margin: 10px 0 4px; }
.expr > p:first-child strong { font-family: var(--serif); }
.expr ul { margin: 0; padding-left: 20px; font-size: 15px; }

/* 原剧片段 */
.dialog { background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: 10px 6px; margin: 12px 0;
  font: 16.5px/1.6 var(--serif); }
.dialog .ln { display: grid; grid-template-columns: 92px 1fr; gap: 10px; padding: 4px 10px; border-radius: 6px; }
.dialog .ln.say { cursor: pointer; }
.dialog .ln.say:hover { background: var(--accent-soft); }
.dialog .ln.playing { background: var(--stress-soft); }
.dialog .spk { font: 600 13px/1.9 var(--sans); color: var(--accent); text-align: right; }
.dialog .dir { grid-column: 1 / -1; color: var(--muted); font-style: italic; font-size: 14.5px; padding-left: 112px; }
.dialog .txt i { color: var(--muted); font-size: .9em; }
.dialog .hint { font: 12px var(--sans); color: var(--muted); text-align: right; padding: 0 10px; }

/* 跟读 */
.shadow { background: var(--panel); border: 1px solid var(--line); border-left: 4px solid var(--stress); border-radius: 10px;
  padding: 6px 18px 8px; margin: 14px 0; }
.shadow .orig { display: flex; gap: 10px; align-items: baseline; font: 17px/1.6 var(--serif); margin: 8px 0 4px; }
.shadow .orig .label { font: 600 12px var(--sans); color: var(--stress); white-space: nowrap; }
.shadow .anno { font: 18px/1.9 var(--serif); letter-spacing: .01em; margin: 2px 0 6px; padding: 6px 12px;
  background: var(--stress-soft); border-radius: 8px; }
.shadow .anno b { color: var(--stress); font-weight: 700; }
.shadow .anno .bar { color: var(--muted); padding: 0 4px; }
.shadow .anno .link { color: var(--accent); }
.shadow .anno .tone { color: var(--accent); font-weight: 700; }
.shadow ul { margin: 0; padding-left: 20px; font-size: 15px; }
.play { flex: none; width: 28px; height: 28px; border-radius: 50%; border: 1px solid var(--line); background: var(--bg);
  color: var(--stress); cursor: pointer; display: inline-grid; place-items: center; padding: 0; vertical-align: middle; }
.play:hover { background: var(--stress-soft); }
.play svg { width: 14px; height: 14px; }

/* 答案 */
.ans { background: var(--code); color: transparent; border-radius: 4px; padding: 0 4px; cursor: pointer;
  text-shadow: 0 0 9px var(--muted); transition: color .15s, text-shadow .15s; }
.ans::before { content: "答案 "; font-size: 12px; color: var(--muted); text-shadow: none; }
.ans.show, body.show-ans .ans { color: var(--ink); text-shadow: none; }
.ans.show::before, body.show-ans .ans::before { content: ""; }

/* 完成打卡 */
.done-box { float: right; font: 13px var(--sans); color: var(--muted); display: flex; align-items: center; gap: 6px;
  margin-top: 6px; cursor: pointer; user-select: none; }
.done-box input { accent-color: var(--ok); width: 16px; height: 16px; }

@media (max-width: 900px) {
  #menuBtn { display: inline-block; }
  nav.toc { transform: translateX(-100%); transition: transform .2s; box-shadow: 4px 0 24px rgba(0,0,0,.12); }
  body.nav-open nav.toc { transform: none; }
  main { margin-left: 0; padding: 68px 16px 100px; }
  .dialog .ln { grid-template-columns: 1fr; gap: 0; }
  .dialog .spk { text-align: left; }
  .dialog .dir { padding-left: 10px; }
  .topbar { gap: 6px; padding: 0 8px; }
  .topbar .brand { display: none; }
  .topbar button { white-space: nowrap; padding: 5px 8px; }
  .topbar label { font-size: 0; }
  .topbar label input { width: 80px; }
  .topbar select { max-width: 96px; }
}
@media print {
  .topbar, nav.toc, .play, .done-box, .dialog .hint { display: none !important; }
  main { margin: 0; padding: 0; }
  .ans { color: var(--ink); text-shadow: none; }
  .doc { page-break-before: always; }
}
</style>
</head>
<body>
<header class="topbar">
  <button id="menuBtn" type="button">目录</button>
  <span class="brand">跟着《老友记》学英语</span>
  <span class="spacer"></span>
  <button id="ansBtn" type="button" aria-pressed="false">显示全部答案</button>
  <label class="tts">语速 <input id="rate" type="range" min="0.5" max="1.2" step="0.05" value="0.9"></label>
  <select id="voice" class="tts" title="朗读声音"></select>
</header>
<nav class="toc" id="toc"></nav>
<main id="main">
{{BODY}}
</main>
<script>
(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const store = {
    get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} },
  };
  const ICON = '<svg viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M3 6h2.5L9 3v10L5.5 10H3z"/><path d="M11 5.5a3.5 3.5 0 0 1 0 5" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>';

  /* 朗读：浏览器自带语音合成 */
  const synth = window.speechSynthesis;
  let voices = [];
  const rate = $('#rate'), voiceSel = $('#voice');
  rate.value = store.get('rate') || rate.value;
  rate.addEventListener('change', () => store.set('rate', rate.value));
  function loadVoices() {
    voices = synth.getVoices().filter(v => /^en[-_]/i.test(v.lang));
    voices.sort((a, b) => (b.lang === 'en-US') - (a.lang === 'en-US'));
    const saved = store.get('voice');
    voiceSel.innerHTML = voices.map((v, i) =>
      `<option value="${i}" ${v.name === saved ? 'selected' : ''}>${v.name} (${v.lang})</option>`).join('');
  }
  voiceSel.addEventListener('change', () => store.set('voice', (voices[voiceSel.value] || {}).name || ''));
  function speak(text, el) {
    if (!synth) return;
    synth.cancel();
    $$('.playing').forEach(x => x.classList.remove('playing'));
    const u = new SpeechSynthesisUtterance(text);
    u.lang = 'en-US';
    u.rate = parseFloat(rate.value);
    const v = voices[voiceSel.value];
    if (v) u.voice = v;
    if (el) { el.classList.add('playing'); u.onend = u.onerror = () => el.classList.remove('playing'); }
    synth.speak(u);
  }
  if (synth) { loadVoices(); synth.onvoiceschanged = loadVoices; }
  else $$('.tts').forEach(x => x.style.display = 'none');
  const playBtn = (text, el) => {
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'play'; b.title = '朗读'; b.innerHTML = ICON;
    b.addEventListener('click', e => { e.stopPropagation(); speak(text, el); });
    return synth ? b : document.createTextNode('');
  };
  const esc = s => s.replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
  const clean = s => s.replace(/\([^)]*\)/g, ' ').replace(/\s+/g, ' ').trim();

  /* 原剧片段：拆成逐行对话，点一行朗读一行 */
  $$('pre.text').forEach(pre => {
    const box = document.createElement('div');
    box.className = 'dialog';
    pre.textContent.split('\n').filter(l => l.trim()).forEach(line => {
      const ln = document.createElement('div');
      const m = line.match(/^([A-Z][\w .'&\/-]{0,30}?):\s*(.*)$/);
      if (m) {
        ln.className = 'ln say';
        ln.innerHTML = '<span class="spk"></span><span class="txt"></span>';
        ln.firstChild.textContent = m[1];
        ln.lastChild.innerHTML = esc(m[2]).replace(/\([^)]*\)/g, '<i>$&</i>');
        ln.addEventListener('click', () => speak(clean(m[2]), ln));
      } else {
        ln.className = 'ln';
        ln.innerHTML = '<span class="dir"></span>';
        ln.firstChild.textContent = line;
      }
      box.appendChild(ln);
    });
    if (synth) box.insertAdjacentHTML('beforeend', '<div class="hint">点击台词可朗读（机器语音，仅作节奏参考）</div>');
    pre.replaceWith(box);
  });

  /* 语域标签 */
  $$('code').forEach(c => {
    const t = c.textContent.trim();
    if (['neutral', 'informal', 'slang'].includes(t)) c.classList.add('tag', 'tag-' + t);
  });

  /* 本课表达：每条做成卡片 */
  $$('h3').filter(h => h.textContent.startsWith('本课表达')).forEach(h => {
    let el = h.nextElementSibling;
    while (el && !/^H[1-3]$/.test(el.tagName)) {
      const next = el.nextElementSibling;
      if (el.tagName === 'P' && /^\d+\.\s/.test(el.textContent)) {
        const card = document.createElement('div');
        card.className = 'expr';
        el.before(card);
        card.appendChild(el);
        if (next && next.tagName === 'UL') { card.appendChild(next); el = card.nextElementSibling; continue; }
      }
      el = next;
    }
  });

  /* 跟读：原句 + 朗读按钮 + 高亮标注 */
  $$('p').filter(p => /^跟读 \d：/.test(p.textContent)).forEach(p => {
    const label = p.querySelector('strong').textContent;
    const text = p.textContent.replace(/^跟读 \d：/, '').trim();
    const card = document.createElement('div');
    card.className = 'shadow';
    p.before(card);
    const orig = document.createElement('div');
    orig.className = 'orig';
    orig.innerHTML = `<span class="label">${label}</span><span class="t"></span>`;
    orig.lastChild.textContent = text;
    orig.prepend(playBtn(text, card));
    card.appendChild(orig);
    p.remove();
    let el = card.nextElementSibling;
    if (el && el.tagName === 'P' && el.querySelector('code')) {
      const anno = document.createElement('div');
      anno.className = 'anno';
      anno.innerHTML = esc(el.textContent)
        .replace(/\bI'[A-Z]+|[A-Z]{2,}/g, '<b>$&</b>')
        .replace(/\|/g, '<span class="bar">|</span>')
        .replace(/‿/g, '<span class="link">‿</span>')
        .replace(/↘↗|↗|↘/g, '<span class="tone">$&</span>');
      card.appendChild(anno);
      el.remove();
      el = card.nextElementSibling;
    }
    if (el && el.tagName === 'UL') card.appendChild(el);
  });

  /* 表达卡：英文一栏默认遮住，用来自测 */
  $$('h2').filter(h => h.textContent.startsWith('表达卡')).forEach(h => {
    const table = h.nextElementSibling;
    if (table && table.tagName === 'TABLE')
      $$('tbody td:nth-child(2)', table).forEach(td => { td.innerHTML = `<span class="ans">${td.innerHTML}</span>`; });
  });

  /* 答案：点一下显示 */
  document.addEventListener('click', e => {
    const a = e.target.closest('.ans');
    if (a) a.classList.toggle('show');
  });
  const ansBtn = $('#ansBtn');
  ansBtn.addEventListener('click', () => {
    const on = document.body.classList.toggle('show-ans');
    ansBtn.setAttribute('aria-pressed', on);
    ansBtn.textContent = on ? '隐藏答案' : '显示全部答案';
  });

  /* 目录 + 学习进度 */
  const toc = $('#toc');
  const links = new Map();
  function refreshCounts() {
    $$('section.scene').forEach(sec => {
      const boxes = $$('.done-box input', sec);
      const n = boxes.filter(b => b.checked).length;
      const c = $(`a[href="#${sec.id}"] .count`, toc);
      if (c) c.textContent = `${n}/${boxes.length}`;
    });
  }
  $$('section.doc').forEach(sec => {
    const group = document.createElement('div');
    group.className = 'group';
    const top = document.createElement('a');
    top.href = '#' + sec.id;
    top.innerHTML = '<span></span>' + (sec.classList.contains('scene') ? '<span class="count"></span>' : '');
    top.firstChild.textContent = sec.dataset.title;
    group.appendChild(top);
    links.set(sec.id, top);
    const sub = document.createElement('div');
    sub.className = 'sub';
    $$('h2', sec).forEach((h, i) => {
      h.id = `${sec.id}-${i + 1}`;
      const a = document.createElement('a');
      a.href = '#' + h.id;
      a.textContent = h.textContent.replace(/（第 \d 天）/, '');
      sub.appendChild(a);
      links.set(h.id, a);
      if (sec.classList.contains('scene') && /^(场景点|结业日)/.test(h.textContent)) {
        const key = 'done:' + h.id;
        const lab = document.createElement('label');
        lab.className = 'done-box';
        lab.innerHTML = '<input type="checkbox"> 已完成';
        const box = lab.firstChild;
        box.checked = store.get(key) === '1';
        a.classList.toggle('done', box.checked);
        box.addEventListener('change', () => {
          store.set(key, box.checked ? '1' : '0');
          a.classList.toggle('done', box.checked);
          refreshCounts();
        });
        h.prepend(lab);
      }
    });
    if (sub.children.length) group.appendChild(sub);
    toc.appendChild(group);
  });
  refreshCounts();

  const menuBtn = $('#menuBtn');
  menuBtn.addEventListener('click', () => document.body.classList.toggle('nav-open'));
  toc.addEventListener('click', e => { if (e.target.closest('a')) document.body.classList.remove('nav-open'); });

  /* 滚动时高亮当前位置 */
  const targets = $$('section.doc, section.doc h2');
  let ticking = false;
  function spy() {
    ticking = false;
    let cur = null;
    for (const t of targets) { if (t.getBoundingClientRect().top < 120) cur = t; else if (t.tagName === 'H2') break; }
    const sec = cur ? (cur.tagName === 'SECTION' ? cur : cur.closest('section')) : targets[0];
    $$('.active', toc).forEach(a => a.classList.remove('active'));
    $$('.group', toc).forEach(g => g.classList.toggle('open', g.firstChild === links.get(sec.id)));
    const a = links.get(cur && cur.tagName === 'H2' ? cur.id : sec.id);
    if (a) a.classList.add('active');
  }
  window.addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(spy); } }, { passive: true });
  if (location.hash) { const t = document.getElementById(decodeURIComponent(location.hash.slice(1))); if (t) t.scrollIntoView(); }
  spy();
})();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
