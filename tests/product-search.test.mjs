import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { createCatalogue, normalizeText } from '../src/lib/product-catalogue.js';
import { groupSearchResults } from '../src/lib/search-presentation.js';

const products = JSON.parse(fs.readFileSync(new URL('../src/data/products.json', import.meta.url), 'utf8'));
const catalogue = createCatalogue(products);
const ids = matches => matches.map(product => product.id).sort();
const redPadlocks = products.filter(product => product.product_family_id === 'pad-nylon-steel:red');
const flatten = groups => groups.flatMap(group => group.products);

test('exact SKU search returns the real product with punctuation and case variations', () => {
  const product = catalogue.getById('LOTO-PAD-014');
  assert.ok(product);
  for (const query of ['LOTO-PAD-014', 'loto pad 014', 'lotopad014']) {
    assert.deepEqual(catalogue.search(query), [product]);
    assert.strictEqual(catalogue.search(query)[0], product);
  }
});

test('partial SKU search returns matching real references', () => {
  const matches = catalogue.search('LOTO-PAD-01');
  assert.ok(matches.length > 1);
  assert.ok(matches.some(product => product.id === 'LOTO-PAD-014'));
  for (const product of matches) {
    assert.strictEqual(catalogue.getById(product.id), product);
    assert.ok(normalizeText(product.internal_reference).replaceAll(' ', '').includes('lotopad01'));
  }
});

test('English name search supports partial, case-insensitive words', () => {
  const matches = catalogue.search('NYLON steel RED');
  assert.ok(matches.length > 0);
  assert.ok(matches.some(product => product.id === 'LOTO-PAD-014'));
  for (const product of matches) {
    const name = normalizeText(product.display_name_en);
    assert.ok(['nylon', 'steel', 'red'].every(word => name.includes(word)));
  }
});

test('Vietnamese search handles accents and Vietnamese D consistently', () => {
  const product = catalogue.getById('LOTO-PAD-014');
  const accented = catalogue.search(product.display_name_vi);
  const unaccented = catalogue.search(normalizeText(product.display_name_vi));
  assert.ok(accented.includes(product));
  assert.deepEqual(ids(unaccented), ids(accented));
  assert.deepEqual(ids(catalogue.search('khóa nylon đỏ')), ids(catalogue.search('khoa nylon do')));
});

test('removed SCBA accessory stays absent from search and catalogue lookup', () => {
  assert.equal(catalogue.getById('HM-4400-L'), undefined);
  assert.deepEqual(catalogue.search('HM-4400-L'), []);
  assert.ok(products.every(product => product.product_family_id !== 'kit-station-lockout:lockout-tagout-wall-case'));
  assert.deepEqual(catalogue.search(''), []);
  assert.deepEqual(catalogue.search('   '), []);
});

test('real matching variants share presentation while retaining each SKU object', () => {
  assert.ok(redPadlocks.length > 1);
  const groups = groupSearchResults(redPadlocks);
  assert.equal(groups.length, 1);
  assert.equal(groups[0].shared, true);
  assert.deepEqual(groups[0].products, redPadlocks);
  groups[0].products.forEach((product, index) => assert.strictEqual(product, redPadlocks[index]));
});

test('grouping the full catalogue preserves all real identities without mutating input', () => {
  const original = JSON.stringify(products);
  const groups = groupSearchResults(products);
  const displayed = flatten(groups);
  assert.equal(displayed.length, products.length);
  assert.equal(new Set(displayed.map(product => product.id)).size, products.length);
  assert.deepEqual(ids(displayed), ids(products));
  for (const product of displayed) assert.strictEqual(catalogue.getById(product.id), product);
  for (const group of groups.filter(group => group.shared)) {
    assert.ok(group.products.length > 1);
    assert.equal(new Set(group.products.map(product => product.edition)).size, group.products.length);
    for (const field of ['product_family_id', 'display_name_en', 'display_name_vi', 'dimensions_display', 'image_url']) {
      assert.ok(group.products.every(product => product[field] === group.products[0][field]));
    }
  }
  assert.equal(JSON.stringify(products), original);
});

test('different names, dimensions, or images remain independent rows', () => {
  for (const field of ['display_name_en', 'display_name_vi', 'dimensions_display', 'image_url']) {
    // Deliberately varied test fixtures isolate each presentation rule; no catalogue data is changed.
    const pair = [redPadlocks[0], { ...redPadlocks[1], [field]: `test variation: ${field}` }];
    const groups = groupSearchResults(pair);
    assert.equal(groups.length, 2, field);
    assert.ok(groups.every(group => !group.shared), field);
    assert.deepEqual(flatten(groups), pair, field);
  }
});

test('duplicate or missing edition labels remain independent rows', () => {
  for (const edition of [redPadlocks[0].edition, '', undefined]) {
    const pair = [redPadlocks[0], { ...redPadlocks[1], edition }];
    const groups = groupSearchResults(pair);
    assert.equal(groups.length, 2);
    assert.ok(groups.every(group => !group.shared));
    assert.deepEqual(flatten(groups), pair);
  }
});

test('matching specifications from different families are never merged', () => {
  const pair = [redPadlocks[0], { ...redPadlocks[1], product_family_id: 'test-other-family' }];
  const groups = groupSearchResults(pair);
  assert.equal(groups.length, 2);
  assert.ok(groups.every(group => !group.shared));
  assert.deepEqual(flatten(groups), pair);
});
