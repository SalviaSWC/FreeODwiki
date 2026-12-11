(() => {
  const PAGE_SIZE = 15;
  const MAX_SUB_RESULTS = 3;
  const DEBOUNCE_MS = 160;
  const SITE_TITLE_SUFFIX = " - FreeODwiki——可自由编辑的开源Overdose百科";

  let pagefindPromise = null;
  let initialized = false;

  function resolveUrl(relPath) {
    return new URL(relPath, window.location.href).href;
  }

  function cleanTitle(rawTitle, url) {
    let title = (rawTitle || "").trim();
    if (title.endsWith(SITE_TITLE_SUFFIX)) {
      title = title.slice(0, -SITE_TITLE_SUFFIX.length).trim();
    }
    if (!title && url) {
      try {
        title = decodeURIComponent(url.replace(/^\/+/, "").replace(/\.html$/i, ""));
      } catch (_) {
        title = url;
      }
    }
    return title || "未命名页面";
  }

  function formatDisplayPath(url) {
    if (!url) return "";
    let cleaned = url.split("#")[0].split("?")[0];
    try {
      cleaned = decodeURIComponent(cleaned);
    } catch (_) {
      // Keep original if malformed percent-encoding
    }
    cleaned = cleaned.replace(/^\/+/, "").replace(/(?:\/index)?\.html$/i, "").replace(/\/+$/, "");
    if (!cleaned || cleaned === "index") return "主页";
    return cleaned.split("/").join(" / ");
  }

  function appendExcerpt(container, excerptHtml) {
    if (!excerptHtml) return;
    const template = document.createElement("template");
    template.innerHTML = excerptHtml;

    const walk = (src, dst) => {
      for (const node of src.childNodes) {
        if (node.nodeType === Node.TEXT_NODE) {
          dst.appendChild(document.createTextNode(node.textContent || ""));
        } else if (node.nodeType === Node.ELEMENT_NODE) {
          if (node.tagName === "MARK") {
            const mark = document.createElement("mark");
            walk(node, mark);
            dst.appendChild(mark);
          } else {
            walk(node, dst);
          }
        }
      }
    };
    walk(template.content, container);
  }

  function buildResultItem(data, onNavigate) {
    const li = document.createElement("li");
    li.className = "md-search-result__item";

    const mainLink = document.createElement("a");
    mainLink.className = "md-search-result__link";
    mainLink.href = data.url;
    mainLink.tabIndex = -1;
    mainLink.addEventListener("click", onNavigate);

    const article = document.createElement("article");
    article.className = "md-search-result__article md-typeset";

    const icon = document.createElement("div");
    icon.className = "md-search-result__icon md-icon";
    article.appendChild(icon);

    const pageTitle = cleanTitle(data.meta && data.meta.title, data.url);
    const h1 = document.createElement("h1");
    h1.textContent = pageTitle;
    article.appendChild(h1);

    const pathStr = formatDisplayPath(data.url);
    if (pathStr) {
      const pathEl = document.createElement("p");
      pathEl.className = "pf-search-path";
      pathEl.textContent = pathStr;
      article.appendChild(pathEl);
    }

    if (data.excerpt) {
      const excerptP = document.createElement("p");
      appendExcerpt(excerptP, data.excerpt);
      article.appendChild(excerptP);
    }

    mainLink.appendChild(article);
    li.appendChild(mainLink);

    const subResults = Array.isArray(data.sub_results)
      ? data.sub_results.filter(
          (sub) =>
            sub &&
            sub.url &&
            sub.url !== data.url &&
            sub.title &&
            sub.title.trim() !== pageTitle &&
            sub.excerpt !== data.excerpt
        )
      : [];

    if (subResults.length > 0) {
      const shownSubs = subResults.slice(0, MAX_SUB_RESULTS);
      for (const sub of shownSubs) {
        const subLink = document.createElement("a");
        subLink.className = "md-search-result__link pf-sub-result";
        subLink.href = sub.url;
        subLink.tabIndex = -1;
        subLink.addEventListener("click", onNavigate);

        const subArticle = document.createElement("article");
        subArticle.className = "md-search-result__article md-typeset";

        const h2 = document.createElement("h2");
        h2.textContent = sub.title;
        subArticle.appendChild(h2);

        if (sub.excerpt) {
          const p = document.createElement("p");
          appendExcerpt(p, sub.excerpt);
          subArticle.appendChild(p);
        }

        subLink.appendChild(subArticle);
        li.appendChild(subLink);
      }
    }

    return li;
  }

  function setupPagefindSearch() {
    const root = document.querySelector("[data-pagefind-search]");
    if (!root || root.dataset.pfBound === "1") return;
    root.dataset.pfBound = "1";

    const toggle = document.getElementById("__search");
    const form = root.querySelector("form.md-search__form");
    const input = root.querySelector("[data-pagefind-query]");
    const meta = root.querySelector("[data-pagefind-meta]");
    const list = root.querySelector("[data-pagefind-list]");
    const resetBtn = root.querySelector("[data-pagefind-reset]");
    const scrollwrap = root.querySelector(".md-search__scrollwrap");
    if (!toggle || !form || !input || !meta || !list) return;

    const pagefindBase = root.getAttribute("data-pagefind-base") || "pagefind/";
    const pagefindJsUrl = resolveUrl(
      pagefindBase.endsWith("/") ? pagefindBase + "pagefind.js" : pagefindBase + "/pagefind.js"
    );

    let searchSeq = 0;
    let activeResults = [];
    let renderedCount = 0;

    async function getPagefind() {
      if (!pagefindPromise) {
        pagefindPromise = import(pagefindJsUrl).then(async (pf) => {
          await pf.init();
          initialized = true;
          return pf;
        });
      }
      return pagefindPromise;
    }

    function closeSearch() {
      toggle.checked = false;
      input.blur();
    }

    function openSearch() {
      toggle.checked = true;
      window.requestAnimationFrame(() => {
        input.focus();
      });
      getPagefind().catch(() => {});
    }

    function clearResults() {
      activeResults = [];
      renderedCount = 0;
      list.textContent = "";
      meta.textContent = "键入以开始搜索";
    }

    async function renderNextBatch(seq) {
      const existingMore = list.querySelector(".pf-search-more-item");
      if (existingMore) existingMore.remove();

      const slice = activeResults.slice(renderedCount, renderedCount + PAGE_SIZE);
      if (slice.length === 0) return;

      const itemsData = await Promise.all(slice.map((r) => r.data()));
      if (seq !== searchSeq) return;

      const frag = document.createDocumentFragment();
      for (const data of itemsData) {
        frag.appendChild(buildResultItem(data, closeSearch));
      }
      renderedCount += itemsData.length;

      const remaining = activeResults.length - renderedCount;
      if (remaining > 0) {
        const moreLi = document.createElement("li");
        moreLi.className = "md-search-result__item pf-search-more-item";
        const moreBtn = document.createElement("button");
        moreBtn.type = "button";
        moreBtn.className = "pf-search-more-btn";
        moreBtn.textContent = `加载更多结果（剩余 ${remaining} 条）`;
        moreBtn.addEventListener("click", () => {
          moreBtn.disabled = true;
          moreBtn.textContent = "正在加载更多结果…";
          renderNextBatch(seq);
        });
        moreLi.appendChild(moreBtn);
        frag.appendChild(moreLi);
      }

      list.appendChild(frag);
    }

    async function runSearch(rawQuery) {
      const query = rawQuery.trim();
      const seq = ++searchSeq;

      if (!query) {
        clearResults();
        return;
      }

      meta.textContent = initialized ? "正在搜索…" : "正在加载搜索索引…";

      try {
        const pf = await getPagefind();
        if (seq !== searchSeq) return;

        const search = await pf.debouncedSearch(query, {}, DEBOUNCE_MS);
        if (search === null || seq !== searchSeq) return;

        activeResults = search.results || [];
        renderedCount = 0;
        list.textContent = "";
        if (scrollwrap) scrollwrap.scrollTop = 0;

        if (activeResults.length === 0) {
          meta.textContent = "没有找到符合条件的结果";
          return;
        }

        meta.textContent = `找到 ${activeResults.length} 个相关页面`;
        await renderNextBatch(seq);
      } catch (err) {
        if (seq !== searchSeq) return;
        console.error("[Pagefind] 搜索失败:", err);
        list.textContent = "";
        meta.textContent = "搜索索引加载失败（请确认已通过 HTTP 服务访问或完成 Pagefind 构建）";
      }
    }

    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const firstLink = list.querySelector("a.md-search-result__link");
      if (firstLink) {
        firstLink.click();
      } else {
        runSearch(input.value);
      }
    });

    input.addEventListener("focus", () => {
      if (!toggle.checked) {
        toggle.checked = true;
      }
      getPagefind().catch(() => {});
    });

    input.addEventListener("input", () => {
      if (!toggle.checked) {
        toggle.checked = true;
      }
      runSearch(input.value);
    });

    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        window.requestAnimationFrame(() => {
          clearResults();
          input.focus();
        });
      });
    }

    toggle.addEventListener("change", () => {
      if (toggle.checked) {
        window.requestAnimationFrame(() => {
          input.focus();
        });
        getPagefind().catch(() => {});
      }
    });

    // Keyboard shortcuts: /, s, f, Ctrl+K / Cmd+K to open; Esc to close; ArrowUp/Down to navigate
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && toggle.checked) {
        e.preventDefault();
        closeSearch();
        return;
      }

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        if (toggle.checked) {
          closeSearch();
        } else {
          openSearch();
        }
        return;
      }

      if (toggle.checked && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
        const focusables = [input, ...list.querySelectorAll("a.md-search-result__link, button.pf-search-more-btn")];
        const idx = focusables.indexOf(document.activeElement);
        if (idx !== -1 && focusables.length > 1) {
          e.preventDefault();
          const nextIdx = e.key === "ArrowDown"
            ? (idx + 1) % focusables.length
            : (idx - 1 + focusables.length) % focusables.length;
          focusables[nextIdx].focus();
        }
        return;
      }

      if (e.ctrlKey || e.metaKey || e.altKey || toggle.checked) return;

      const target = e.target;
      const isEditable =
        target &&
        (target.tagName === "INPUT" ||
          target.tagName === "TEXTAREA" ||
          target.tagName === "SELECT" ||
          target.isContentEditable);
      if (isEditable) return;

      if (e.key === "/" || e.key === "s" || e.key === "f") {
        e.preventDefault();
        openSearch();
      }
    });

    // Support direct ?q=keyword search URLs
    const initialQuery = new URLSearchParams(window.location.search).get("q");
    if (initialQuery && initialQuery.trim()) {
      input.value = initialQuery.trim();
      openSearch();
      runSearch(input.value);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", setupPagefindSearch);
  } else {
    setupPagefindSearch();
  }
})();
