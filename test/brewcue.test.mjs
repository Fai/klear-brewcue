import { test } from 'node:test';
import assert from 'node:assert/strict';
import { buildSteps, describeOrder, matchDrink, DRINKS } from '../agent/lib/recipes.js';
import { normalizeOrder, parseModelText, toDataUrl, SAMPLE_STICKER } from '../agent/lib/order.js';

const titles = (order) => buildSteps(order).map((s) => s.title);

test('demo order: large iced oat latte, extra shot, 2 vanilla', () => {
  const { ok, order } = normalizeOrder(SAMPLE_STICKER);
  assert.ok(ok);
  assert.deepEqual(titles(order), ['2 pumps vanilla', '3 shots espresso', 'Oat milk', 'Fill with ice']);
  assert.deepEqual(describeOrder(order), { title: 'Large iced latte', detail: 'oat milk · +1 shot · 2 vanilla' });
});

test('hot medium latte starts steaming first', () => {
  const { order } = normalizeOrder({ drink: 'latte', size: 'medium', temperature: 'hot' });
  assert.deepEqual(titles(order), ['Steam whole milk', '2 shots espresso', 'Pour the milk']);
});

test('every drink builds steps at every size and allowed temperature', () => {
  for (const [id, info] of Object.entries(DRINKS)) {
    for (const size of ['small', 'medium', 'large']) {
      for (const temperature of ['hot', 'iced']) {
        if ((info.hotOnly && temperature === 'iced') || (info.icedOnly && temperature === 'hot')) continue;
        const result = normalizeOrder({ drink: id, size, temperature, milk: 'oat', extraShots: 1, syrups: [{ flavor: 'vanilla', pumps: 2 }] });
        assert.ok(result.ok, `${id} ${size} ${temperature}: ${result.reason}`);
        const steps = buildSteps(result.order);
        assert.ok(steps.length >= 2 && steps.length <= 7, `${id} has ${steps.length} steps`);
        for (const step of steps) {
          assert.ok(step.title && step.title.length <= 28, `title too long: ${step.title}`);
          assert.match(step.title, /^[A-Z0-9]/, `title not capitalized: ${step.title}`);
          assert.ok(step.detail && step.detail.length <= 40, `detail too long: ${step.detail}`);
        }
      }
    }
  }
});

test('decaf and ristretto shots are named', () => {
  const { order } = normalizeOrder({ drink: 'flat white', size: 'small', decaf: true });
  assert.ok(titles(order).includes('1 decaf ristretto shot'));
});

test('drink names are matched loosely', () => {
  assert.equal(matchDrink('ICED CARAMEL MACCHIATO'), 'caramel-macchiato');
  assert.equal(matchDrink('Cafe Latte'), 'latte');
  assert.equal(matchDrink('cold_brew'), 'cold-brew');
  assert.equal(matchDrink('espresso tonic'), null);
});

test('loose model output is cleaned and bounded', () => {
  const { ok, order } = parseModelText('```json\n{"readable":true,"drink":"Iced Latte","size":"LG","milk":"Oat milk","extraShots":"9","syrups":[{"flavor":"Vanilla","pumps":"2"},{"flavor":"","pumps":3}]}\n```');
  assert.ok(ok);
  assert.equal(order.temperature, 'iced');
  assert.equal(order.size, 'large');
  assert.equal(order.milk, 'oat');
  assert.equal(order.extraShots, 4);
  assert.deepEqual(order.syrups, [{ flavor: 'vanilla', pumps: 2 }]);
});

test('syrups given as JSON text are still read', () => {
  const { ok, order } = normalizeOrder({ drink: 'cappuccino', syrups: '[{"flavor":"Hazelnut","pumps":2}]' });
  assert.ok(ok);
  assert.deepEqual(order.syrups, [{ flavor: 'hazelnut', pumps: 2 }]);
  assert.equal(normalizeOrder({ drink: 'latte', syrups: 'not json' }).order.syrups.length, 0);
});

test('unreadable, unknown and impossible orders give short reasons', () => {
  assert.deepEqual(parseModelText('{"readable": false}'), { ok: false, reason: 'Sticker not readable' });
  assert.equal(parseModelText('no json here').reason, 'No order found');
  assert.equal(parseModelText('{"drink": ').reason, 'No order found');
  assert.match(normalizeOrder({ drink: 'espresso tonic' }).reason, /Unknown drink/);
  assert.equal(normalizeOrder({ drink: 'cappuccino', temperature: 'iced' }).reason, 'Cappuccino is hot only');
  assert.equal(normalizeOrder(null).reason, 'No order found');
});

test('photo bytes become a Data URL with the real MIME type', () => {
  const big = new Uint8Array(200000).fill(65);
  const url = toDataUrl(big.buffer, 'image/webp');
  assert.ok(url.startsWith('data:image/webp;base64,QUFB'));
  assert.equal(Buffer.from(url.split(',')[1], 'base64').length, 200000);
});

test('a photo given as a slice of a larger buffer encodes only its own bytes', () => {
  const backing = new Uint8Array([0, 0, 72, 105, 0]);
  const slice = new DataView(backing.buffer, 2, 2);
  assert.equal(toDataUrl(slice, 'image/jpeg'), 'data:image/jpeg;base64,SGk=');
});

test('every test sticker is on the menu except T10', async () => {
  const { readFile } = await import('node:fs/promises');
  const stickers = JSON.parse(await readFile(new URL('./fixtures/test-stickers.json', import.meta.url), 'utf8'));
  assert.equal(stickers.length, 10);
  for (const sticker of stickers) {
    if (sticker.expected === null) {
      assert.equal(normalizeOrder({ drink: sticker.printed[0].replace(/^(SM|MED|LG)\s+/, '') }).ok, false, sticker.id);
      continue;
    }
    const { ok, order, reason } = normalizeOrder(sticker.expected);
    assert.ok(ok, `${sticker.id}: ${reason}`);
    assert.ok(buildSteps(order).length >= 2, sticker.id);
  }
});
