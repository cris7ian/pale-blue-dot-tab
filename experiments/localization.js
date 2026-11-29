(() => {
  'use strict';
  const catalog = /* @CATALOG@ */;
  const picker = document.getElementById('language');
  const key = 'home-new-tab.language.v1';
  const supported = new Set([...picker.options].map(option => option.value));
  const url = new URL(location.href);
  let preference = url.searchParams.get('language');
  if (!supported.has(preference)) {
    try { preference = localStorage.getItem(key); } catch { /* Use the browser language. */ }
  }
  if (!supported.has(preference)) preference = 'system';
  const requested = preference === 'system' ? navigator.languages : [preference];
  const match = requested.map(locale => ({locale, language: locale.toLowerCase().split('-')[0]}))
    .find(({language}) => language !== 'system' && supported.has(language));
  const language = match?.language || 'en';
  const locale = language === 'en' ? 'en-GB' : match.locale;
  const messages = catalog[language] || {};
  function t(message, values) {
    const translation = Object.hasOwn(messages, message) ? messages[message] : message;
    return values ? translation.replace(/\{(\w+)\}/g, (_, name) => values[name] ?? '') : translation;
  }
  window.HomeLanguage = { language, locale, t };
  document.documentElement.lang = language;
  picker.value = preference;

  if (language !== 'en') {
    // Keep the English HTML readable in source. Translate its text and accessible names
    // before other scripts render the dashboard. Never replace nodes or link targets.
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        return node.parentElement.closest('script,style,option[lang]') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
      },
    });
    while (walker.nextNode()) {
      const node = walker.currentNode;
      const message = node.data.trim();
      if (Object.hasOwn(messages, message)) node.data = node.data.replace(message, () => t(message));
    }
    for (const node of document.querySelectorAll('[aria-label],[title],optgroup[label]')) {
      for (const name of ['aria-label', 'title', 'label']) {
        if (node.hasAttribute(name)) node.setAttribute(name, t(node.getAttribute(name)));
      }
    }
  }

  picker.addEventListener('change', () => {
    try {
      localStorage.setItem(key, picker.value);
      url.searchParams.delete('language');
    } catch {
      url.searchParams.set('language', picker.value);
    }
    if (url.href === location.href) location.reload();
    else location.replace(url.href);
  });
})();
