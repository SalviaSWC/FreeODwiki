import os
import re
import shutil
import stat
import subprocess
import sys
import chardet
from pathlib import Path
 
# import 生成sitemap
# 生成sitemap.generate_sitemap(source_dir, url)

MKDOCS_YML = r"""
site_name: FreeODwiki——可自由编辑的开源Overdose百科 
site_url: https://freeodwiki.org
site_author: FreeODwiki贡献者们
site_description: FreeODwiki是一个开源项目，旨在让每一位ODer都能有效地获取和分享有关Overdose和精神活性物质的信息，并在减少上述事物对ODer造成的伤害的同时，为上述事物提供一个独特的视角。  # 站点描述
docs_dir: src  # 你的 Markdown 文件夹路径（相对路径或绝对路径）
site_dir: site

use_directory_urls: false

validation:
  nav:
    omitted_files: ignore
  links:
    not_found: ignore
    anchors: ignore
    absolute_links: ignore
    unrecognized_links: ignore

repo_name: SalviaSWC/FreeODwiki
repo_url: https://github.com/SalviaSWC/FreeODwiki

extra_css:
  - css/extra.css
  - css/external_link_icon.css
  - https://unpkg.com/katex@0/dist/katex.min.css

extra_javascript:
  - js/extra.js
  - js/pagefind-search.js
  - js/katex.js
  - https://unpkg.com/katex@0/dist/katex.min.js
  - https://unpkg.com/katex@0/dist/contrib/auto-render.min.js

plugins:
 - awesome-nav
 - glightbox
 #  - optimize

markdown_extensions:
  - abbr
  - admonition
  - attr_list
  - def_list
  - footnotes
  - md_in_html
  - material.extensions.preview:
      configurations:
        - targets:
            include:
              - 药物/*
              - 药效/*
              - 文档/*
  - pymdownx.arithmatex:
      generic: true
  - pymdownx.betterem:
      smart_enable: underscore  # 星号不做 smart 处理，否则紧贴中文的 **粗体** 无法渲染
  - pymdownx.snippets
  - pymdownx.blocks.caption
  - pymdownx.critic
  - pymdownx.caret
  - pymdownx.details
#  - pymdownx.emoji:
#      emoji_generator: !!python/name:material.extensions.emoji.to_svg
#      emoji_index: !!python/name:material.extensions.emoji.twemoji
  - pymdownx.highlight:
      anchor_linenums: true
      line_spans: __span
      pygments_lang_class: true
  - pymdownx.inlinehilite
  - pymdownx.keys
  - pymdownx.magiclink:
      normalize_issue_symbols: true
      repo_url_shorthand: true
      user: SalviaSWC
      repo: FreeODwiki
  - pymdownx.mark
  - pymdownx.smartsymbols
  - pymdownx.superfences:
      custom_fences:
        - name: mermaid
          class: mermaid
          format: !!python/name:pymdownx.superfences.fence_code_format
  - pymdownx.tabbed:
      alternate_style: true
      slugify: !!python/object/apply:pymdownx.slugs.slugify {}
  - pymdownx.tasklist:
      custom_checkbox: true
  - pymdownx.tilde
#   - pymdownx.slugs:
#       slugify: !!python/object/apply:pymdownx.slugs.slugify {}
  - toc:
      slugify: !!python/object/apply:pymdownx.slugs.slugify {} # Unicode 支持
      permalink: true # 各级标题锚点
  
theme:
  language: zh
  name: material
  custom_dir: overrides
  favicon: 文件/FreeODwiki2.png
  logo: 文件/FreeODwiki2.png

  features:
    - navigation.top
    - navigation.path # 显示路径（二级目录之后显示）
    - navigation.tabs # 导航顶栏（一级目录）
    - navigation.tabs.sticky # 固定导航顶栏，下滑不消失
    - navigation.indexes # 目录索引页，开启后自动绑定 index.md
    - content.tooltips
    - content.footnote.tooltips
    - content.code.copy
  
  palette:

    # Palette toggle for automatic mode
    - media: "(prefers-color-scheme)"
      toggle:
        icon: material/brightness-auto
        name: Switch to light mode

    # Palette toggle for light mode
    - media: "(prefers-color-scheme: light)"
      scheme: default 
      toggle:
        icon: material/brightness-7
        name: Switch to dark mode

    # Palette toggle for dark mode
    - media: "(prefers-color-scheme: dark)"
      scheme: slate
      toggle:
        icon: material/brightness-4
        name: Switch to system preference
"""
#!/usr/bin/env python3


