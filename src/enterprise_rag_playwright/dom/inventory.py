from __future__ import annotations

from typing import List

from enterprise_rag_playwright.models.domain import DOMElement, RouteSnapshot

EXTRACT_SCRIPT = r"""
() => {
  function cssPath(el) {
    if (!(el instanceof Element)) return '';
    const parts = [];
    let depth = 0;
    while (el && el.nodeType === Node.ELEMENT_NODE && depth < 8) {
      let selector = el.nodeName.toLowerCase();
      if (el.id) {
        selector += `#${el.id}`;
        parts.unshift(selector);
        break;
      }
      const dataTest = el.getAttribute('data-testid') || el.getAttribute('data-test') || el.getAttribute('data-qa');
      if (dataTest) {
        selector += `[data-testid="${dataTest}"]`;
        parts.unshift(selector);
        break;
      }
      let sibling = el;
      let nth = 1;
      while ((sibling = sibling.previousElementSibling)) {
        if (sibling.nodeName.toLowerCase() === el.nodeName.toLowerCase()) nth++;
      }
      selector += `:nth-of-type(${nth})`;
      parts.unshift(selector);
      el = el.parentElement;
      depth += 1;
    }
    return parts.join(' > ');
  }

  function inferredRole(el) {
    const explicit = el.getAttribute('role');
    if (explicit) return explicit;
    const tag = el.tagName.toLowerCase();
    if (tag === 'button') return 'button';
    if (tag === 'a') return 'link';
    if (tag === 'input') {
      const type = (el.getAttribute('type') || 'text').toLowerCase();
      if (['submit', 'button', 'reset'].includes(type)) return 'button';
      if (type === 'checkbox') return 'checkbox';
      if (type === 'radio') return 'radio';
      return 'textbox';
    }
    if (tag === 'select') return 'combobox';
    if (tag === 'textarea') return 'textbox';
    return '';
  }

  const nodes = Array.from(document.querySelectorAll([
    'input', 'textarea', 'select', 'button', 'a',
    '[role]', '[data-testid]', '[data-test]', '[data-qa]',
    '[aria-label]', '[placeholder]'
  ].join(', ')));

  return nodes.slice(0, 500).map((el) => {
    const label = el.labels && el.labels.length
      ? Array.from(el.labels).map(x => (x.innerText || x.textContent || '').trim()).join(' ')
      : '';
    const options = el.tagName.toLowerCase() === 'select'
      ? Array.from(el.options).map(o => (o.textContent || '').trim()).filter(Boolean)
      : [];
    const rawText = (el.innerText || el.textContent || '').trim().replace(/\s+/g, ' ');
    const testId = el.getAttribute('data-testid') || el.getAttribute('data-test') || el.getAttribute('data-qa') || '';
    return {
      tag: el.tagName.toLowerCase(),
      role: inferredRole(el),
      text: rawText.slice(0, 160),
      label,
      placeholder: el.getAttribute('placeholder') || '',
      input_type: el.getAttribute('type') || '',
      test_id: testId,
      element_id: el.id || '',
      name: el.getAttribute('name') || '',
      css_path: cssPath(el),
      href: el.getAttribute('href') || '',
      value: (typeof el.value === 'string' ? el.value : '') || '',
      options,
      frame_path: 'main',
      visible: !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length),
      url: window.location.href,
    };
  });
}
"""


async def snapshot_page(page, current_url: str, max_elements: int) -> RouteSnapshot:
    title = await page.title()
    raw_elements = await page.evaluate(EXTRACT_SCRIPT)
    elements: List[DOMElement] = [DOMElement(**item) for item in raw_elements[:max_elements]]
    links = [item.href for item in elements if item.href and item.href.startswith('/')]
    return RouteSnapshot(url=current_url, title=title, discovered_links=links, elements=elements)
