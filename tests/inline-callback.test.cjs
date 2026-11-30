const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const repo = path.resolve(__dirname, '..');
const widgetCode = fs.readFileSync(path.join(repo, 'public/js/inline-callback.js'), 'utf8');
const leadId = 'consult-11111111-1111-4111-8111-111111111111';

function makeWidget(send, hostname = 'karmanyaayurveda.com', overrides = {}) {
  const mkInput = (name, value = '') => ({
    name,
    value,
    tagName: 'INPUT',
    validity: '',
    setCustomValidity(v) { this.validity = v; },
    addEventListener() {},
  });
  const fields = {
    concern: mkInput('concern', overrides.concern || 'knee-pain'),
    symptoms: mkInput('symptoms', overrides.symptoms || 'advised-surgery'),
    name: mkInput('name', overrides.name ?? 'Ramesh Kulkarni'),
    phone: mkInput('phone', overrides.phone ?? '9876543210'),
    timeslot: mkInput('timeslot', overrides.timeslot || 'Today Evening (4 PM - 8 PM)'),
    website: mkInput('website', overrides.website || ''),
  };
  const button = { disabled: false, textContent: 'Request Doctor Callback' };
  const feedback = {
    hidden: true, textContent: '', innerHTML: '', className: 'karmanya-callback-status', attrs: {},
    setAttribute(k, v) { this.attrs[k] = v; },
    focus() {},
  };
  const guidance = { hidden: true, innerHTML: '' };
  const waBtn = { attrs: {}, setAttribute(k, v) { this.attrs[k] = v; } };
  const form = {
    hidden: false,
    reportValidity: () => true,
    querySelector(sel) {
      const m = sel.match(/\[name="(.+?)"\]/);
      if (m) return fields[m[1]] || null;
      if (sel === 'button[type="submit"]') return button;
      return null;
    },
    addEventListener() {},
  };
  const container = {
    attrs: { 'data-concern': fields.concern.value, 'data-angle': 'organic-condition' },
    getAttribute(k) { return this.attrs[k] || null; },
    querySelector(sel) {
      if (sel === 'form.karmanya-callback-form') return form;
      if (sel === '.karmanya-callback-status') return feedback;
      if (sel === '.karmanya-triage-result') return guidance;
      if (sel === '.karmanya-wa-report-link') return waBtn;
      return null;
    },
    querySelectorAll() { return []; },
  };
  const gtagCalls = [];
  const dataLayer = [];
  const win = {
    KarmanyaBooking: {
      cleanPhone: (v) => String(v || '').replace(/\D/g, '').replace(/^91(?=\d{10}$)/, ''),
      newLeadId: () => leadId,
      send,
    },
    gtag: (...args) => gtagCalls.push(args),
    dataLayer,
    location: { hostname, origin: 'https://' + hostname, pathname: '/conditions/knee-joint-pain/' },
    document: { readyState: 'complete', querySelectorAll: () => [container], addEventListener() {} },
  };
  vm.runInNewContext(widgetCode, { window: win, globalThis: win, encodeURIComponent });
  return { container, form, fields, button, feedback, guidance, waBtn, gtagCalls, dataLayer };
}

test('inline callback submits acknowledged lead once and fires anonymous conversion', async () => {
  const sent = [];
  const w = makeWidget(async (payload) => {
    sent.push(payload);
    return { ok: true, leadId };
  });
  await w.container.__handleSubmit({ preventDefault() {} });
  await w.container.__handleSubmit({ preventDefault() {} }); // double-click ignored
  assert.equal(sent.length, 1);
  assert.equal(sent[0].phone, '9876543210');
  assert.equal(sent[0].concern, 'knee-pain');
  assert.equal(sent[0].symptoms, 'advised-surgery');
  assert.equal(sent[0].page, 'https://karmanyaayurveda.com/conditions/knee-joint-pain/');
  assert.equal(w.form.hidden, true);
  assert.match(w.feedback.innerHTML, /Callback Request Received/);
  assert.equal(w.gtagCalls.length, 1);
  assert.deepEqual(Object.keys(w.gtagCalls[0][2]).sort(), ['send_to', 'transaction_id']);
  assert.equal(w.dataLayer.length, 1);
});

test('inline callback keeps form retryable with same lead_id and zero conversions on failure', async () => {
  const ids = [];
  const w = makeWidget(async (payload) => {
    ids.push(payload.lead_id);
    throw new Error('upstream timeout');
  });
  await w.container.__handleSubmit({ preventDefault() {} });
  await w.container.__handleSubmit({ preventDefault() {} });
  assert.equal(ids.length, 2);
  assert.equal(ids[0], ids[1]);
  assert.equal(w.form.hidden, false);
  assert.equal(w.button.disabled, false);
  assert.equal(w.gtagCalls.length, 0);
  assert.match(w.feedback.innerHTML, /\+91 98198 20017/);
});

test('inline callback blocks preview hostnames and invalid phone numbers without sending', async () => {
  let called = false;
  const preview = makeWidget(async () => { called = true; }, 'karmanya-preview.vercel.app');
  await preview.container.__handleSubmit({ preventDefault() {} });
  assert.equal(called, false);
  assert.match(preview.feedback.textContent, /Preview only/);

  const badPhone = makeWidget(async () => { called = true; }, 'karmanyaayurveda.com', { phone: '12345' });
  await badPhone.container.__handleSubmit({ preventDefault() {} });
  assert.equal(called, false);
  assert.equal(badPhone.gtagCalls.length, 0);
});