ROOT = Path(__file__).resolve().parents[2]
# BACKUP_DIR_NAME = "backup_encoding"

def detect_encoding(b: bytes):
    r = chardet.detect(b)
    return (r.get("encoding") or "").upper()

def convert_file(p: Path):
    b = p.read_bytes()
    try:
        b.decode("utf-8")
        return False, "utf-8"
    except Exception:
        pass
    enc = detect_encoding(b) or "GBK"
    # 备份
    # dest = backup_root / p.relative_to(ROOT)
    # dest.parent.mkdir(parents=True, exist_ok=True)
    # shutil.copy2(p, dest)
    # 解码并写回 UTF-8
    try:
        text = b.decode(enc, errors="replace")
    except Exception:
        text = b.decode(enc, errors="ignore")
    p.write_text(text, encoding="utf-8")
    return True, enc

def convert_non_utf8_files(root_dir: Path = ROOT):
    # backup_root = ROOT / BACKUP_DIR_NAME
    md_files = [p for p in root_dir.rglob("*.md") if ".git" not in p.parts]
    converted = []
    for p in md_files:
        changed, enc = convert_file(p)
        if changed:
            converted.append((str(p), enc))
    if converted:
        print(f"Converted {len(converted)} non-UTF-8 .md files to UTF-8.")
    else:
        print("No non-UTF-8 .md files found.")


# ── 辅助函数 ──
def remove_readonly(func, path, exc_info):
    """当遇到权限问题时，去掉只读属性再重试"""
    err = exc_info[1] if isinstance(exc_info, tuple) else exc_info
    if isinstance(err, PermissionError):
        try:
            # 去掉只读属性（给写权限）
            os.chmod(path, stat.S_IWRITE)
            # 再尝试一次删除
            func(path)
            return
        except Exception:
            pass
    # 如果不是权限问题，或者改权限也失败，就抛出原错误
    raise err


def rmtree_safe(path: Path):
    """兼容 Python 3.12+ 与旧版本的跨平台目录清理"""
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=remove_readonly)
    else:
        shutil.rmtree(path, onerror=remove_readonly)


DEFAULT_EXCLUDED_TOP_LEVEL = {
    ".git",
    ".github",
    ".gitignore",
    ".venv",
    "venv",
    "_pages_build",
    "build_pages.py",
    "overrides",
    "requirements-pages.txt",
}

DEFAULT_EXCLUDED_REL_PATHS = {
    # 超过 Cloudflare Pages 单文件 25 MiB 限制的 LaTeX 源码与 PDF，以及合并/提示词草稿（.nav.yml 中均已忽略）
    Path("文档") / "药物使用者圣经" / "tex",
    Path("文档") / "药物使用者圣经" / "combined.md",
    Path("文档") / "药物使用者圣经" / "prompt.md",
}


def make_copy_ignore(source_path: Path, target_path: Path):
    source_resolved = source_path.resolve()
    target_resolved = target_path.resolve()
    excluded_abs = {(source_resolved / rel).resolve() for rel in DEFAULT_EXCLUDED_REL_PATHS}

    def _ignore(current_dir: str, names: list[str]) -> set[str]:
        current_path = Path(current_dir).resolve()
        ignored: set[str] = set()
        for name in names:
            if name == "__pycache__":
                ignored.add(name)
                continue
            child = (current_path / name).resolve()
            if current_path == source_resolved and name in DEFAULT_EXCLUDED_TOP_LEVEL:
                ignored.add(name)
                continue
            if child == target_resolved or child in excluded_abs:
                ignored.add(name)
                continue
        return ignored

    return _ignore


def is_external(link: str) -> bool:
    """判断是否为外部链接（http/https/mailto/data 等）"""
    link = link.strip()
    return link.startswith(("http://", "https://", "mailto:", "data:", "//"))


