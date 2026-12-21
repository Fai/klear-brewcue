<script def>
{
  "navigationBarTitleText": "BrewCue",
  "description": "Open when a barista wants help making a drink. With no order, the page reads the cup's order sticker with the camera. When the user says the order, pass it as structured fields.",
  "schema": {
    "data": {
      "type": "object",
      "properties": {
        "drink": { "type": "string", "description": "Drink name, for example latte, cappuccino, flat white, americano, mocha, caramel macchiato, cold brew, matcha latte, chai latte, hot chocolate." },
        "size": { "type": "string", "enum": ["small", "medium", "large"] },
        "temperature": { "type": "string", "enum": ["hot", "iced"] },
        "milk": { "type": "string", "enum": ["whole", "skim", "oat", "almond", "soy"] },
        "extraShots": { "type": "integer", "minimum": 0, "maximum": 4 },
        "decaf": { "type": "boolean" },
        "syrups": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "flavor": { "type": "string" },
              "pumps": { "type": "integer", "minimum": 1, "maximum": 10 }
            }
          }
        }
      }
    }
  }
}
</script>

<script setup>
import wx from 'wx';
import { buildSteps, describeOrder } from '../../lib/recipes.js';
import { ORDER_PROMPT, SAMPLE_STICKER, normalizeOrder, parseModelText, toDataUrl } from '../../lib/order.js';

const VOICE = 'English_radiant_girl';
const MODEL_TIMEOUT_MS = 20000;
// Camera settings to try in order; the first that returns a photo wins.
const PHOTO_ATTEMPTS = [
  { quality: 'high', mode: 'telephoto', enableSystemPreview: true },
  { quality: 'high', mode: 'default', enableSystemPreview: true },
  { quality: 'high', mode: 'default', enableSystemPreview: false },
];
// Size in bytes of a photo payload (Uint8Array, ArrayBuffer or another typed view).
const photoBytes = (data) => (data && data.byteLength) || 0;
// One temple touch may arrive as both Enter and GlobalHook; treat presses this close together as one.
// Tune on the device after recording the real event sequence.
const DUPLICATE_PRESS_MS = 300;

const READY = {
  phase: 'ready',
  label: 'READY',
  title: 'Look at the cup sticker',
  detail: 'BrewCue reads the order for you',
  hint: 'Tap or nod: read sticker',
  dots: [],
  sample: false,
  titleCls: 'title',
};

// Ink text wraps mid-word, so long titles drop to a smaller size instead of breaking.
const LONG_TITLE_CHARS = 20;

function spoken(text) {
  return String(text).replace(/ · /g, ', ').replace(/\+/g, 'plus ');
}

function minutesSeconds(ms) {
  const total = Math.max(0, Math.round(ms / 1000));
  const m = Math.floor(total / 60);
  const s = String(total % 60).padStart(2, '0');
  return `${m}:${s}`;
}

function withTimeout(promise, ms) {
  let timer;
  const timeout = new Promise((_, reject) => {
    timer = setTimeout(() => reject(new Error('timeout')), ms);
  });
  return Promise.race([promise, timeout]).finally(() => clearTimeout(timer));
}

