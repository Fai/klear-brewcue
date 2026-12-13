// BrewCue recipe table and step builder.
// Pure functions only: no AIUI APIs, so this file is tested with plain Node.
// Quantities are a generic café baseline; edit the tables, not the builder.

export const SIZES = {
  small: { label: 'Small', shots: 1, pumps: 2, scoops: 1 },
  medium: { label: 'Medium', shots: 2, pumps: 3, scoops: 2 },
  large: { label: 'Large', shots: 2, pumps: 4, scoops: 3 },
};

export const MILKS = ['whole', 'skim', 'oat', 'almond', 'soy'];

// kind decides which step builder runs; flavor/flavorUnit describe a built-in sauce or base.
export const DRINKS = {
  latte: { name: 'Latte', kind: 'espresso-milk', foam: 'light foam' },
  cappuccino: { name: 'Cappuccino', kind: 'espresso-milk', foam: 'thick foam', hotOnly: true },
  'flat-white': { name: 'Flat white', kind: 'espresso-milk', foam: 'thin microfoam', hotOnly: true, ristretto: true },
  americano: { name: 'Americano', kind: 'espresso-water' },
  mocha: { name: 'Mocha', kind: 'espresso-milk', foam: 'light foam', base: 'chocolate sauce', baseUnit: 'pumps' },
  'caramel-macchiato': { name: 'Caramel macchiato', kind: 'macchiato', base: 'vanilla syrup', baseUnit: 'pumps' },
  'cold-brew': { name: 'Cold brew', kind: 'cold-brew', icedOnly: true },
  'matcha-latte': { name: 'Matcha latte', kind: 'powder-milk', base: 'matcha', baseUnit: 'scoops' },
  'chai-latte': { name: 'Chai latte', kind: 'powder-milk', base: 'chai concentrate', baseUnit: 'pumps' },
  'hot-chocolate': { name: 'Hot chocolate', kind: 'powder-milk', base: 'chocolate sauce', baseUnit: 'pumps', hotOnly: true },
};

const ALIASES = {
  'caffe latte': 'latte', 'cafe latte': 'latte', 'iced latte': 'latte',
  'cappucino': 'cappuccino', 'capuccino': 'cappuccino',
  'flatwhite': 'flat-white', 'flat white': 'flat-white',
  'caffe americano': 'americano', 'long black': 'americano',
  'caffe mocha': 'mocha', 'cafe mocha': 'mocha', 'mochaccino': 'mocha',
  'caramel macchiato': 'caramel-macchiato', 'macchiato': 'caramel-macchiato',
  'cold brew': 'cold-brew', 'coldbrew': 'cold-brew',
  'matcha': 'matcha-latte', 'matcha latte': 'matcha-latte', 'green tea latte': 'matcha-latte',
  'chai': 'chai-latte', 'chai latte': 'chai-latte', 'chai tea latte': 'chai-latte',
  'hot chocolate': 'hot-chocolate', 'hot cocoa': 'hot-chocolate', 'chocolate': 'hot-chocolate',
};

const SIZE_ALIASES = {
  s: 'small', sm: 'small', small: 'small', short: 'small', '8oz': 'small', '8 oz': 'small',
  m: 'medium', md: 'medium', med: 'medium', medium: 'medium', regular: 'medium', '12oz': 'medium', '12 oz': 'medium',
  l: 'large', lg: 'large', large: 'large', '16oz': 'large', '16 oz': 'large',
};

function clean(value) {
  return String(value ?? '').trim().toLowerCase().replace(/[_\s]+/g, ' ');
}

export function matchDrink(name) {
  const key = clean(name);
  if (!key) return null;
  const slug = key.replace(/ /g, '-');
  if (DRINKS[slug]) return slug;
  if (ALIASES[key]) return ALIASES[key];
  // Longest alias contained in the text, e.g. "iced oat caramel macchiato".
  const hit = Object.keys(ALIASES)
    .filter((alias) => key.includes(alias))
    .sort((a, b) => b.length - a.length)[0];
  return hit ? ALIASES[hit] : null;
}

export function matchSize(value) {
  return SIZE_ALIASES[clean(value)] ?? null;
}

function plural(count, one, many) {
  return `${count} ${count === 1 ? one : many}`;
}

function shotStep(order, size, drink, context) {
  const count = size.shots + order.extraShots;
  const kind = [order.decaf ? 'decaf' : '', drink.ristretto ? 'ristretto' : ''].filter(Boolean).join(' ');
  const noun = kind ? `${kind} ${count === 1 ? 'shot' : 'shots'}` : (count === 1 ? 'shot espresso' : 'shots espresso');
  return { title: `${count} ${noun}`, detail: context };
}