def resolve_target_path(
    current_file: Path, link_path: str, docs_root: Path
) -> Path | None:
    """解析链接目标的真实源文件路径（返回 None 表示外部链接或无效）"""
    # 去除 #anchor 和 ?query
    clean_path = link_path.split("#")[0].split("?")[0].strip()
    if is_external(clean_path):
        return None

    # Markdown 中的 \/ 和 Windows 反斜杠都按站点根相对链接处理，
    # 避免被 pathlib 解析为当前驱动器或 UNC 网络路径。
    clean_path = clean_path.replace("\\/", "/")
    if clean_path.startswith(("/", "\\")):
        # 根相对链接：从 docs_root 开始
        target = (docs_root / clean_path.lstrip("/\\")).resolve(strict=False)
    else:
        # 相对链接（包括 ./ ../）
        target = (current_file.parent / clean_path).resolve(strict=False)

    return target


def remove_dead_links_in_file(
    filepath: Path, docs_root: Path
) -> tuple[bool, str]:
    """移除死链接：图片整段删除，文本链接保留文字"""
    try:
        content = filepath.read_text(encoding="utf-8")
    except Exception as e:
        return False, f"读取失败: {e}"

    original = content

    # 1. 处理图片链接 ![alt](path)
    def replace_image(match: re.Match):
        # alt = match.group(1)
        link = match.group(2)
        target = resolve_target_path(filepath, link, docs_root)
        if target is None:  # 外部链接，保留
            return match.group(0)
        if target.exists():
            return match.group(0)  # 存在，保留
        # 不存在 → 完全移除整段图片语法
        # print(f"    ✗ 移除死图片: {link}")
        return ""

    content = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", replace_image, content)

    # 2. 处理文本链接 [text](path)
    def replace_text(match: re.Match):
        text = match.group(1)
        link = match.group(2)
        target = resolve_target_path(filepath, link, docs_root)
        if target is None:  # 外部链接，保留
            return match.group(0)
        if target.suffix == ".pdf":
            return match.group(0)
        if target.exists():
            return match.group(0)  # 存在，保留
        # 不存在 → 只保留文字，去除链接
        # print(f"    ✗ 移除死文本链接: {link} （保留文字: {text}）")
        return text

    content = re.sub(
        r"(?<!\!)\[([^\]]+)\]\(([^)]+)\)", replace_text, content
    )  # (?<!\!) 避免匹配图片

    if content == original:
        return True, "无死链接变更"

    try:
        filepath.write_text(content, encoding="utf-8")
        return True, "死链接已处理"
    except Exception as e:
        return False, f"写入失败: {e}"


def replace_md_to_html_in_file(filepath: Path) -> tuple[bool, str]:
    """只替换剩余（有效）链接中的 .md → .html"""
    try:
        content = filepath.read_text(encoding="utf-8")
    except Exception as e:
        return False, f"读取失败: {e}"

    # 只替换链接中的 .md → .html（包括 #anchor）
    new_content = re.sub(
        r"\]\(([^)#\s]*?\.md)(#[^)]*)?\)",
        lambda m: f"]({m.group(1)[:-3]}.html{m.group(2) or ''})",
        content,
    )

    if new_content == content:
        return True, "无 .md 链接变更"

    try:
        filepath.write_text(new_content, encoding="utf-8")
        return True, "已替换 .md → .html"
    except Exception as e:
        return False, f"写入失败: {e}"


# ── 主处理流程 ──
def process_src_folder(src_path: Path, target_dir: str) -> bool:
    if not src_path.exists():
        print("错误：src/ 目录不存在")
        return False

    md_files = list(src_path.rglob("*.md"))
    if not md_files:
        print("src/ 中未找到 .md 文件")
        return True

    print(f"找到 {len(md_files)} 个 .md 文件，开始处理...")

    processed = 0
    for md_file in md_files:
        # rel_path = md_file.relative_to(target_dir)
        # print(f"处理文件: {rel_path}")

        # 步骤1：移除死链接（图片删除、文本保留文字）
        ok, msg = remove_dead_links_in_file(md_file, src_path)

        # 步骤2：替换剩余链接 .md → .html
        ok, msg = replace_md_to_html_in_file(md_file)

        processed += 1

    print(f"全部处理完成（{processed} 个文件）")
    return True