export default {
  data: { ...READY, voiceOn: true },

  onLoad(query) {
    this._op = 0;
    this._steps = [];
    this._index = 0;
    this._order = null;
    this._summary = null;
    this._startedAt = 0;
    this._lastPressAt = 0;
    this._visible = true;
    if (typeof this.enableWorldAwareness === 'function') this.enableWorldAwareness();
    // An order spoken to the assistant ("Hi Rokid, open BrewCue, large iced latte…") arrives here.
    // It is applied in onReady: in the web preview, a setData during onLoad updated only part of the screen.
    this._spokenOrder = query && typeof query === 'object' && query.drink ? query : null;
  },

  onReady() {
    if (!this._spokenOrder) return;
    const result = normalizeOrder(this._spokenOrder);
    this._spokenOrder = null;
    if (result.ok) {
      this._confirm(result.order, 'SPOKEN ORDER', false);
    } else {
      this._fail(result.reason, 'Tap or nod: read sticker instead');
    }
  },

  onShow() { this._visible = true; },
  onHide() { this._visible = false; },
  onUnload() { this._visible = false; this._op += 1; },

  // ---- input ----------------------------------------------------------

  onKeyUp(event) {
    const code = event && event.code;
    const phase = this.data.phase;
    if (code === 'Enter' || code === 'GlobalHook') {
      if (typeof event.preventDefault === 'function') event.preventDefault();
      this._press(this._primary);
    } else if (code === 'ArrowDown' && phase === 'step') {
      if (typeof event.preventDefault === 'function') event.preventDefault();
      this._press(this._primary);
    } else if (code === 'ArrowDown' && phase === 'error' && this._canUseSample) {
      if (typeof event.preventDefault === 'function') event.preventDefault();
      this._press(this._useSample);
    } else if (code === 'ArrowUp' && (phase === 'step' || phase === 'confirm')) {
      if (typeof event.preventDefault === 'function') event.preventDefault();
      this._press(this._back);
    }
    // Backspace keeps the host's default: go back or close BrewCue.
  },

  onHeadGesture(event) {
    if (!this._visible || !event) return;
    if (event.gesture === 'nod') this._press(this._primary);
    if (event.gesture === 'shake') this._press(this._shake);
  },

  onPrimaryTap() {
    this._press(this._primary);
  },

  _press(action) {
    const now = Date.now();
    if (now - this._lastPressAt < DUPLICATE_PRESS_MS) return;
    this._lastPressAt = now;
    action.call(this);
  },

  _primary() {
    switch (this.data.phase) {
      case 'ready':
      case 'error':
        this.readSticker();
        break;
      case 'confirm':
        this._startSteps();
        break;
      case 'step':
        this._next();
        break;
      case 'done':
        this._op += 1;
        this._set({ ...READY });
        break;
      default:
        break; // capturing or reading: busy
    }
  },

  _back() {
    if (this.data.phase === 'confirm') this.readSticker();
    if (this.data.phase === 'step' && this._index > 0) {
      this._index -= 1;
      this._showStep(true);
    }
  },

  _shake() {
    if (this.data.phase === 'step') this._say(this._stepSpeech());
    if (this.data.phase === 'confirm') this.readSticker();
  },

  // ---- reading the sticker --------------------------------------------

  async readSticker() {
    const op = ++this._op;
    this._set({
      phase: 'capturing', label: 'CAMERA', title: 'Hold the sticker in view',
      detail: 'Taking the photo…', hint: '', dots: [], sample: false,
    });

    let camera = null;
    try { camera = wx.media.createCameraContext(); } catch (error) { camera = null; }
    if (!camera) {
      // No camera here (the Studio simulator): show the labeled sample, never a silent substitute.
      this._confirm(normalizeOrder(SAMPLE_STICKER).order, 'SAMPLE', true);
      return;
    }

    // Try the zoomed photo first, then fall back to plainer settings: not every
    // device supports every mode or the system preview.
    let photo = null;
    let message = '';
    for (const options of PHOTO_ATTEMPTS) {
      try {
        const result = await camera.takePhoto(options);
        if (!result || !result.data || !photoBytes(result.data)) throw new Error('empty photo');
        photo = result;
        break;
      } catch (error) {
        message = String((error && error.message) || error);
        console.warn('[BrewCue] takePhoto failed with', JSON.stringify(options), ':', message);
        if (op !== this._op) return;
      }
    }
    if (op !== this._op) return;
    if (!photo) {
      // A host without a working camera (the web preview) lands here: offer the labeled sample.
      this._fail(
        /permission|denied|not allowed/i.test(message) ? 'Camera permission needed' : 'No photo from the camera',
        'Tap: try again · Down: sample sticker',
        true,
        message,
      );
      return;
    }
    if (op !== this._op) return;
    console.log('[BrewCue] photo', photo.mimeType, photoBytes(photo.data), 'bytes');

    try {
      this._set({ phase: 'reading', label: 'READING', title: 'Reading the order…', detail: '', hint: '' });
      const startedAt = Date.now();
      const result = await withTimeout(this._askModel(toDataUrl(photo.data, photo.mimeType)), MODEL_TIMEOUT_MS);
      if (op !== this._op) return;
      console.log('[BrewCue] model answered in', Date.now() - startedAt, 'ms');
      if (!result.ok) {
        this._fail(result.reason, 'Tap or nod: try again, or say the order');
        return;
      }
      console.log('[BrewCue] order', JSON.stringify(result.order));
      this._confirm(result.order, 'ORDER', false);
    } catch (error) {
      if (op !== this._op) return;
      const message = String((error && error.message) || error);
      console.warn('[BrewCue] reading the order failed:', message);
      this._fail(message === 'timeout' ? 'Reading took too long' : 'Could not read the sticker', 'Tap or nod: try again, or say the order');
    }
  },

  _useSample() {
    this._op += 1;
    this._confirm(normalizeOrder(SAMPLE_STICKER).order, 'SAMPLE', true);
  },

  async _askModel(imageUrl) {
    if (typeof LanguageModel === 'undefined' || (await LanguageModel.availability()) !== 'available') {
      return { ok: false, reason: 'Order reader is offline' };
    }
    const session = await LanguageModel.create();
    try {
      const text = await session.prompt([{
        role: 'user',
        content: [
          { type: 'text', text: ORDER_PROMPT },
          { type: 'image_url', image_url: { url: imageUrl } },
        ],
      }]);
      return parseModelText(text);
    } finally {
      session.destroy();
    }
  },

  // ---- screens ---------------------------------------------------------

  _confirm(order, label, sample) {
    this._order = order;
    this._steps = buildSteps(order);
    this._summary = describeOrder(order);
    this._set({
      phase: 'confirm',
      label,
      title: this._summary.title,
      detail: this._summary.detail || 'No changes',
      hint: 'Tap or nod: start · Up: retake',
      dots: [],
      sample,
    });
    this._say(spoken([this._summary.title, this._summary.detail].filter(Boolean).join(' · ')));
  },

  _startSteps() {
    this._index = 0;
    this._startedAt = Date.now();
    this._showStep(true);
  },

  _next() {
    if (this._index < this._steps.length - 1) {
      this._index += 1;
      this._showStep(true);
    } else {
      this._finish();
    }
  },

  _showStep(speak) {
    const step = this._steps[this._index];
    const last = this._index === this._steps.length - 1;
    this._set({
      phase: 'step',
      label: `STEP ${this._index + 1}/${this._steps.length}`,
      title: step.title,
      detail: step.detail,
      hint: last ? 'Tap or nod: done · Up: back' : 'Tap or nod: next · Up: back',
      dots: this._steps.map((_, i) => ({ key: `d${i}`, cls: i === this._index ? 'dot dot-on' : (i < this._index ? 'dot dot-past' : 'dot') })),
    });
    if (speak) this._say(this._stepSpeech());
  },

  _stepSpeech() {
    const step = this._steps[this._index];
    return step ? `${step.title}, ${step.detail}` : '';
  },

  _finish() {
    const time = minutesSeconds(Date.now() - this._startedAt);
    this._set({
      phase: 'done',
      label: 'DONE',
      title: 'Done',
      detail: `${this._summary.title} · made in ${time}`,
      hint: 'Tap or nod: next order',
      dots: [],
    });
    this._say('Done');
  },

  _set(patch) {
    if (typeof patch.title === 'string') {
      patch.titleCls = patch.title.length > LONG_TITLE_CHARS ? 'title title-long' : 'title';
    }
    this.setData(patch);
  },

  _fail(reason, hint, canUseSample = false, cause = '') {
    this._canUseSample = canUseSample;
    // The cause (the device's own error text) is shown small so a test on the glasses needs no log.
    const detail = cause ? cause.slice(0, 80) : '';
    this._set({ phase: 'error', label: 'TRY AGAIN', title: reason, detail, hint, dots: [], sample: false });
  },

  _say(text) {
    if (!this.data.voiceOn || !text) return;
    try {
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.voice = VOICE;
      speechSynthesis.speak(utterance, 'immediate');
    } catch (error) {
      // Speech is a bonus; the screen already shows the step.
    }
  },
};
</script>

