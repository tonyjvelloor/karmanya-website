(function (root) {
  'use strict';

  var GUIDANCE = {
    'knee-pain': {
      label: 'Knee Pain & Osteoarthritis',
      protocol: 'Janu Basti (warm medicated Kerala oil reservoir) + Patra Pinda Sweda',
      summary: 'Grade 1, 2, and moderate Grade 3 knee osteoarthritis respond strongly to non-surgical joint lubrication (Janu Basti) & herbal poultices. Bring your standing knee X-ray for Dr. Tejasvi Mulik to verify joint space honestly.',
    },
    'back-pain-sciatica': {
      label: 'Back Pain, Slip Disc & Sciatica',
      protocol: 'Kati Basti (lumbar oil decompression) + Basti & Njavara Kizhi',
      summary: 'L4–L5 & L5–S1 disc bulges, sciatica (Gridhrasi), and chronic lumbar spasms without emergency red flags (foot drop or bladder/bowel loss) are strong candidates for non-surgical Kati Basti & nerve-soothing protocols.',
    },
    'cervical-spondylosis': {
      label: 'Cervical Spondylosis & Neck Pain',
      protocol: 'Greeva Basti (cervical oil pooling) + Nasya & Patra Pinda Sweda',
      summary: 'C5–C6 / C6–C7 disc strain, tech-neck stiffness, cervicogenic headaches, and radiating arm tingling improve significantly with localized Greeva Basti & classical Nasya without cervical surgery or collar dependency.',
    },
    'joint-arthritis': {
      label: 'Chronic Joint Pain / Frozen Shoulder',
      protocol: 'Kizhi (Podikizhi / Elakizhi) + Agnikarma & internal Rasayanas',
      summary: 'Chronic joint inflammation, frozen shoulder (Apabahuka), heel spurs, and uric acid flares respond well to targeted Kerala fomentation and physician-prescribed Kottakkal medicines.',
    },
  };

  var STATUS_NOTE = {
    'advised-surgery': 'Priority Second Opinion: Unless emergency red flags are present, a structured 7–14 day conservative evaluation can often help patients avoid or safely defer elective surgery.',
    'has-mri-xray': 'Scan Review Ready: Bring your MRI or X-ray films to your ₹500 consultation (or share them on WhatsApp after requesting a callback) for Dr. Tejasvi Mulik to review.',
    'chronic-painkillers': 'Root-Cause Shift: Long-term NSAIDs mask pain without hydrating dry cartilage or decompressing irritated nerves. Classical Basti targets tissue dehydration directly.',
    'early-symptoms': 'Best Window for Reversal: Early-stage clicking, stiffness, or posture strain responds fastest—often preventing progression to severe disc herniation or Grade 3–4 wear.',
  };

  function isProductionHost(hostname) {
    return /^(www\.)?karmanyaayurveda\.com$/.test(String(hostname || ''));
  }

  function wireWidget(container) {
    if (!container || container.__karmanyaWired) return;
    container.__karmanyaWired = true;

    var form = container.querySelector('form.karmanya-callback-form');
    if (!form) return;

    var concernInput = form.querySelector('[name="concern"]');
    var statusSelect = form.querySelector('[name="symptoms"]');
    var nameInput = form.querySelector('[name="name"]');
    var phoneInput = form.querySelector('[name="phone"]');
    var slotInput = form.querySelector('[name="timeslot"]');
    var honeypotInput = form.querySelector('[name="website"]');
    var submitBtn = form.querySelector('button[type="submit"]');
    var feedbackEl = container.querySelector('.karmanya-callback-status');
    var guidanceBox = container.querySelector('.karmanya-triage-result');
    var waShareBtn = container.querySelector('.karmanya-wa-report-link');

    var selectedConcern = (concernInput && concernInput.value) || container.getAttribute('data-concern') || 'back-pain-sciatica';
    var selectedStatus = (statusSelect && statusSelect.value) || 'has-mri-xray';

    function updateGuidance() {
      var info = GUIDANCE[selectedConcern] || GUIDANCE['back-pain-sciatica'];
      var statusText = STATUS_NOTE[selectedStatus] || STATUS_NOTE['has-mri-xray'];
      if (guidanceBox) {
        guidanceBox.innerHTML =
          '<div class="triage-result-badge">✓ Non-Surgical Assessment Recommended &bull; ' + info.protocol + '</div>' +
          '<p style="margin:6px 0 6px;font-size:0.92rem;color:#1f2937;line-height:1.55;">' + info.summary + '</p>' +
          '<p style="margin:0;font-size:0.86rem;color:#166534;font-weight:600;line-height:1.5;">' + statusText + '</p>';
        guidanceBox.hidden = false;
      }
      if (waShareBtn) {
        var msg = 'Hello Karmanya Ayurveda, I am looking for non-surgical treatment for ' + info.label +
          ' (' + selectedStatus.replace(/-/g, ' ') + '). I would like to share my reports / book a ₹500 doctor consultation.';
        waShareBtn.setAttribute('href', 'https://wa.me/919819820017?text=' + encodeURIComponent(msg));
      }
    }

    // Wire optional triage chips
    var concernChips = container.querySelectorAll('[data-triage-concern]');
    concernChips.forEach(function (chip) {
      chip.addEventListener('click', function () {
        concernChips.forEach(function (c) { c.classList.remove('active'); c.setAttribute('aria-pressed', 'false'); });
        chip.classList.add('active');
        chip.setAttribute('aria-pressed', 'true');
        selectedConcern = chip.getAttribute('data-triage-concern');
        if (concernInput) concernInput.value = selectedConcern;
        updateGuidance();
      });
    });

    var statusChips = container.querySelectorAll('[data-triage-status]');
    statusChips.forEach(function (chip) {
      chip.addEventListener('click', function () {
        statusChips.forEach(function (c) { c.classList.remove('active'); c.setAttribute('aria-pressed', 'false'); });
        chip.classList.add('active');
        chip.setAttribute('aria-pressed', 'true');
        selectedStatus = chip.getAttribute('data-triage-status');
        if (statusSelect) statusSelect.value = selectedStatus;
        updateGuidance();
      });
    });

    if (concernInput && concernInput.tagName === 'SELECT') {
      concernInput.addEventListener('change', function () {
        selectedConcern = concernInput.value || 'back-pain-sciatica';
        updateGuidance();
      });
    }
    if (statusSelect && statusSelect.tagName === 'SELECT') {
      statusSelect.addEventListener('change', function () {
        selectedStatus = statusSelect.value || 'has-mri-xray';
        updateGuidance();
      });
    }

    if (guidanceBox || waShareBtn) updateGuidance();

    var pending = false;
    var completed = false;
    var requestKey = '';
    var leadId = '';

    async function handleSubmit(event) {
      if (event && event.preventDefault) event.preventDefault();
      if (pending || completed) return;

      var booking = root.KarmanyaBooking;
      if (!booking) return;

      var name = nameInput ? nameInput.value.trim() : '';
      var rawPhone = phoneInput ? phoneInput.value : '';
      var phone = booking.cleanPhone(rawPhone);
      if (phoneInput && phoneInput.setCustomValidity) {
        phoneInput.setCustomValidity(/^[6-9]\d{9}$/.test(phone) ? '' : 'Enter a valid 10-digit Indian mobile number.');
        phoneInput.oninput = function () { phoneInput.setCustomValidity(''); };
      }
      if ((form.reportValidity && !form.reportValidity()) || name.length < 2 || !/^[6-9]\d{9}$/.test(phone)) {
        if (feedbackEl && (!form.reportValidity || name.length < 2 || !/^[6-9]\d{9}$/.test(phone))) {
          feedbackEl.setAttribute('role', 'alert');
          feedbackEl.textContent = 'Please enter your name and a valid 10-digit mobile number.';
          feedbackEl.hidden = false;
        }
        return;
      }

      var loc = root.location || { hostname: '', origin: '', pathname: '/' };
      if (!isProductionHost(loc.hostname)) {
        if (feedbackEl) {
          feedbackEl.setAttribute('role', 'status');
          feedbackEl.textContent = 'Preview only: your callback request was not sent. Please use karmanyaayurveda.com or call +91 98198 20017.';
          feedbackEl.hidden = false;
        }
        return;
      }

      var concernVal = (concernInput && concernInput.value) || selectedConcern || 'back-pain-sciatica';
      var slotVal = (slotInput && slotInput.value) || 'Callback ASAP (10 AM - 8 PM)';
      var symptomVal = (statusSelect && statusSelect.value) || selectedStatus || '';
      var angleVal = container.getAttribute('data-angle') || 'organic-inline';
      var key = JSON.stringify([name, phone, concernVal, slotVal, symptomVal]);
      if (key !== requestKey) {
        requestKey = key;
        leadId = booking.newLeadId();
      }

      pending = true;
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = 'Requesting Doctor Callback…';
      }
      if (feedbackEl) feedbackEl.hidden = true;

      var payload = {
        name: name,
        phone: phone,
        concern: concernVal,
        timeslot: slotVal,
        symptoms: symptomVal,
        angle: angleVal,
        lead_id: leadId,
        website: honeypotInput ? honeypotInput.value : '',
        page: loc.origin + loc.pathname,
      };

      try {
        await booking.send(payload);
      } catch (_) {
        if (feedbackEl) {
          feedbackEl.setAttribute('role', 'alert');
          feedbackEl.innerHTML = 'We could not confirm your request right now. Please call <a href="tel:+919819820017" style="color:#991b1b;font-weight:700;">+91 98198 20017</a> or message us on WhatsApp for immediate slot confirmation.';
          feedbackEl.hidden = false;
        }
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.textContent = 'Retry Callback Request';
        }
        pending = false;
        return;
      }

      completed = true;
      pending = false;
      form.hidden = true;
      var info = GUIDANCE[concernVal] || { label: concernVal };
      var waMsg = encodeURIComponent('Hello Karmanya Ayurveda, I just requested a doctor callback for ' + info.label + '. I would like to share my MRI/X-ray reports or confirm my ₹500 consultation slot.');
      if (feedbackEl) {
        feedbackEl.setAttribute('role', 'status');
        feedbackEl.className = 'karmanya-callback-status is-success';
        feedbackEl.innerHTML =
          '<strong>✓ Callback Request Received!</strong> Our Pimple Saudagar clinic desk will call you shortly (OPD: 10 AM – 8 PM daily) to confirm your ₹500 consultation with Dr. Tejasvi Mulik.' +
          '<div style="margin-top:12px;display:flex;gap:10px;flex-wrap:wrap;">' +
          '<a href="https://wa.me/919819820017?text=' + waMsg + '" target="_blank" rel="noopener" style="display:inline-flex;align-items:center;gap:6px;background:#25D366;color:#fff;padding:9px 16px;border-radius:8px;font-weight:700;font-size:0.88rem;text-decoration:none;">📲 Send MRI / X-Ray on WhatsApp</a>' +
          '<a href="tel:+919819820017" style="display:inline-flex;align-items:center;gap:6px;background:#1a3d2b;color:#fff;padding:9px 16px;border-radius:8px;font-weight:700;font-size:0.88rem;text-decoration:none;">📞 Call Clinic Now</a>' +
          '</div>';
        feedbackEl.hidden = false;
        if (feedbackEl.focus) feedbackEl.focus();
      }

      try {
        if (typeof root.gtag === 'function') {
          root.gtag('event', 'conversion', {
            send_to: 'AW-18375933203/91coCMuK5uscEJP6qbpE',
            transaction_id: leadId,
          });
        }
        if (Array.isArray(root.dataLayer)) {
          root.dataLayer.push({ event: 'organic_callback_submitted', concern: concernVal });
        }
      } catch (_) { /* Analytics must never affect a received booking. */ }
    }

    form.addEventListener('submit', handleSubmit);
    container.__handleSubmit = handleSubmit;
  }

  function initAll() {
    if (!root.document || !root.document.querySelectorAll) return;
    var widgets = root.document.querySelectorAll('.karmanya-inline-callback');
    for (var i = 0; i < widgets.length; i++) {
      wireWidget(widgets[i]);
    }
  }

  root.KarmanyaInlineCallback = { initAll: initAll, wireWidget: wireWidget, isProductionHost: isProductionHost };

  if (root.document && root.document.addEventListener) {
    if (root.document.readyState === 'loading') {
      root.document.addEventListener('DOMContentLoaded', initAll);
    } else {
      initAll();
    }
  }
})(typeof window !== 'undefined' ? window : globalThis);