def build_mkdocs(target_dir: str, dirty=False, capture_output=True):
    args = [sys.executable, "-m", "mkdocs", "build"]
    if dirty:
        args.append("--dirty")

    print(f"开始运行 {' '.join(args)}...")

    result = subprocess.run(
        args,
        capture_output=capture_output,
        text=True,
        cwd=target_dir,
    )
    if result.returncode != 0:
        print(f"mkdocs build 失败({result.returncode})：")
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(result.stderr)
        return False
    else:
        print("mkdocs build 成功")
        return True


def install_dependencies(skip=False, requirements_path: Path | None = None):
    if skip:
        print("...依赖安装已被跳过")
        return True

    req_path = requirements_path or (ROOT / "requirements.txt")
    if not req_path.exists():
        print(f"错误：找不到依赖文件：{req_path}")
        return False

    print(f"检查并安装依赖：{req_path}")
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", str(req_path)]
    )
    if result.returncode != 0:
        print("依赖安装失败，请检查网络连接和 Python 环境。")
        return False

    print("依赖已准备完成")
    return True


def start_server(target_dir: str):
    site_path = Path(target_dir) / "site"
    if not site_path.exists():
        print("错误：site/ 目录不存在（build 可能失败）")
        return

    print("\n启动本地服务器：http://localhost:8000")
    print("按 Ctrl+C 停止服务器")
    os.chdir(site_path)
    subprocess.run(
        [sys.executable, "-m", "http.server", "8000"], cwd=str(site_path)
    )


def build_pagefind_index(site_dir: Path, capture_output: bool = False) -> bool:
    """使用 Pagefind (Extended 中文分词版) 为静态站点生成按需分片加载的搜索索引。"""
    args = [
        sys.executable,
        "-m",
        "pagefind",
        "--site",
        str(site_dir),
        "--exclude-selectors",
        ".headerlink, script, style, .katex-mathml",
        "--max-fragments",
        "1000",
        "--force-language",
        "zh",
    ]
    print(f"开始构建 Pagefind 分片搜索索引：{' '.join(args)}...")
    result = subprocess.run(
        args,
        capture_output=capture_output,
        text=True,
    )
    if result.returncode != 0:
        print(f"Pagefind 索引构建失败({result.returncode})：")
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(result.stderr)
        return False
    print("Pagefind 分片搜索索引构建成功")
    return True


def render_mkdocs_yml(site_url: str | None = None) -> str:
    if not site_url:
        return MKDOCS_YML
    return re.sub(
        r"^site_url:\s*.*$",
        f"site_url: {site_url.rstrip('/')}",
        MKDOCS_YML,
        count=1,
        flags=re.MULTILINE,
    )