<page class="page">
  <view class="screen">
    <view class="top">
      <text class="brand">BREWCUE</text>
      <text class="label">{{label}}</text>
    </view>

    <view class="main">
      <text class="{{titleCls}}">{{title}}</text>
      <text class="detail" ink:if="{{detail}}">{{detail}}</text>
    </view>

    <view class="dots" ink:if="{{phase === 'step'}}">
      <view class="{{item.cls}}" ink:for="{{dots}}" ink:key="key"></view>
    </view>

    <text class="sample" ink:if="{{sample}}">Sample sticker, not read from a cup</text>

    <button class="hint" bindtap="onPrimaryTap" ink:if="{{hint}}">{{hint}}</button>
  </view>
</page>

<style>
.page {
  width: 100%;
  height: 100%;
  background-color: #000000;
  color: #40ff5e;
}

/* Safe insets live on an inner view: the preview runtime ignored padding on the page root. */
.screen {
  width: 100%;
  height: 100%;
  padding: 12px 16px;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
}

.top {
  display: flex;
  flex-direction: row;
  justify-content: space-between;
  padding-bottom: 8px;
  border-bottom: 1px solid rgba(64, 255, 94, 0.24);
}

.brand {
  font-size: 13px;
  letter-spacing: 2px;
  color: rgba(64, 255, 94, 0.72);
}

.label {
  font-size: 13px;
  font-weight: 600;
  color: #40ff5e;
}

.main {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.title {
  font-size: 30px;
  font-weight: 600;
  line-height: 36px;
  color: #40ff5e;
}

.title-long {
  font-size: 24px;
  line-height: 30px;
}

.detail {
  margin-top: 8px;
  font-size: 17px;
  line-height: 23px;
  color: rgba(64, 255, 94, 0.8);
}

.dots {
  display: flex;
  flex-direction: row;
  gap: 6px;
  margin-bottom: 10px;
}

.dot {
  width: 18px;
  height: 4px;
  border-radius: 2px;
  background-color: rgba(64, 255, 94, 0.2);
}

.dot-past {
  background-color: rgba(64, 255, 94, 0.5);
}

.dot-on {
  background-color: #40ff5e;
}

.sample {
  margin-bottom: 8px;
  padding: 4px 8px;
  font-size: 12px;
  color: rgba(64, 255, 94, 0.8);
  border: 1px dashed rgba(64, 255, 94, 0.5);
  border-radius: 4px;
}

.hint {
  padding: 6px 0;
  font-size: 14px;
  text-align: left;
  color: rgba(64, 255, 94, 0.8);
  background-color: transparent;
  border: none;
  border-top: 1px solid rgba(64, 255, 94, 0.24);
  border-radius: 0;
}
</style>