function syrupSteps(order) {
  return order.syrups.map((syrup) => ({
    title: `${plural(syrup.pumps, 'pump', 'pumps')} ${syrup.flavor}`,
    detail: 'into the cup',
  }));
}

function baseStep(drink, size, order) {
  const count = drink.baseUnit === 'scoops' ? size.scoops : size.pumps;
  const unit = drink.baseUnit === 'scoops' ? plural(count, 'scoop', 'scoops') : plural(count, 'pump', 'pumps');
  return { title: `${unit} ${drink.base}`, detail: order.temperature === 'iced' ? 'into the cup' : 'into the cup or pitcher' };
}

function milkName(order) {
  return order.milk ? `${order.milk} milk` : 'whole milk';
}

export function buildSteps(order) {
  const drink = DRINKS[order.drink];
  const size = SIZES[order.size];
  if (!drink || !size) throw new Error('Unknown drink or size');
  const iced = order.temperature === 'iced';
  const cup = `${size.label.toLowerCase()} ${iced ? 'iced' : 'hot'} cup`;
  const steps = [];

  switch (drink.kind) {
    case 'espresso-milk':
      if (!iced) steps.push({ title: `Steam ${milkName(order)}`, detail: `start now, ${drink.foam}` });
      if (drink.base) steps.push(baseStep(drink, size, order));
      steps.push(...syrupSteps(order));
      steps.push(shotStep(order, size, drink, `into the ${cup}`));
      if (iced) {
        steps.push({ title: milkName(order), detail: 'to the top line' });
        steps.push({ title: 'Fill with ice', detail: 'then lid' });
      } else {
        steps.push({ title: 'Pour the milk', detail: `${drink.foam} on top, then lid` });
      }
      break;
    case 'espresso-water':
      steps.push(...syrupSteps(order));
      if (iced) {
        steps.push(shotStep(order, size, drink, `into the ${cup}`));
        steps.push({ title: 'Cold water', detail: 'to the top line' });
        steps.push({ title: 'Fill with ice', detail: 'then lid' });
      } else {
        steps.push({ title: 'Hot water', detail: `fill the ${cup} two thirds` });
        steps.push(shotStep(order, size, drink, 'over the water, then lid'));
      }
      break;
    case 'macchiato':
      if (!iced) steps.push({ title: `Steam ${milkName(order)}`, detail: 'start now, light foam' });
      steps.push(baseStep(drink, size, order));
      steps.push(...syrupSteps(order));
      steps.push(iced
        ? { title: milkName(order), detail: 'to the second line, then ice' }
        : { title: 'Pour the milk', detail: 'leave room for the shots' });
      steps.push(shotStep(order, size, drink, 'pour slowly on top'));
      steps.push({ title: 'Caramel drizzle', detail: 'crosshatch, then lid' });
      break;
    case 'cold-brew':
      steps.push(...syrupSteps(order));
      steps.push({ title: 'Fill with ice', detail: `${cup}, to the top line` });
      steps.push({ title: 'Cold brew', detail: order.milk ? 'leave a finger of room' : 'to the top line' });
      if (order.milk) steps.push({ title: `Splash of ${milkName(order)}`, detail: 'then lid' });
      break;
    case 'powder-milk':
      if (!iced) steps.push({ title: `Steam ${milkName(order)}`, detail: 'start now, light foam' });
      steps.push(baseStep(drink, size, order));
      steps.push(...syrupSteps(order));
      if (order.extraShots > 0) steps.push(shotStep(order, { ...size, shots: 0 }, drink, 'add to the cup'));
      steps.push(iced
        ? { title: milkName(order), detail: 'to the top line, stir, then ice' }
        : { title: 'Pour the milk', detail: 'stir, then lid' });
      break;
    default:
      throw new Error(`No builder for ${drink.kind}`);
  }
  // Every step title starts with a capital letter on the display ("Oat milk", not "oat milk").
  return steps.map((step) => ({ ...step, title: step.title.charAt(0).toUpperCase() + step.title.slice(1) }));
}

export function describeOrder(order) {
  const drink = DRINKS[order.drink];
  const size = SIZES[order.size];
  const head = `${size.label} ${order.temperature === 'iced' ? 'iced ' : ''}${drink.name.toLowerCase()}`;
  const extras = [];
  if (order.milk && order.milk !== 'whole') extras.push(`${order.milk} milk`);
  if (order.decaf) extras.push('decaf');
  if (order.extraShots > 0) extras.push(`+${plural(order.extraShots, 'shot', 'shots')}`);
  for (const syrup of order.syrups) extras.push(`${syrup.pumps} ${syrup.flavor}`);
  return { title: head, detail: extras.join(' · ') };
}
