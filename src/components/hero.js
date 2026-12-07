import { element, icon } from '../lib/dom.js';
import { language, t } from '../lib/locale.js';
import { productProfile } from '../lib/product-profile.js';
import { scrollToElement } from '../lib/scroll.js';

// Hero (template §1.1, calibration-gas layout): eyebrow, headline, one intro paragraph, two buttons and two facts.
// The hero photo is optional until supplied; without it the designed navy motif stays (see marine-theme.css).
const FACT_ICONS = {
  valve: '<path d="M9 4h6M12 4v4"/><rect x="8.5" y="8" width="7" height="5" rx="1"/><path d="M3 11.5h5.5M15.5 11.5H21M3 9v5M21 9v5M12 13v3"/><circle cx="12" cy="18" r="2"/>',
  shield: '<path d="M12 2.8 5.4 5.3v5.1c0 4.6 2.8 8.6 6.6 10.8 3.8-2.2 6.6-6.2 6.6-10.8V5.3L12 2.8Z"/><path d="m9 12 2.2 2.2L15.5 10"/>',
};

function factIcon(name) {
  const box = element('span', 'hero-fact-icon');
  box.setAttribute('aria-hidden', 'true');
  box.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${FACT_ICONS[name]}</svg>`;
  return box;
}

// Counts come from the product data: products rounded down to hundreds ("1,000+"), categories as they are.
export const productCountLabel = products => `${(Math.floor(products.length / 100) * 100).toLocaleString(language === 'vi' ? 'vi-VN' : 'en-US')}+`;

function createFacts(products, categoryCount) {
  const list = element('ul', 'hero-facts');
  for (const [name, value] of [['valve', `${productCountLabel(products)} ${t('products')}`], ['shield', `${categoryCount} ${t('product categories')}`]]) {
    const item = element('li', 'hero-fact');
    const text = element('span', 'hero-fact-text');
    text.append(element('strong', 'hero-fact-value', value));
    item.append(factIcon(name), text);
    list.append(item);
  }
  return list;
}

export function createHero(products = [], categoryCount = 11) {
  const hero = element('section', 'hero');
  hero.setAttribute('aria-labelledby', 'hero-title');
  const probe = new Image();
  probe.addEventListener('load', () => {
    // Absolute URL: a relative url() inside a custom property resolves against the stylesheet, not the page.
    hero.style.setProperty('--hero-photo', `url('${new URL(productProfile.heroPhoto, document.baseURI).href}')`);
    hero.classList.add('hero-has-photo');
  });
  probe.src = productProfile.heroPhoto;

  // Photo layer (shown once the photo loads) under the navy overlay.
  const backdrop = element('div', 'hero-backdrop');
  backdrop.setAttribute('aria-hidden', 'true');
  backdrop.append(element('div', 'hero-backdrop-photo'));
  hero.append(backdrop);

  const inner = element('div', 'container hero-inner');
  const copy = element('div', 'hero-copy');
  const eyebrow = element('p', 'eyebrow');
  eyebrow.append(`${productProfile.brand} `, element('span', 'eyebrow-accent', 'BY HANDYMAN'));
  const title = element('h1', '', t('LOCKOUT TAGOUT EQUIPMENT'));
  title.id = 'hero-title';
  const intro = element('p', 'hero-intro', t('Padlocks, hasps, valve, breaker and cable lockouts, kits, stations and tags to isolate energy and keep every maintenance job safe.'));

  const actions = element('div', 'hero-actions');
  const order = element('a', 'button button-primary hero-action');
  order.append(element('span', '', t('Order')), icon('arrow'));
  order.href = '#find-your-sign';
  order.addEventListener('click', event => {
    const target = document.querySelector('#find-your-sign');
    if (!target) return;
    event.preventDefault();
    scrollToElement(target, { focus: true });
    history.replaceState(null, '', '#find-your-sign');
  });
  const catalogue = element('a', 'button hero-action hero-action-secondary');
  catalogue.append(element('span', '', t('View catalogue')), icon('arrow'));
  catalogue.href = `./${productProfile.catalogueURL}`;
  catalogue.target = '_blank';
  catalogue.rel = 'noopener';
  actions.append(order, catalogue);
  copy.append(eyebrow, title, intro, actions, createFacts(products, categoryCount));
  inner.append(copy);
  hero.append(inner);
  return hero;
}
