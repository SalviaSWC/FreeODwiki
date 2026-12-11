#!/usr/bin/env python3
"""Cloudflare Pages static site build entrypoint for FreeODwiki.

Build command on Cloudflare Pages (with env var SKIP_DEPENDENCY_INSTALL=1):
    python3 -m pip install -r requirements-pages.txt && python3 build_pages.py

Build output directory:
    _pages_build/site
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUN_SERVER_PATH = ROOT / "关于本站" / "脚本" / "run_server.py"
DEFAULT_OUTPUT_ROOT = ROOT / "_pages_build"

# Cloudflare Pages Free plan limits
MAX_FILES = 20_000
MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024  # 25 MiB


def load_run_server_module():
    spec = importlib.util.spec_from_file_location("freeodwiki_run_server", RUN_SERVER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载构建脚本: {RUN_SERVER_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def resolve_site_url(explicit_url: str | None) -> str | None:
    if explicit_url:
        return explicit_url
    cf_branch = os.environ.get("CF_PAGES_BRANCH")
    cf_url = os.environ.get("CF_PAGES_URL")
    # 生产分支（main）保持使用正式域名 https://freeodwiki.org，预览分支使用 CF_PAGES_URL
    if cf_branch and cf_branch != "main" and cf_url:
        return cf_url
    return None


def verify_pages_limits(site_dir: Path) -> None:
    if not site_dir.exists():
        raise RuntimeError(f"构建输出目录不存在: {site_dir}")

    files = [p for p in site_dir.rglob("*") if p.is_file()]
    total_files = len(files)
    oversized: list[tuple[Path, int]] = []
    largest_file: tuple[Path, int] | None = None

    for path in files:
        size = path.stat().st_size
        if largest_file is None or size > largest_file[1]:
            largest_file = (path, size)
        if size > MAX_FILE_SIZE_BYTES:
            oversized.append((path, size))

    print(f"\n[Cloudflare Pages 检查] 输出文件总数: {total_files} / {MAX_FILES}")
    if largest_file:
        rel = largest_file[0].relative_to(site_dir)
        mb = largest_file[1] / (1024 * 1024)
        print(f"[Cloudflare Pages 检查] 最大单文件: {rel} ({mb:.2f} MiB / 25.00 MiB)")

    errors: list[str] = []
    if total_files > MAX_FILES:
        errors.append(
            f"文件总数 {total_files} 超过 Cloudflare Pages 免费版上限 ({MAX_FILES})。"
        )
    if oversized:
        details = ", ".join(
            f"{p.relative_to(site_dir)} ({sz / (1024 * 1024):.2f} MiB)"
            for p, sz in oversized
        )
        errors.append(f"以下文件超过 Cloudflare Pages 单文件 25 MiB 上限: {details}")

    if not (site_dir / "pagefind" / "pagefind.js").exists():
        errors.append("缺少 Pagefind 搜索索引入口文件 pagefind/pagefind.js。")

    if errors:
        for err in errors:
            print(f"[错误] {err}", file=sys.stderr)
        sys.exit(4)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build FreeODwiki for Cloudflare Pages.")
    parser.add_argument(
        "--output-root",
        default=str(DEFAULT_OUTPUT_ROOT),
        help="构建临时与输出根目录，默认 ./_pages_build（最终静态站点位于 <output-root>/site）。",
    )
    parser.add_argument(
        "--install",
        action="store_true",
        help="构建前自动安装 requirements-pages.txt 依赖。",
    )
    parser.add_argument(
        "--site-url",
        default=None,
        help="覆盖 mkdocs.yml 中的 site_url。",
    )
    args = parser.parse_args()

    run_server = load_run_server_module()
    site_dir = run_server.build_site(
        source_dir=ROOT,
        target_dir=Path(args.output_root),
        debug=False,
        capture_output=False,
        skip_install=not args.install,
        requirements_path=ROOT / "requirements-pages.txt",
        site_url=resolve_site_url(args.site_url),
        interactive=False,
    )
    verify_pages_limits(site_dir)
    print(f"\n构建完成，静态站点输出目录: {site_dir}")


if __name__ == "__main__":
    main()
