// Turning a sticker photo or a spoken order into a validated BrewCue order.
// Pure functions only, so they run under plain Node tests.

import { DRINKS, MILKS, matchDrink, matchSize } from './recipes.js';

export const MAX_EXTRA_SHOTS = 4;
export const MAX_PUMPS = 10;

export const ORDER_PROMPT = [
  'This photo shows a coffee shop order sticker on a cup.',
  'Read the order and reply with JSON only, no other text, in this shape:',
  '{"readable": true, "drink": "latte", "size": "small|medium|large",',
  ' "temperature": "hot|iced", "milk": "whole|skim|oat|almond|soy|null",',
  ' "extraShots": 0, "decaf": false, "syrups": [{"flavor": "vanilla", "pumps": 2}]}',
  'Rules: copy only what the sticker says; use null or 0 for anything not printed;',
  '"+1 SHOT" or "EXTRA SHOT" means extraShots 1; "ICED" means temperature iced;',
  'if there is no readable order sticker, reply {"readable": false}.',
].join('\n');

// Shown only when no camera exists (the Studio simulator), and always labeled as a sample.
export const SAMPLE_STICKER = {
  drink: 'latte', size: 'large', temperature: 'iced', milk: 'oat',
  extraShots: 1, decaf: false, syrups: [{ flavor: 'vanilla', pumps: 2 }],
};

function toInt(value, fallback) {
  const n = typeof value === 'string' ? Number.parseInt(value, 10) : value;
  return Number.isInteger(n) ? n : fallback;
}

function clamp(n, lo, hi) {
  return Math.min(hi, Math.max(lo, n));
}

// Accepts loose input (model JSON or conversation parameters) and returns
// { ok: true, order } or { ok: false, reason } with a short, user-facing reason.
export function normalizeOrder(raw) {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {
    return { ok: false, reason: 'No order found' };
  }
  if (raw.readable === false) return { ok: false, reason: 'Sticker not readable' };

  const drink = matchDrink(raw.drink);
  if (!drink) return { ok: false, reason: raw.drink ? `Unknown drink: ${String(raw.drink).slice(0, 24)}` : 'No drink on the sticker' };

  const size = matchSize(raw.size) ?? 'medium';
  const info = DRINKS[drink];
  let temperature = String(raw.temperature ?? '').toLowerCase() === 'iced' ? 'iced' : 'hot';
  if (/\biced\b/i.test(String(raw.drink))) temperature = 'iced';
  if (info.icedOnly) temperature = 'iced';
  if (info.hotOnly && temperature === 'iced') {
    return { ok: false, reason: `${info.name} is hot only` };
  }

  const milkRaw = String(raw.milk ?? '').trim().toLowerCase();
  const milk = MILKS.find((m) => milkRaw.startsWith(m)) ?? null;

  const extraShots = clamp(toInt(raw.extraShots, 0), 0, MAX_EXTRA_SHOTS);
  const decaf = raw.decaf === true || String(raw.decaf).toLowerCase() === 'true';

  // Page data can arrive with nested values serialized as JSON text (seen in the Ink web runtime).
  let syrupList = raw.syrups;
  if (typeof syrupList === 'string') {
    try { syrupList = JSON.parse(syrupList); } catch { syrupList = []; }
  }
  const syrups = (Array.isArray(syrupList) ? syrupList : [])
    .map((s) => ({
      flavor: String(s?.flavor ?? '').trim().toLowerCase().slice(0, 20),
      pumps: clamp(toInt(s?.pumps, 0), 0, MAX_PUMPS),
    }))
    .filter((s) => s.flavor && s.pumps > 0)
    .slice(0, 3);

  return { ok: true, order: { drink, size, temperature, milk, extraShots, decaf, syrups } };
}

// The model may wrap JSON in prose or code fences; take the first {...} object.
export function parseModelText(text) {
  const source = String(text ?? '');
  const start = source.indexOf('{');
  const end = source.lastIndexOf('}');
  if (start < 0 || end <= start) return { ok: false, reason: 'No order found' };
  try {
    return normalizeOrder(JSON.parse(source.slice(start, end + 1)));
  } catch {
    return { ok: false, reason: 'Could not read the reply' };
  }
}

// Encoded photo bytes → Data URL for the model's image_url input.
// Converts in 32 KB chunks so String.fromCharCode never gets too many arguments.
export function toDataUrl(bytes, mimeType) {
  const view = bytes instanceof Uint8Array ? bytes
    : ArrayBuffer.isView(bytes) ? new Uint8Array(bytes.buffer, bytes.byteOffset, bytes.byteLength)
    : new Uint8Array(bytes);
  let binary = '';
  for (let offset = 0; offset < view.length; offset += 0x8000) {
    binary += String.fromCharCode(...view.subarray(offset, offset + 0x8000));
  }
  return `data:${mimeType || 'image/jpeg'};base64,${btoa(binary)}`;
}
