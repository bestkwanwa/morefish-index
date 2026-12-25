#!/usr/bin/env python3
"""将 config.json 与 template.html 预渲染为纯静态 SEO 友好的 index.html。"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT_DIR = Path(__file__).resolve().parent
CONFIG_PATH = ROOT_DIR / "config.json"
TEMPLATE_PATH = ROOT_DIR / "template.html"
OUTPUT_PATH = ROOT_DIR / "index.html"

DEFAULT_FISH_LINES = [
    "咕噜咕噜…",
    "今天也要记得休息",
    "主站下次一定写完",
    "别盯着鱼看了，下面有项目",
    "摸鱼进度 +1%",
]


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def safe_json_for_script(data: object, indent: int | None = None) -> str:
    raw = json.dumps(data, ensure_ascii=False, indent=indent)
    return (
        raw.replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def validate_url(url: object, field_name: str, allowed_schemes: tuple[str, ...]) -> str:
    if not isinstance(url, str) or not url.strip():
        raise ValueError(f"{field_name} 不能为空")
    cleaned = url.strip()
    if any(ch.isspace() or ord(ch) < 32 for ch in cleaned):
        raise ValueError(f"{field_name} 不能包含空白或控制字符：{cleaned}")
    parsed = urlparse(cleaned)
    scheme = parsed.scheme.lower()
    if scheme not in allowed_schemes:
        schemes = "/".join(allowed_schemes)
        raise ValueError(f"{field_name} 协议不合法（仅允许 {schemes}）：{cleaned}")
    if scheme in ("http", "https") and not parsed.netloc:
        raise ValueError(f"{field_name} 缺少域名：{cleaned}")
    if scheme == "mailto" and not parsed.path.strip():
        raise ValueError(f"{field_name} 缺少邮箱地址：{cleaned}")
    return cleaned


def load_config() -> dict:
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"找不到配置文件：{CONFIG_PATH}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"config.json 语法错误（第 {exc.lineno} 行第 {exc.colno} 列）：{exc.msg}") from exc

    if not isinstance(data, dict):
        raise ValueError("config.json 顶层必须是 JSON 对象")
    return data


LOCK_ICON_SVG = (
    '<svg class="lock-icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<rect x="3.5" y="7.5" width="9" height="6.5" rx="1.5"/>'
    '<path d="M5.5 7.5V5.2a2.5 2.5 0 0 1 5 0v2.3"/></svg>'
)


def render_project_item(proj: dict) -> str:
    is_private = proj["private"]
    card_class = "card card--private" if is_private else "card"
    rel_attr = "noopener noreferrer nofollow" if is_private else "noopener noreferrer"

    badge_html = ""
    note_html = ""
    if is_private:
        badge_text = proj["note"] or "仅本人"
        badge_html = f'\n                    <span class="card-badge">{LOCK_ICON_SVG}{esc(badge_text)}</span>'
    elif proj["note"]:
        note_html = f'\n                  <span class="card-note">{esc(proj["note"])}</span>'

    desc_html = f'\n                  <p class="card-desc">{esc(proj["desc"])}</p>' if proj["desc"] else ""

    return (
        f"""            <li>
              <a class="{card_class}" href="{esc(proj["url"])}" target="_blank" rel="{rel_attr}">
                <div>
                  <div class="card-head">
                    <h2 class="card-title">{esc(proj["name"])}</h2>{badge_html}
                  </div>{desc_html}
                </div>
                <div class="card-right">
                  <span class="card-url">{esc(proj["host"])}</span>{note_html}
                </div>
              </a>
            </li>"""
    )


def render_projects(projects_raw: object) -> tuple[str, list[dict], list[dict], int]:
    if not isinstance(projects_raw, list):
        raise ValueError("projects 必须是数组")

    public_projects: list[dict] = []
    private_projects: list[dict] = []
    hidden_count = 0

    for idx, item in enumerate(projects_raw, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"projects[{idx - 1}] 必须是对象")
        if item.get("hidden"):
            hidden_count += 1
            continue

        is_private = item.get("private", False)
        if not isinstance(is_private, bool):
            raise ValueError(f"projects[{idx - 1}].private 必须是布尔值")

        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"projects[{idx - 1}].name 不能为空")
        name = name.strip()

        url = validate_url(item.get("url"), f"projects[{idx - 1}].url", ("http", "https"))
        host = item.get("host")
        if isinstance(host, str) and host.strip():
            display_host = host.strip()
        else:
            display_host = urlparse(url).netloc

        desc = item.get("desc")
        desc_text = desc.strip() if isinstance(desc, str) else ""

        note = item.get("note")
        note_text = note.strip() if isinstance(note, str) else ""

        record = {
            "name": name,
            "url": url,
            "host": display_host,
            "desc": desc_text,
            "note": note_text,
            "private": is_private,
        }
        if is_private:
            private_projects.append(record)
        else:
            public_projects.append(record)

    sections: list[str] = []
    show_labels = bool(public_projects and private_projects)

    if public_projects:
        label_html = '\n          <p class="section-label">公开项目</p>' if show_labels else ""
        items = "\n".join(render_project_item(p) for p in public_projects)
        sections.append(
            f"""        <section class="project-group" aria-label="公开项目">{label_html}
          <ul class="cards">
{items}
          </ul>
        </section>"""
        )

    if private_projects:
        label_html = f'\n          <p class="section-label">{LOCK_ICON_SVG}自用 · 仅本人</p>'
        items = "\n".join(render_project_item(p) for p in private_projects)
        sections.append(
            f"""        <section class="project-group" aria-label="自用项目">{label_html}
          <ul class="cards">
{items}
          </ul>
        </section>"""
        )

    return "\n\n".join(sections), public_projects, private_projects, hidden_count


def render_foot_links(links_raw: object) -> tuple[str, int]:
    if links_raw is None:
        return "", 0
    if not isinstance(links_raw, list):
        raise ValueError("site.links 必须是数组")

    anchors: list[str] = []
    for idx, link in enumerate(links_raw):
        if not isinstance(link, dict):
            raise ValueError(f"site.links[{idx}] 必须是对象")
        label = link.get("label")
        if not isinstance(label, str) or not label.strip():
            raise ValueError(f"site.links[{idx}].label 不能为空")
        url = validate_url(link.get("url"), f"site.links[{idx}].url", ("http", "https", "mailto"))
        parsed = urlparse(url)
        extra = ' target="_blank" rel="noopener noreferrer"' if parsed.scheme.lower() in ("http", "https") else ""
        anchors.append(f'              <a href="{esc(url)}"{extra}>{esc(label.strip())}</a>')

    if not anchors:
        return "", 0

    block = (
        '            <nav class="foot-links" aria-label="外部链接">\n'
        + "\n".join(anchors)
        + "\n            </nav>"
    )
    return block, len(anchors)


def build_json_ld(site_title: str, canonical_url: str, description: str, projects: list[dict]) -> str:
    list_items = []
    for pos, proj in enumerate(projects, start=1):
        entry: dict[str, object] = {
            "@type": "ListItem",
            "position": pos,
            "name": proj["name"],
            "url": proj["url"],
        }
        if proj["desc"]:
            entry["description"] = proj["desc"]
        list_items.append(entry)

    payload = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": f"{canonical_url}#website",
                "name": site_title,
                "url": canonical_url,
                "description": description,
                "inLanguage": "zh-CN",
            },
            {
                "@type": "CollectionPage",
                "@id": f"{canonical_url}#webpage",
                "url": canonical_url,
                "name": site_title,
                "description": description,
                "isPartOf": {"@id": f"{canonical_url}#website"},
                "inLanguage": "zh-CN",
                "mainEntity": {
                    "@type": "ItemList",
                    "itemListElement": list_items,
                },
            },
        ],
    }

    indented = "\n".join("    " + line for line in safe_json_for_script(payload, indent=2).splitlines())
    return indented


def replace_optional_line(html_text: str, token: str, replacement: str) -> str:
    if replacement:
        return html_text.replace(token, replacement)
    return html_text.replace(f"{token}\n", "").replace(token, "")


def build() -> None:
    cfg = load_config()
    site = cfg.get("site")
    if not isinstance(site, dict):
        raise ValueError("site 必须是对象")

    title = site.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("site.title 不能为空")
    title = title.strip()

    domain = site.get("domain", "")
    domain = domain.strip() if isinstance(domain, str) else ""

    site_url_raw = site.get("url")
    if isinstance(site_url_raw, str) and site_url_raw.strip():
        canonical_url = validate_url(site_url_raw, "site.url", ("http", "https"))
    elif domain:
        canonical_url = validate_url(f"https://{domain.rstrip('/')}/", "site.domain", ("http", "https"))
    else:
        canonical_url = "https://morefish.tech/"

    sticker = site.get("sticker", "")
    sticker = sticker.strip() if isinstance(sticker, str) else ""

    window_title = site.get("windowTitle")
    window_title = window_title.strip() if isinstance(window_title, str) and window_title.strip() else f"{title}/index.html"

    intro = site.get("intro", "")
    intro = intro.strip() if isinstance(intro, str) else ""

    footer = site.get("footer", "")
    footer = footer.strip() if isinstance(footer, str) else title

    fish = cfg.get("fish") if isinstance(cfg.get("fish"), dict) else {}
    fish_hint = fish.get("hint")
    fish_hint = fish_hint.strip() if isinstance(fish_hint, str) and fish_hint.strip() else "点一下水面试试"

    fish_lines_raw = fish.get("lines")
    if isinstance(fish_lines_raw, list) and all(isinstance(x, str) and x.strip() for x in fish_lines_raw) and fish_lines_raw:
        fish_lines = [x.strip() for x in fish_lines_raw]
    else:
        fish_lines = DEFAULT_FISH_LINES

    projects_html, public_projects, private_projects, hidden_count = render_projects(cfg.get("projects", []))
    foot_links_html, links_count = render_foot_links(site.get("links"))

    description_raw = site.get("description")
    if isinstance(description_raw, str) and description_raw.strip():
        meta_description = description_raw.strip()
    elif public_projects:
        names = "、".join(p["name"] for p in public_projects)
        meta_description = f"{title} — 个人项目导航页，收录 {names}。"
    elif intro:
        meta_description = intro
    else:
        meta_description = f"{title} — 个人项目导航页"

    page_title = f"{title} · {sticker}" if sticker else title
    sticker_html = f'            <span class="sticker">{esc(sticker)}</span>' if sticker else ""
    intro_html = f'          <p class="say">{esc(intro)}</p>' if intro else ""
    json_ld = build_json_ld(title, canonical_url, meta_description, public_projects)

    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    rendered = template
    replacements = {
        "{{PAGE_TITLE}}": esc(page_title),
        "{{META_DESCRIPTION}}": esc(meta_description),
        "{{CANONICAL_URL}}": esc(canonical_url),
        "{{SITE_TITLE}}": esc(title),
        "{{WINDOW_TITLE}}": esc(window_title),
        "{{FISH_HINT}}": esc(fish_hint),
        "{{SITE_FOOTER}}": esc(footer),
        "{{JSON_LD}}": json_ld,
        "{{FISH_LINES_JSON}}": safe_json_for_script(fish_lines),
    }
    for token, value in replacements.items():
        rendered = rendered.replace(token, value)

    rendered = replace_optional_line(rendered, "{{STICKER_HTML}}", sticker_html)
    rendered = replace_optional_line(rendered, "{{INTRO_HTML}}", intro_html)
    rendered = replace_optional_line(rendered, "{{PROJECTS_HTML}}", projects_html)
    rendered = replace_optional_line(rendered, "{{FOOT_LINKS_HTML}}", foot_links_html)

    if "{{" in rendered or "}}" in rendered:
        raise ValueError("模板渲染后仍存在未替换的占位符，请检查 template.html 与 build.py")

    OUTPUT_PATH.write_text(rendered, encoding="utf-8", newline="\n")
    print(
        f"✓ 已生成 index.html（{len(public_projects)} 个公开项目，"
        f"{len(private_projects)} 个自用项目，{hidden_count} 个隐藏项目，{links_count} 个页脚链接）"
    )


if __name__ == "__main__":
    try:
        build()
    except Exception as exc:
        print(f"✗ 构建失败：{exc}", file=sys.stderr)
        sys.exit(1)