def build_site(
    source_dir: str | Path = ROOT,
    target_dir: str | Path = r"D:\servers\freeodwiki",
    *,
    debug: bool = False,
    capture_output: bool = True,
    skip_install: bool = False,
    requirements_path: Path | None = None,
    site_url: str | None = None,
    interactive: bool = True,
) -> Path:
    if not install_dependencies(skip_install, requirements_path=requirements_path):
        sys.exit(3)

    source_path = Path(source_dir).resolve()
    target_path = Path(target_dir).resolve()
    target_src_dir = target_path / "src"
    target_path.mkdir(parents=True, exist_ok=True)

    if interactive:
        convert_non_utf8_files(source_path)

    with open(target_path / "mkdocs.yml", mode="w", encoding="utf-8") as f:
        f.write(render_mkdocs_yml(site_url))

    overrides_src = source_path / "overrides"
    if not overrides_src.exists():
        overrides_src = ROOT / "overrides"
    target_overrides_dir = target_path / "overrides"
    if target_overrides_dir.exists():
        rmtree_safe(target_overrides_dir)
    if overrides_src.exists():
        shutil.copytree(overrides_src, target_overrides_dir)

    if target_src_dir.exists():
        rmtree_safe(target_src_dir)
        print("已清空目标目录")

    # 步骤2：重新创建空的目录
    target_src_dir.mkdir(parents=True)

    # 步骤3：把源目录完整复制过去（排除 .git、构建目录与超限目录）
    shutil.copytree(
        source_path,
        target_src_dir,
        dirs_exist_ok=True,
        ignore=make_copy_ignore(source_path, target_path),
    )

    print("复制完成！")
    print(f"源：{source_path}")
    print(f"目标：{target_src_dir}")
    print()

    if not interactive:
        convert_non_utf8_files(target_src_dir)

    prev_cwd = Path.cwd()
    os.chdir(target_path)
    try:
        print("=== MkDocs 死链接自动清理 + 构建 + 预览工具 ===")
        if debug:
            print("...预处理已被跳过")
        else:
            if not process_src_folder(target_src_dir, str(target_path)):
                if not interactive or (
                    input("\n预处理出现问题，是否继续 build？(y/n): ")
                    .lower()
                    .startswith("n")
                ):
                    sys.exit(1)

        print()
        if not build_mkdocs(str(target_path), debug, capture_output):
            if not interactive or (
                input("\nmkdocs build 失败，是否仍要启动服务器？(y/n): ")
                .lower()
                .startswith("n")
            ):
                sys.exit(2)
    finally:
        os.chdir(prev_cwd)

    site_dir = target_path / "site"
    if debug:
        print("...debug 模式跳过 Pagefind 索引构建")
    else:
        print()
        if not build_pagefind_index(site_dir, capture_output=capture_output):
            if not interactive or (
                input("\nPagefind 索引构建失败，是否仍要启动服务器？(y/n): ")
                .lower()
                .startswith("n")
            ):
                sys.exit(4)
    return site_dir


def main():
    import argparse

    class Args(argparse.Namespace):
        source_dir: str
        target_dir: str
        debug: bool
        capture_output: bool
        skip_install: bool
        build_only: bool
        requirements: str | None
        site_url: str | None

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "source_dir",
        default=str(ROOT),
        nargs="?",
        help="源目录，默认使用当前仓库根目录。",
    )
    parser.add_argument(
        "target_dir",
        default=r"D:\servers\freeodwiki",
        nargs="?",
        help="目标目录，默认值是为了保持向后兼容而设置的。",
    )
    parser.add_argument(
        "-d",
        "--debug",
        action="store_true",
        help="开启后会跳过预处理步骤，并将 dirty 参数传入 mkdocs，这将对构建流程进行极大的加速。仅作为调试用途。",
    )
    parser.add_argument(
        "-s",
        "--show_output",
        dest="capture_output",
        action="store_false",  # 进行一个取反
        help="启用时不会捕获 mkdocs build 的输出，这可以防止你过于无聊。",
    )
    parser.add_argument(
        "--skip-install",
        action="store_true",
        help="跳过依赖检查和安装。",
    )
    parser.add_argument(
        "--build-only",
        action="store_true",
        help="仅构建静态站点到 <target_dir>/site，不启动本地服务器（适用于 CI / Cloudflare Pages）。",
    )
    parser.add_argument(
        "--requirements",
        default=None,
        help="自定义依赖文件路径（默认使用根目录 requirements.txt）。",
    )
    parser.add_argument(
        "--site-url",
        default=None,
        help="覆盖 mkdocs.yml 中的 site_url。",
    )
    args = parser.parse_args(namespace=Args)

    req_path = Path(args.requirements) if args.requirements else None
    build_site(
        source_dir=args.source_dir,
        target_dir=args.target_dir,
        debug=args.debug,
        capture_output=args.capture_output,
        skip_install=args.skip_install,
        requirements_path=req_path,
        site_url=args.site_url,
        interactive=not args.build_only,
    )

    if not args.build_only:
        start_server(args.target_dir)


if __name__ == "__main__":
    main()

# PermissionError: [WinError 5] 拒绝访问。: 'D:\\servers\\freeodwiki\\src\\.git\\objects\\00\\104df42d586da365c53f3888d55e89e3caaac7'
