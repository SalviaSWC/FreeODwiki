// 抓取带有 .dark-adapt 类名的图片，将其异步替换为内联 <svg>
// 缓存已解析的 SVG，避免重复请求与解析
const svgCache = new Map();

async function fetchAndParseSvg(url) {
  if (!svgCache.has(url)) {
    const promise = fetch(url)
      .then(res => res.text())
      .then(text => new DOMParser().parseFromString(text, 'image/svg+xml').querySelector('svg'));
    svgCache.set(url, promise);
  }
  const templateSvg = await svgCache.get(url);
  return templateSvg ? templateSvg.cloneNode(true) : null;
}

// 将单个目标 <img> 替换为内联 <svg> 并继承尺寸样式
function convertSvgImg(img) {
  if (img.dataset.svgConverted) return;
  img.dataset.svgConverted = 'true';

  const customWidth = img.getAttribute('width');
  const customHeight = img.getAttribute('height');
  const customStyle = img.getAttribute('style') || '';

  fetchAndParseSvg(img.src)
    .then(svg => {
      if (!svg) return;
      if (img.className) svg.setAttribute('class', img.className);
      if (customStyle) svg.setAttribute('style', customStyle);

      // 覆盖源文件自带宽高，纯数字默认补 px，未指定高度时等比自适应
      if (customWidth) {
        svg.removeAttribute('width');
        svg.style.width = /^\d+$/.test(customWidth) ? `${customWidth}px` : customWidth;
        svg.style.maxWidth = '100%';
      }
      if (customHeight) {
        svg.removeAttribute('height');
        svg.style.height = /^\d+$/.test(customHeight) ? `${customHeight}px` : customHeight;
      } else if (customWidth) {
        svg.style.height = 'auto';
      }

      img.replaceWith(svg);
    })
    .catch(err => console.error('SVG 内联转换失败:', err));
}

function scanAndConvertSvgs(root = document) {
  root.querySelectorAll('img.dark-adapt[src$=".svg"]').forEach(convertSvgImg);
}

// 初始加载及无刷新切页时扫描
document$.subscribe(() => scanAndConvertSvgs(document));

// 监听 body 直接子节点，捕获 data-preview 即时预览弹窗
new MutationObserver((mutations) => {
  for (const mutation of mutations) {
    for (const node of mutation.addedNodes) {
      if (node.nodeType === Node.ELEMENT_NODE && node.querySelectorAll) {
        scanAndConvertSvgs(node);
      }
    }
  }
}).observe(document.body, {
  childList: true,
  subtree: false // 关闭深层监听，过滤掉大部分无关 DOM 变动
});