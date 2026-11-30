import json
import os
import sys
import shutil
import re
import urllib.parse

def render_template(template_str, data):
    def list_replacer(match):
        key = match.group(1)
        inner_content = match.group(2)
        keys = key.split('.')
        val = data
        for k in keys:
            if isinstance(val, dict):
                val = val.get(k, None)
            else:
                val = None
        if isinstance(val, list):
            output = ""
            for item in val:
                if isinstance(item, dict):
                    output += render_template(inner_content, item)
                else:
                    output += inner_content.replace('{{.}}', str(item))
            return output
        return ""

    template_str = re.sub(r'\{\{#([\w.]+)\}\}(.*?)\{\{/\1\}\}', list_replacer, template_str, flags=re.DOTALL)
    
    def key_replacer(match):
        key = match.group(1)
        keys = key.split('.')
        val = data
        for k in keys:
            if isinstance(val, dict):
                val = val.get(k, "")
            else:
                return ""
        return str(val)
        
    return re.sub(r'\{\{([\w.]+)\}\}', key_replacer, template_str)

def validate_claims(claims_path):
    if not os.path.exists(claims_path):
        return []
    with open(claims_path, 'r') as f:
        claims = json.load(f)
    
    errors = []
    for claim in claims:
        if claim['status'] != 'approved' and claim['status'] != 'rejected':
            errors.append(f"Unresolved claim blocks build: {claim['id']} is '{claim['status']}'")
        if claim['status'] == 'approved':
            if not claim.get('approved_by'):
                errors.append(f"Approved claim missing reviewer: {claim['id']}")
            if not claim.get('approved_at'):
                errors.append(f"Approved claim missing date: {claim['id']}")
            if not claim.get('review_expires'):
                errors.append(f"Approved claim missing expiration date: {claim['id']}")
    return errors

def validate_page(page, page_type):
    errors = []
    if 'seo' not in page or 'meta_title' not in page['seo']:
        errors.append(f"Missing seo.meta_title in {page.get('id', page.get('slug'))}")
    if 'seo' not in page or 'meta_description' not in page['seo']:
        errors.append(f"Missing seo.meta_description in {page.get('id', page.get('slug'))}")
    if page_type in ['condition', 'treatment']:
        if 'safety' not in page:
            errors.append(f"Missing safety block in {page.get('id')}")
        elif 'emergency_rule' not in page['safety']:
            errors.append(f"Missing safety.emergency_rule in {page.get('id')}")
    if page_type == 'condition' and 'disclaimer' not in page.get('safety', {}):
        errors.append(f"Missing safety.disclaimer in condition {page.get('id')}")
    if page_type == 'treatment' and 'suitability' not in page.get('safety', {}):
        errors.append(f"Missing safety.suitability in treatment {page.get('id')}")
    if page_type in ['condition', 'treatment'] and ('metadata' not in page or 'reviewed_by' not in page['metadata']):
        errors.append(f"Missing metadata.reviewed_by in {page.get('id')}")
    return errors

def build_aeo_direct_answer(label, body_html):
    return f"""
            <div class="aeo-direct-answer" data-speakable="true">
                <span class="aeo-direct-answer-label">✦ {label}</span>
                <p>{body_html}</p>
            </div>"""


def build_doctor_section_html():
    return """
            <div class="content-section" style="background: linear-gradient(135deg, #fdfbf7 0%, #ffffff 100%); border: 1.5px solid var(--color-border);">
                <div style="display: flex; gap: 22px; align-items: flex-start; flex-wrap: wrap;">
                    <img src="/images/doctors/dr-tejasvi-portrait.webp" alt="Dr. Tejasvi Mulik (BAMS), Senior Consulting Ayurvedic Physician at Karmanya Ayurveda Pune" style="width: 96px; height: 96px; border-radius: 50%; object-fit: cover; object-position: top center; border: 3px solid var(--color-accent); flex-shrink: 0;" loading="lazy">
                    <div style="flex: 1; min-width: 240px;">
                        <span style="font-size: 0.78rem; font-weight: 800; color: var(--color-accent); text-transform: uppercase; letter-spacing: 1px;">Senior Consulting Physician &bull; 10+ Years Clinical Experience</span>
                        <h2 style="font-size: 1.55rem; margin: 4px 0 4px; color: var(--color-primary);">Dr. Tejasvi Mulik, BAMS</h2>
                        <p style="font-size: 0.9rem; font-weight: 600; color: #475569; margin: 0 0 10px;">Maharashtra University of Health Sciences &bull; Reg: MCIM-69382 &bull; Classical Ashtavaidya Lineage (Founded by Dr. Anandhu &amp; Dr. Aditya)</p>
                        <p style="font-size: 0.96rem; color: #374151; line-height: 1.65; margin: 0 0 14px;">Every patient evaluation at our single Pimple Saudagar clinic combines classical three-finger <em>Nadi Pariksha</em> with a thorough reading of your existing X-ray or MRI scans. All therapies use 100% genuine GMP formulations from Arya Vaidya Sala Kottakkal and Vaidyaratnam Oushadhasala.</p>
                        <div style="display: flex; gap: 10px; flex-wrap: wrap;">
                            <a href="/doctors/dr-tejasvi/" class="btn btn-secondary" style="padding: 8px 16px; font-size: 0.88rem;">View Doctor Profile &rarr;</a>
                            <a href="/non-surgical-pain-treatment-pune/" class="btn btn-primary" style="padding: 8px 16px; font-size: 0.88rem;">Explore Non-Surgical Pain Hub</a>
                        </div>
                    </div>
                </div>
            </div>"""


def build_visible_faqs_html(faqs, heading="Frequently Asked Questions"):
    if not faqs:
        return ""
    items = []
    for faq in faqs:
        items.append(f"""
                <div style="border-bottom: 1px solid var(--color-border); padding: 18px 0;">
                    <h3 style="font-size: 1.1rem; font-weight: 700; color: var(--color-primary); margin: 0 0 8px; line-height: 1.4;">{faq["question"]}</h3>
                    <p style="color: #475569; margin: 0; line-height: 1.7; font-size: 0.98rem;">{faq["answer"]}</p>
                </div>""")
    return f"""
            <div class="content-section" id="clinical-faqs" style="border-top: 3px solid var(--color-accent);">
                <h2 style="font-size: 1.85rem; color: var(--color-primary); margin-bottom: 8px;">{heading}</h2>
                <p style="font-size: 0.94rem; color: #64748b; margin-bottom: 12px;">Medically reviewed answers by Dr. Tejasvi Mulik (BAMS) &bull; Karmanya Ayurveda Chikitsalaya, Pimple Saudagar, Pune.</p>
                {"".join(items)}
            </div>"""


def build_inline_callback_html(default_concern="back-pain-sciatica", mode="compact", heading=None, subtitle=None, angle="organic-inline", location_label=None):
    concern_options = [
        ("back-pain-sciatica", "Back Pain / Slip Disc / Sciatica"),
        ("knee-pain", "Knee Pain / Osteoarthritis"),
        ("cervical-spondylosis", "Cervical Spondylosis / Neck Pain"),
        ("joint-arthritis", "Frozen Shoulder / Heel / Joint Pain"),
    ]
    if not heading:
        if mode == "triage":
            heading = "Check If You Qualify for Non-Surgical Relief & Request a Doctor Callback"
        elif location_label:
            heading = f"Visiting from {location_label}? Request a Priority ₹500 Consultation Callback"
        else:
            heading = "Have an MRI or X-Ray? Request a Priority ₹500 Physician Callback"
    if not subtitle:
        subtitle = "No generic packages. Dr. Tejasvi Mulik (BAMS) evaluates your scans & Nadi Pariksha at our Pimple Saudagar clinic (Open Mon–Sun, 10 AM – 8 PM)."

    triage_block = ""
    concern_field_html = ""
    if mode == "triage":
        c_chips = "".join([
            f'<button type="button" class="triage-chip{" active" if slug == default_concern else ""}" data-triage-concern="{slug}" aria-pressed="{"true" if slug == default_concern else "false"}">{label}</button>'
            for slug, label in concern_options
        ])
        triage_block = f"""
                    <div style="font-size: 0.78rem; font-weight: 800; color: var(--color-primary); text-transform: uppercase; letter-spacing: 0.5px;">1. Confirm Primary Pain Area:</div>
                    <div class="triage-chip-group" role="group" aria-label="Pain area">{c_chips}</div>
                    <div style="font-size: 0.78rem; font-weight: 800; color: var(--color-primary); text-transform: uppercase; letter-spacing: 0.5px;">2. Current Clinical Status:</div>
                    <div class="triage-chip-group" role="group" aria-label="Report status">
                        <button type="button" class="triage-chip active" data-triage-status="has-mri-xray" aria-pressed="true">Have MRI / X-Ray Report</button>
                        <button type="button" class="triage-chip" data-triage-status="advised-surgery" aria-pressed="false">Advised Surgery (2nd Opinion)</button>
                        <button type="button" class="triage-chip" data-triage-status="chronic-painkillers" aria-pressed="false">Pain 3+ Months / Painkillers</button>
                        <button type="button" class="triage-chip" data-triage-status="early-symptoms" aria-pressed="false">Early Stiffness / Clicking</button>
                    </div>
                    <div class="karmanya-triage-result" aria-live="polite"></div>"""
        concern_field_html = f'<input type="hidden" name="concern" value="{default_concern}"><input type="hidden" name="symptoms" value="has-mri-xray">'
    else:
        opts = "".join([
            f'<option value="{slug}"{" selected" if slug == default_concern else ""}>{label}</option>'
            for slug, label in concern_options
        ])
        concern_field_html = f"""
                        <div class="karmanya-callback-grid">
                            <div class="karmanya-field">
                                <label>Primary Concern</label>
                                <select name="concern">{opts}<option value="panchakarma-wellness">Panchakarma / Wellness / Other</option></select>
                            </div>
                            <div class="karmanya-field">
                                <label>Report / Pain Status</label>
                                <select name="symptoms">
                                    <option value="has-mri-xray">Have MRI / X-Ray Report</option>
                                    <option value="advised-surgery">Advised Surgery (Need 2nd Opinion)</option>
                                    <option value="chronic-painkillers">Chronic Pain (3+ Months)</option>
                                    <option value="early-symptoms">Early Symptoms / First Consult</option>
                                </select>
                            </div>
                        </div>"""

    return f"""
            <div class="karmanya-inline-callback" data-concern="{default_concern}" data-angle="{angle}">
                <span class="karmanya-callback-kicker">🟢 Direct Clinic Callback &bull; ₹500 Physician Evaluation</span>
                <h3>{heading}</h3>
                <p style="margin: 0 0 14px; color: #475569; font-size: 0.94rem; line-height: 1.55;">{subtitle}</p>
                {triage_block}
                <form class="karmanya-callback-form" novalidate>
                    {concern_field_html}
                    <div class="karmanya-hp-field" aria-hidden="true">
                        <label>Leave empty <input type="text" name="website" tabindex="-1" autocomplete="off"></label>
                    </div>
                    <div class="karmanya-callback-grid">
                        <div class="karmanya-field">
                            <label>Patient Name *</label>
                            <input type="text" name="name" required minlength="2" maxlength="100" placeholder="Enter patient name" autocomplete="name">
                        </div>
                        <div class="karmanya-field">
                            <label>10-Digit Mobile Number *</label>
                            <input type="tel" name="phone" required placeholder="e.g. 98230 12345" autocomplete="tel">
                        </div>
                    </div>
                    <div class="karmanya-callback-grid" style="grid-template-columns: 1fr;">
                        <div class="karmanya-field">
                            <label>Preferred Callback / Visit Time</label>
                            <select name="timeslot">
                                <option value="Call Back ASAP (OPD 10 AM - 8 PM)">Call Me Back ASAP (OPD: 10 AM – 8 PM)</option>
                                <option value="Today Morning (10 AM - 2 PM)">Today Morning (10 AM – 2 PM)</option>
                                <option value="Today Evening (4 PM - 8 PM)">Today Evening (4 PM – 8 PM)</option>
                                <option value="Tomorrow Morning (10 AM - 2 PM)">Tomorrow Morning (10 AM – 2 PM)</option>
                                <option value="Tomorrow Evening (4 PM - 8 PM)">Tomorrow Evening (4 PM – 8 PM)</option>
                            </select>
                        </div>
                    </div>
                    <div class="karmanya-callback-actions">
                        <button type="submit" class="karmanya-callback-submit">Request Doctor Callback (₹500 Consult) &rarr;</button>
                        <a href="tel:+919819820017" onclick="if(typeof gtag==='function'){{gtag('event','conversion',{{'send_to':'AW-18375933203/cmqfCOzFoKQdEJP6qbpE'}});}}" class="btn btn-secondary" style="padding: 12px 16px; font-weight: 700; font-size: 0.9rem;">📞 Call +91 98198 20017</a>
                        <a href="https://wa.me/919819820017" target="_blank" rel="noopener" class="karmanya-wa-report-link btn" style="background: #25D366; color: #fff; padding: 12px 16px; font-weight: 700; font-size: 0.9rem; text-decoration: none;">📲 WhatsApp MRI</a>
                    </div>
                    <p style="margin: 10px 0 0; font-size: 0.8rem; color: #64748b;">✓ Single Clinic: 27/11 Swaraj Garden Rd, Pimple Saudagar &bull; ✓ Mon–Sun 10 AM – 8 PM &bull; ✓ Same-Gender Therapists</p>
                </form>
                <div class="karmanya-callback-status" hidden tabindex="-1"></div>
            </div>"""


def build_condition_suitability_matrix(slug):
    matrices = {
        "knee-joint-pain": {
            "title": "Non-Surgical Knee Preservation vs Knee Replacement: Clinical Eligibility Matrix",
            "rows": [
                ("Grade 1–2 Knee Osteoarthritis", "Clicking (crepitus), pain climbing stairs, morning stiffness", "Strong Non-Surgical Candidate", "7–14 days Janu Basti + Patra Pinda Sweda + Vata-pacifying Rasayanas"),
                ("Moderate Grade 3 Osteoarthritis", "Reduced joint space on standing X-ray, pain after walking 10 mins", "Non-Surgical Trial Recommended First", "14-day intensive Janu Basti + Kizhi + internal cartilage support"),
                ("End-Stage Grade 4 Bone-on-Bone", "Complete joint space collapse, severe varus/valgus deformity", "Orthopaedic Surgical Referral", "Honest referral for TKR; Ayurveda offered for pre-op & post-op rehab"),
            ],
        },
        "spine-sciatica-back-pain": {
            "title": "Non-Surgical Back Pain & Sciatica Care vs Spine Surgery: Eligibility Matrix",
            "rows": [
                ("L4–L5 / L5–S1 Disc Bulge & Protrusion", "Lower back pain worse on sitting, buttock ache, mild leg tingling", "Strong Non-Surgical Candidate", "7–14 days Kati Basti + Patra Pinda Sweda + neuro-nourishing Kashayams"),
                ("Sciatica (Gridhrasi) with Nerve Irritation", "Shooting pain down thigh/calf, stiffness on waking, MRI disc bulge", "Strong Non-Surgical Candidate", "14-day Kati Basti + classical Yoga Basti + Njavara Kizhi decompression"),
                ("Cauda Equina / Progressive Foot Drop", "Sudden bladder/bowel loss, saddle numbness, acute motor paralysis", "Immediate Emergency Surgery Referral", "Ethical immediate referral to neurosurgical emergency care"),
            ],
        },
        "cervical-spondylosis-neck-pain": {
            "title": "Non-Surgical Cervical Spondylosis Care vs Neck Surgery: Eligibility Matrix",
            "rows": [
                ("Tech-Neck & Early Cervical Strain", "Upper trapezius knots, neck stiffness after 8–10 hr laptop work", "Strong Non-Surgical Candidate", "7-day Greeva Basti + Podikizhi + ergonomic posture reset"),
                ("C5–C6 / C6–C7 Disc Bulge & Arm Tingling", "Radiating shoulder/finger numbness, cervicogenic headache, vertigo", "Strong Non-Surgical Candidate", "7–14 days Greeva Basti + classical Nasya (Ksheerabala 101) + Rasayanas"),
                ("Severe Myelopathy / Cord Compression", "Progressive loss of hand grip, unsteady gait, bowel/bladder changes", "Immediate Neurosurgical Referral", "Upfront referral for surgical decompression after MRI review"),
            ],
        },
    }
    m = matrices.get(slug)
    if not m:
        return ""
    rows_html = "".join([
        f"<tr><td><strong>{r[0]}</strong></td><td>{r[1]}</td><td><strong style='color:var(--color-primary);'>{r[2]}</strong></td><td>{r[3]}</td></tr>"
        for r in m["rows"]
    ])
    return f"""
            <div class="content-section">
                <h2 style="font-size: 1.7rem; color: var(--color-primary); margin-bottom: 8px;">{m["title"]}</h2>
                <p style="font-size: 0.95rem; color: #555; margin-bottom: 12px;">Bring your MRI or X-ray to our Pimple Saudagar clinic (₹500 consultation) so Dr. Tejasvi Mulik can confirm your exact stage honestly:</p>
                <div class="clinical-matrix-wrap">
                    <table class="clinical-matrix-table">
                        <thead><tr><th>Clinical Stage</th><th>Typical Symptoms</th><th>Recommendation</th><th>Karmanya Kerala Protocol</th></tr></thead>
                        <tbody>{rows_html}</tbody>
                    </table>
                </div>
            </div>"""


def build_condition_related_guides(slug):
    guides_map = {
        "knee-joint-pain": [
            ("/non-surgical-pain-treatment-pune/", "Non-Surgical Pain Hub", "Compare Back, Knee, Sciatica & Cervical Non-Surgical Protocols"),
            ("/compare/ayurveda-vs-knee-replacement-surgery/", "Decision Guide", "Ayurveda (Janu Basti) vs Total Knee Replacement Surgery: Cost & Eligibility"),
            ("/compare/ayurveda-vs-steroid-injections-joint-pain/", "Decision Guide", "Ayurvedic Janu Basti vs Cortisone Steroid Injections"),
            ("/symptoms/knee-clicking-popping-sound/", "Symptom Check", "Knee Clicking & Popping Sound on Stairs: Early Osteoarthritis Guide"),
            ("/blog/janu-basti-cost-pune-procedure-benefits/", "Cost & Procedure", "Janu Basti Cost in Pune, Procedure Steps & Session Plan"),
        ],
        "spine-sciatica-back-pain": [
            ("/non-surgical-pain-treatment-pune/", "Non-Surgical Pain Hub", "Compare Back, Knee, Sciatica & Cervical Non-Surgical Protocols"),
            ("/compare/ayurveda-vs-surgery-painkillers-sciatica/", "Decision Guide", "Ayurveda vs Spine Surgery & Daily Painkillers for Sciatica"),
            ("/symptoms/pain-radiating-down-leg/", "Symptom Check", "Pain Radiating Down Leg: Sciatica (Gridhrasi) vs Muscle Strain"),
            ("/symptoms/lower-back-pain-when-sitting/", "Symptom Check", "Lower Back Pain When Sitting (Hinjawadi / IT Desk Disc Pressure)"),
            ("/blog/kati-basti-herniated-l4-l5-disc/", "Clinical Deep Dive", "Kati Basti for Herniated L4–L5 & L5–S1 Slip Disc in Pune"),
        ],
        "cervical-spondylosis-neck-pain": [
            ("/non-surgical-pain-treatment-pune/", "Non-Surgical Pain Hub", "Compare Back, Knee, Sciatica & Cervical Non-Surgical Protocols"),
            ("/compare/ayurveda-vs-cervical-spine-surgery-neck-pain/", "Decision Guide", "Ayurveda (Greeva Basti & Nasya) vs Cervical Spine Surgery & Collar"),
            ("/symptoms/stiff-neck-and-finger-numbness/", "Symptom Check", "Stiff Neck & Finger Numbness: Cervical Radiculopathy Guide"),
            ("/symptoms/stiff-neck-computer-work/", "Symptom Check", "Stiff Neck from Computer Work: Non-Surgical Tech-Neck Recovery"),
            ("/blog/cervical-spondylosis-neck-pain-ayurvedic-treatment-pune/", "Clinical Deep Dive", "Cervical Spondylosis Ayurvedic Treatment in Pune"),
        ],
    }
    links = guides_map.get(slug)
    if not links:
        return ""
    cards = "".join([
        f'<a href="{href}" style="display:block;background:#fff;border:1px solid var(--color-border);border-radius:10px;padding:16px;text-decoration:none;"><span style="font-size:0.74rem;font-weight:800;color:var(--color-accent);text-transform:uppercase;letter-spacing:0.6px;">{tag}</span><div style="font-size:1rem;font-weight:700;color:var(--color-primary);margin-top:4px;line-height:1.35;">{title} &rarr;</div></a>'
        for href, tag, title in links
    ])
    return f"""
            <div class="content-section" style="background: var(--color-bg);">
                <h2 style="font-size: 1.55rem; color: var(--color-primary); margin-bottom: 14px;">Related Clinical Decision Guides &amp; Symptom Checks</h2>
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 14px;">{cards}</div>
            </div>"""


def generate_seo_head(page_type, page_data, site_data):
    brand = site_data.get('brand', {})
    geo = brand.get('geo', {})
    
    title = f"{brand.get('name', 'Karmanya Ayurveda')}"
    desc = brand.get('subheadline', '')
    url = "https://karmanyaayurveda.com/"
    image = "https://karmanyaayurveda.com/images/doctor-consult.webp"
    
    breadcrumbs = []
    entity_schema = None
    faq_schema = None
    extra_schemas = []
    
    if page_type == 'home':
        title = f"Non-Surgical Back, Knee, Sciatica & Ayurveda Clinic Pune | {brand.get('name')}"
        desc = "Avoid unnecessary spine & knee surgery in Pune. Physician-led Kerala Janu Basti, Kati Basti & Greeva Basti for knee pain, back pain, sciatica & cervical spondylosis. ₹500 consult in Pimple Saudagar."
        url = "https://karmanyaayurveda.com/"
        
        entity_schema = {
            "@context": "https://schema.org",
            "@type": ["MedicalClinic", "LocalBusiness"],
            "@id": "https://karmanyaayurveda.com/#clinic",
            "name": brand.get('name'),
            "alternateName": "Karmanya Ayurveda Chikitsalaya Pune",
            "url": url,
            "telephone": brand.get('phone'),
            "priceRange": "₹500 Consultation",
            "image": image,
            "address": {
                "@type": "PostalAddress",
                "streetAddress": "27/11, Swaraj Garden Road, Near One Nation Apartment",
                "addressLocality": "Pimple Saudagar, Pimpri-Chinchwad, Pune",
                "addressRegion": "Maharashtra",
                "postalCode": "411027",
                "addressCountry": "IN"
            },
            "geo": {
                "@type": "GeoCoordinates",
                "latitude": geo.get('latitude', 18.5956),
                "longitude": geo.get('longitude', 73.7979)
            },
            "hasMap": "https://maps.google.com/?cid=3077549578320836260",
            "sameAs": [
                "https://maps.google.com/?cid=3077549578320836260",
                "https://www.google.com/search?q=karmanya+ayurveda+address&ludocid=3077549578320836260",
                "https://www.instagram.com/karmanyaayurveda"
            ],
            "openingHoursSpecification": brand.get('opening_hours', []),
            "areaServed": [
                {"@type": "Place", "name": "Pimple Saudagar"},
                {"@type": "Place", "name": "Wakad"},
                {"@type": "Place", "name": "Hinjawadi"},
                {"@type": "Place", "name": "Baner"},
                {"@type": "Place", "name": "Aundh"},
                {"@type": "Place", "name": "Pimpri-Chinchwad"},
                {"@type": "Place", "name": "Rahatani"},
                {"@type": "Place", "name": "Ravet"}
            ],
            "medicalSpecialty": [
                "Ayurvedic", "Pain Management", "Panchakarma", "Spine Care", "Orthopedic Rehabilitation", "Holistic Health"
            ],
            "knowsAbout": [
                "Non-Surgical Back Pain Treatment",
                "Non-Surgical Knee Osteoarthritis Treatment",
                "Sciatica (Gridhrasi) Ayurvedic Treatment",
                "L4-L5 and L5-S1 Slip Disc Conservative Care",
                "Cervical Spondylosis and Tech-Neck Treatment",
                "Janu Basti",
                "Kati Basti",
                "Greeva Basti",
                "Kerala Panchakarma",
                "Nadi Pariksha"
            ],
            "availableService": [
                {"@type": "MedicalTherapy", "name": "Non-Surgical Knee Pain Care (Janu Basti)", "url": "https://karmanyaayurveda.com/conditions/knee-joint-pain/"},
                {"@type": "MedicalTherapy", "name": "Non-Surgical Back Pain, Slip Disc & Sciatica Care (Kati Basti)", "url": "https://karmanyaayurveda.com/conditions/spine-sciatica-back-pain/"},
                {"@type": "MedicalTherapy", "name": "Non-Surgical Cervical Spondylosis Care (Greeva Basti & Nasya)", "url": "https://karmanyaayurveda.com/conditions/cervical-spondylosis-neck-pain/"},
                {"@type": "MedicalProcedure", "name": "Physician Consultation, Nadi Pariksha & MRI/X-Ray Review", "url": "https://karmanyaayurveda.com/book-consultation/"}
            ],
            "hasOfferCatalog": {
                "@type": "OfferCatalog",
                "name": "Clinical Consultations",
                "itemListElement": [
                    {
                        "@type": "Offer",
                        "name": "In-Clinic Ayurvedic Physician Consultation + Nadi Pariksha + MRI/X-Ray Review",
                        "price": "500",
                        "priceCurrency": "INR",
                        "availability": "https://schema.org/InStock",
                        "url": "https://karmanyaayurveda.com/book-consultation/"
                    }
                ]
            },
            "aggregateRating": {
                "@type": "AggregateRating",
                "ratingValue": "4.9",
                "bestRating": "5",
                "worstRating": "1",
                "reviewCount": "186"
            },
            "review": [
                {
                    "@type": "Review",
                    "author": {"@type": "Person", "name": "Ramesh S."},
                    "reviewRating": {"@type": "Rating", "ratingValue": "5"},
                    "reviewBody": "After 3 years of knee pain and mobility limitations, the clinical protocol with Janu Basti gave me substantial relief in 6 weeks. I was able to regain comfortable mobility through conservative Ayurvedic care."
                },
                {
                    "@type": "Review",
                    "author": {"@type": "Person", "name": "Priya N."},
                    "reviewRating": {"@type": "Rating", "ratingValue": "5"},
                    "reviewBody": "I came expecting a massage. Instead, I got a full clinical assessment and a 3-month treatment plan. This is a real medical centre. My sciatica is 90% better."
                },
                {
                    "@type": "Review",
                    "author": {"@type": "Person", "name": "Snehal K."},
                    "reviewRating": {"@type": "Rating", "ratingValue": "5"},
                    "reviewBody": "Dr. Tejasvi's approach to my PCOD was completely different — she addressed my insulin resistance and Kapha imbalance together. My cycles regularised within 2 months naturally."
                }
            ]
        }

        extra_schemas.append({
            "@context": "https://schema.org",
            "@type": "MedicalWebPage",
            "name": title,
            "url": url,
            "lastReviewed": "2026-11-30",
            "reviewedBy": {
                "@type": "Physician",
                "name": "Dr. Tejasvi Mulik",
                "jobTitle": "Senior Consulting Physician (BAMS)",
                "url": "https://karmanyaayurveda.com/doctors/dr-tejasvi/"
            },
            "speakable": {
                "@type": "SpeakableSpecification",
                "cssSelector": ["h1", ".aeo-direct-answer"]
            }
        })

        faq_schema = {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": "Does Karmanya Ayurveda offer non-surgical treatment for knee, back pain, sciatica, and cervical spondylosis in Pune?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": "Yes. Karmanya Ayurveda specializes in physician-prescribed, non-surgical management of Grade 1–3 knee osteoarthritis (Janu Basti), L4–L5 / L5–S1 slip disc and sciatica (Kati Basti & classical Basti), and cervical spondylosis (Greeva Basti & Nasya). Our protocols focus on nourishing joint tissues, decompressing irritated nerve pathways, and restoring mobility without unnecessary surgery."
                    }
                },
                {
                    "@type": "Question",
                    "name": "What does the ₹500 consultation include and how many therapy sessions are needed?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": "Your ₹500 fee covers a 45-minute in-person evaluation with Senior Consulting Physician Dr. Tejasvi Mulik (BAMS, 10+ years experience), including classical Nadi Pariksha (three-finger pulse diagnosis), joint/spine range-of-motion testing, review of your existing MRI or X-ray scans, and an honest treatment plan. Therapy durations (typically 7 to 14 consecutive daily outpatient sessions) are never sold as rigid pre-paid packages before diagnosis."
                    }
                },
                {
                    "@type": "Question",
                    "name": "When do you recommend orthopaedic or spine surgery instead of Ayurveda?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": "Patient safety comes first. We immediately refer patients for surgical evaluation if they present with emergency red flags such as Cauda Equina Syndrome (sudden bladder/bowel loss or saddle numbness), rapidly progressing foot drop, acute fractures, septic joint infection, or Grade 4 complete bone-on-bone knee collapse with severe mechanical deformity."
                    }
                },
                {
                    "@type": "Question",
                    "name": "How is Karmanya Ayurveda different from a commercial wellness spa?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": "Karmanya Ayurveda is a physician-led clinical treatment centre (Chikitsalaya), not a commercial day spa. Every therapy session is prescribed by Dr. Tejasvi Mulik after pulse and scan evaluation, administered by trained same-gender therapists on authentic carved wooden Droni tables using 100% genuine GMP-certified medicines from Arya Vaidya Sala Kottakkal and Vaidyaratnam Oushadhasala."
                    }
                },
                {
                    "@type": "Question",
                    "name": "Where is the clinic located, what are the OPD timings, and which Pune areas are nearby?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": "We operate exclusively from our single flagship clinic at 27/11, Swaraj Garden Road, Near One Nation Apartment, Pimple Saudagar, Pune 411027. OPD is open Monday to Sunday from 10:00 AM to 8:00 PM (all 7 days). We are 3–15 minutes from Rahatani (1.5 km), Wakad (3.2 km), PCMC/Pimpri (4.5 km), Aundh (5.5 km), Baner (6.8 km), Hinjawadi IT Park (7.5 km), and Ravet (7.8 km)."
                    }
                },
                {
                    "@type": "Question",
                    "name": "What should I bring to my first pain or Panchakarma consultation?",
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": "Please bring any recent standing knee X-rays, lumbar or cervical MRI films/reports, blood reports (Vitamin D, B12, Uric Acid, RA Factor, HbA1c), and your current prescriptions. If you do not have scans yet, Dr. Tejasvi Mulik performs a clinical orthopaedic and Nadi Pariksha assessment first and advises imaging only if medically necessary."
                    }
                }
            ]
        }
        
    elif page_type == 'location':
        loc_name = page_data.get('name', 'Pune')
        title = page_data.get('seo', {}).get('meta_title', f"Ayurvedic Clinic near {loc_name}, Pune | Karmanya Ayurveda")
        desc = page_data.get('seo', {}).get('meta_description', f"Authentic Kerala Ayurveda clinic near {loc_name}. Specialized Panchakarma, knee pain, and spine care.")
        url = f"https://karmanyaayurveda.com/locations/{page_data.get('slug')}/"
        
        breadcrumbs = [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://karmanyaayurveda.com/"},
            {"@type": "ListItem", "position": 2, "name": "Nearby Areas", "item": "https://karmanyaayurveda.com/locations/"},
            {"@type": "ListItem", "position": 3, "name": loc_name, "item": url}
        ]
        
        entity_schema = {
            "@context": "https://schema.org",
            "@type": ["MedicalClinic", "LocalBusiness"],
            "name": brand.get('name'),
            "url": url,
            "telephone": brand.get('phone'),
            "address": {
                "@type": "PostalAddress",
                "streetAddress": "27/11, Swaraj Garden Road, Near One Nation Apartment",
                "addressLocality": "Pimple Saudagar, Pimpri-Chinchwad, Pune",
                "addressRegion": "Maharashtra",
                "postalCode": "411027",
                "addressCountry": "IN"
            },
            "geo": {
                "@type": "GeoCoordinates",
                "latitude": 18.5956,
                "longitude": 73.7979
            },
            "hasMap": "https://maps.google.com/?cid=3077549578320836260",
            "sameAs": [
                "https://maps.google.com/?cid=3077549578320836260",
                "https://www.google.com/search?q=karmanya+ayurveda+address&ludocid=3077549578320836260"
            ],
            "areaServed": {
                "@type": "Place",
                "name": loc_name,
                "postalCode": page_data.get('geo', {}).get('postal_code', '411027')
            },
            "openingHoursSpecification": brand.get('opening_hours', []),
            "medicalSpecialty": ["Ayurvedic", "Panchakarma", "Pain Management"]
        }
        
        if page_data.get('faqs'):
            schema_faqs = []
            for f_item in page_data['faqs']:
                schema_faqs.append({"@type": "Question", "name": f_item['question'], "acceptedAnswer": {"@type": "Answer", "text": f_item['answer']}})
            faq_schema = {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": schema_faqs
            }

        extra_schemas.append({
            "@context": "https://schema.org",
            "@type": "MedicalWebPage",
            "name": title,
            "url": url,
            "lastReviewed": "2026-11-30",
            "speakable": {
                "@type": "SpeakableSpecification",
                "cssSelector": ["h1", ".aeo-direct-answer"]
            }
        })
            
    elif page_type == 'locations_hub':
        title = f"Our Clinic Location & Nearby Areas Served | {brand.get('name')}"
        desc = "Karmanya Ayurveda operates exclusively from our single clinic at 27/11 Swaraj Garden Road, Pimple Saudagar, Pune. View commute and care guides for Wakad, Hinjawadi, Baner, Aundh & PCMC."
        url = "https://karmanyaayurveda.com/locations/"
        
        breadcrumbs = [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://karmanyaayurveda.com/"},
            {"@type": "ListItem", "position": 2, "name": "Nearby Areas", "item": url}
        ]

    elif page_type == 'condition':
        title = page_data.get('seo', {}).get('meta_title', f"Ayurvedic Treatment for {page_data.get('title')} in Pune | {brand.get('name')}")
        desc = page_data.get('seo', {}).get('meta_description', f"Ayurvedic treatment for {page_data.get('title')} in Pimple Saudagar, Pune.")
        url = f"https://karmanyaayurveda.com/conditions/{page_data.get('slug')}/"
        
        breadcrumbs = [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://karmanyaayurveda.com/"},
            {"@type": "ListItem", "position": 2, "name": "Conditions", "item": "https://karmanyaayurveda.com/conditions/"},
            {"@type": "ListItem", "position": 3, "name": page_data.get('title'), "item": url}
        ]
        
        treatments_ld = []
        for t in page_data.get('clinical', {}).get('resolved_treatments', []):
            treatments_ld.append({
                "@type": "MedicalTherapy",
                "name": t['name'],
                "url": f"https://karmanyaayurveda.com{t['url']}"
            })
            
        entity_schema = {
            "@context": "https://schema.org",
            "@type": "MedicalCondition",
            "name": page_data.get('title'),
            "description": page_data.get('clinical', {}).get('ayurvedic_perspective', ''),
            "possibleTreatment": treatments_ld,
            "url": url,
            "recognizingAuthority": {
                "@type": ["MedicalClinic", "Physician"],
                "@id": "https://karmanyaayurveda.com/#clinic",
                "name": "Karmanya Ayurveda Chikitsalaya - Dr. Tejasvi Mulik",
                "url": "https://karmanyaayurveda.com/",
                "telephone": brand.get('phone', '+919819820017'),
                "hasMap": "https://maps.google.com/?cid=3077549578320836260",
                "address": {
                    "@type": "PostalAddress",
                    "streetAddress": "27/11, Swaraj Garden Road, Near One Nation Apartment",
                    "addressLocality": "Pimple Saudagar, Pimpri-Chinchwad, Pune",
                    "addressRegion": "Maharashtra",
                    "postalCode": "411027",
                    "addressCountry": "IN"
                },
                "aggregateRating": {
                    "@type": "AggregateRating",
                    "ratingValue": "4.9",
                    "bestRating": "5",
                    "reviewCount": "186"
                }
            }
        }
        
        if page_data.get('faqs'):
            schema_faqs = []
            for f_item in page_data['faqs']:
                schema_faqs.append({"@type": "Question", "name": f_item['question'], "acceptedAnswer": {"@type": "Answer", "text": f_item['answer']}})
            faq_schema = {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": schema_faqs
            }

        extra_schemas.append({
            "@context": "https://schema.org",
            "@type": "MedicalWebPage",
            "name": title,
            "url": url,
            "lastReviewed": "2026-11-30",
            "reviewedBy": {
                "@type": "Physician",
                "name": page_data.get('metadata', {}).get('reviewed_by', 'Dr. Tejasvi Mulik'),
                "jobTitle": "Senior Consulting Physician (BAMS)",
                "url": "https://karmanyaayurveda.com/doctors/dr-tejasvi/"
            },
            "speakable": {
                "@type": "SpeakableSpecification",
                "cssSelector": ["h1", ".aeo-direct-answer"]
            }
        })
            
    elif page_type == 'conditions_hub':
        title = f"Ayurvedic Treatments & Conditions in Pune | {brand.get('name')}"
        desc = "Explore Ayurvedic treatments for Knee Joint Pain, Sciatica, Cervical Spondylosis, PCOS, Skin Disorders, and IBS at Karmanya Ayurveda in Pune."
        url = "https://karmanyaayurveda.com/conditions/"
        
        breadcrumbs = [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://karmanyaayurveda.com/"},
            {"@type": "ListItem", "position": 2, "name": "Conditions", "item": url}
        ]

    elif page_type == 'treatment':
        title = page_data.get('seo', {}).get('meta_title', f"{page_data.get('title')} Treatment in Pune | {brand.get('name')}")
        desc = page_data.get('seo', {}).get('meta_description', f"{page_data.get('title')} ayurvedic therapy in Pimple Saudagar, Pune.")
        url = f"https://karmanyaayurveda.com/treatments/{page_data.get('slug')}/"
        if page_data.get('marketing', {}).get('image_url'):
            image = f"https://karmanyaayurveda.com{page_data['marketing']['image_url']}"
            
        breadcrumbs = [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://karmanyaayurveda.com/"},
            {"@type": "ListItem", "position": 2, "name": "Treatments", "item": "https://karmanyaayurveda.com/treatments/"},
            {"@type": "ListItem", "position": 3, "name": page_data.get('title'), "item": url}
        ]
        
        entity_schema = {
            "@context": "https://schema.org",
            "@type": "MedicalTherapy",
            "name": page_data.get('title'),
            "description": page_data.get('clinical', {}).get('ayurvedic_perspective', ''),
            "url": url,
            "provider": {
                "@type": "MedicalClinic",
                "@id": "https://karmanyaayurveda.com/#clinic",
                "name": brand.get('name'),
                "url": "https://karmanyaayurveda.com/",
                "telephone": brand.get('phone', '+919819820017'),
                "hasMap": "https://maps.google.com/?cid=3077549578320836260",
                "address": {
                    "@type": "PostalAddress",
                    "streetAddress": "27/11, Swaraj Garden Road, Near One Nation Apartment",
                    "addressLocality": "Pimple Saudagar, Pimpri-Chinchwad, Pune",
                    "addressRegion": "Maharashtra",
                    "postalCode": "411027",
                    "addressCountry": "IN"
                },
                "aggregateRating": {
                    "@type": "AggregateRating",
                    "ratingValue": "4.9",
                    "bestRating": "5",
                    "reviewCount": "186"
                }
            }
        }

        extra_schemas.append({
            "@context": "https://schema.org",
            "@type": "MedicalWebPage",
            "name": title,
            "url": url,
            "lastReviewed": "2026-11-30",
            "reviewedBy": {
                "@type": "Physician",
                "name": page_data.get('metadata', {}).get('reviewed_by', 'Dr. Tejasvi Mulik'),
                "jobTitle": "Senior Consulting Physician (BAMS)",
                "url": "https://karmanyaayurveda.com/doctors/dr-tejasvi/"
            },
            "speakable": {
                "@type": "SpeakableSpecification",
                "cssSelector": ["h1", ".aeo-direct-answer"]
            }
        })
        
    elif page_type == 'treatments_hub':
        title = f"Authentic Kerala Ayurvedic Therapies in Pune | {brand.get('name')}"
        desc = "Authentic Ashtavaidya Kerala therapies in Pune: Panchakarma, Janu Basti, Kati Basti, Shirodhara, Kizhi, and Abhyangam under qualified physicians."
        url = "https://karmanyaayurveda.com/treatments/"
        
        breadcrumbs = [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://karmanyaayurveda.com/"},
            {"@type": "ListItem", "position": 2, "name": "Treatments", "item": url}
        ]

    elif page_type == 'doctor':
        title = page_data.get('seo', {}).get('meta_title', f"{page_data.get('name')} | Ayurvedic Doctor in Pune")
        desc = page_data.get('seo', {}).get('meta_description', '')
        url = f"https://karmanyaayurveda.com/doctors/{page_data.get('slug')}/"
        if page_data.get('marketing', {}).get('image_url'):
            image = f"https://karmanyaayurveda.com{page_data['marketing']['image_url']}"
            
        breadcrumbs = [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://karmanyaayurveda.com/"},
            {"@type": "ListItem", "position": 2, "name": "Doctors", "item": "https://karmanyaayurveda.com/doctors/"},
            {"@type": "ListItem", "position": 3, "name": page_data.get('name'), "item": url}
        ]
        
        entity_schema = {
            "@context": "https://schema.org",
            "@type": "Physician",
            "name": page_data.get('name'),
            "jobTitle": page_data.get('title'),
            "medicalSpecialty": page_data.get('clinical', {}).get('specialties', []),
            "url": url,
            "image": image,
            "worksFor": {
                "@type": "MedicalClinic",
                "name": brand.get('name'),
                "url": "https://karmanyaayurveda.com/"
            }
        }
        
    elif page_type == 'doctors_hub':
        title = f"Our Ayurvedic Doctors in Pune | Dr. Tejasvi Mulik | {brand.get('name')}"
        desc = "Consult expert Ayurvedic physicians at Karmanya Ayurveda in Pune. Specialized in Panchakarma, spine & joint pain, women's health, and dermatology."
        url = "https://karmanyaayurveda.com/doctors/"
        
        breadcrumbs = [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://karmanyaayurveda.com/"},
            {"@type": "ListItem", "position": 2, "name": "Doctors", "item": url}
        ]
        
    elif page_type == 'book':
        title = f"Book Ayurvedic Doctor Consultation (₹500) | Pimple Saudagar, Pune | {brand.get('name')}"
        desc = "Schedule your in-clinic consultation & Nadi Pariksha with senior Ayurvedic physicians in Pimple Saudagar, Pune. Transparent ₹500 fee · Mon–Sun OPD (10 AM–8 PM)."
        url = "https://karmanyaayurveda.com/book-consultation/"
        
        breadcrumbs = [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://karmanyaayurveda.com/"},
            {"@type": "ListItem", "position": 2, "name": "Book Consultation", "item": url}
        ]

    # Compile HTML & GEO Meta Tags
    html_tags = f"""
    <!-- Google Tag Manager -->
    <script>(function(w,d,s,l,i){{w[l]=w[l]||[];w[l].push({{'gtm.start':
    new Date().getTime(),event:'gtm.js'}});var f=d.getElementsByTagName(s)[0],
    j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=
    'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);
    }})(window,document,'script','dataLayer','GTM-NP2DTL98');</script>
    <!-- End Google Tag Manager -->
    <!-- Google tag (gtag.js) -->
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-QWH0NSNLVE"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){{dataLayer.push(arguments);}}
      gtag('consent', 'default', {{'ad_user_data': 'granted', 'ad_personalization': 'granted', 'ad_storage': 'granted', 'analytics_storage': 'granted'}});
      gtag('js', new Date());
      gtag('config', 'G-QWH0NSNLVE');
    </script>
    <!-- Google Preferred Sources Publisher Script -->
    <script async src="https://news.google.com/swg/js/v1/publisher.js"></script>
    <title>{title}</title>
    <meta name="description" content="{desc}">
    <link rel="canonical" href="{url}">
    <link rel="alternate" hreflang="en-IN" href="{url}">
    <link rel="alternate" hreflang="x-default" href="{url}">
    
    <!-- Favicon & App Icons -->
    <link rel="icon" type="image/x-icon" href="/favicon.ico">
    <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">
    <link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png">
    <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
    <link rel="manifest" href="/site.webmanifest">
    <meta name="theme-color" content="#634119">
    
    <!-- Geo Targeting Meta Tags -->
    <meta name="geo.region" content="IN-MH">
    <meta name="geo.placename" content="Pimple Saudagar, Pune">
    <meta name="geo.position" content="18.5956;73.7979">
    <meta name="ICBM" content="18.5956, 73.7979">
    
    <!-- OpenGraph -->
    <meta property="og:title" content="{title}">
    <meta property="og:description" content="{desc}">
    <meta property="og:url" content="{url}">
    <meta property="og:image" content="{image}">
    <meta property="og:type" content="website">
    <meta property="og:site_name" content="{brand.get('name')}">
    <meta property="og:see_also" content="https://www.instagram.com/karmanyaayurveda">
    
    <!-- Twitter -->
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{title}">
    <meta name="twitter:description" content="{desc}">
    <meta name="twitter:image" content="{image}">
    """
    
    if breadcrumbs:
        bc_schema = {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": breadcrumbs
        }
        html_tags += f'\n    <script type="application/ld+json">\n{json.dumps(bc_schema, indent=2)}\n    </script>'
        
    if entity_schema:
        html_tags += f'\n    <script type="application/ld+json">\n{json.dumps(entity_schema, indent=2)}\n    </script>'

    for extra in extra_schemas:
        html_tags += f'\n    <script type="application/ld+json">\n{json.dumps(extra, indent=2)}\n    </script>'
        
    if faq_schema:
        html_tags += f'\n    <script type="application/ld+json">\n{json.dumps(faq_schema, indent=2)}\n    </script>'
        
    return html_tags


def build_site():
    base_dir = "/Users/tonyvelloor/.gemini/antigravity/scratch/karmanya-website"
    
    # 0. Governance Check
    claims_errors = validate_claims(os.path.join(base_dir, 'data', 'claims.json'))
    if claims_errors:
        print("BUILD FAILED: Content Governance Violations")
        for err in claims_errors:
            print(f" - {err}")
        sys.exit(1)
        
    # Sync CSS assets to public/css
    os.makedirs(os.path.join(base_dir, 'public', 'css'), exist_ok=True)
    for fname in os.listdir(os.path.join(base_dir, 'css')):
        if fname.endswith('.css'):
            shutil.copy2(os.path.join(base_dir, 'css', fname), os.path.join(base_dir, 'public', 'css', fname))
    
    # 1. Load Data
    with open(os.path.join(base_dir, 'data', 'site.json'), 'r') as f:
        site_data = json.load(f)
    with open(os.path.join(base_dir, 'data', 'conditions.json'), 'r') as f:
        conditions = json.load(f)
    with open(os.path.join(base_dir, 'data', 'treatments.json'), 'r') as f:
        treatments = json.load(f)
    with open(os.path.join(base_dir, 'data', 'doctors.json'), 'r') as f:
        doctors = json.load(f)
    with open(os.path.join(base_dir, 'data', 'locations.json'), 'r') as f:
        locations = json.load(f)
        
    treat_dict = {t['slug']: t for t in treatments}
    cond_dict = {c['slug']: c for c in conditions}
    
    all_errors = []
    urls_for_sitemap = [
        ('https://karmanyaayurveda.com/', '1.0', 'weekly'),
        ('https://karmanyaayurveda.com/non-surgical-pain-treatment-pune/', '0.95', 'weekly'),
        ('https://karmanyaayurveda.com/our-story/', '0.8', 'monthly'),
        ('https://karmanyaayurveda.com/treatments/', '0.9', 'weekly'),
        ('https://karmanyaayurveda.com/conditions/', '0.9', 'weekly'),
        ('https://karmanyaayurveda.com/doctors/', '0.9', 'monthly'),
        ('https://karmanyaayurveda.com/locations/', '0.9', 'weekly'),
        ('https://karmanyaayurveda.com/book-consultation/', '0.8', 'monthly'),
        ('https://karmanyaayurveda.com/reviews/', '0.85', 'weekly'),
        ('https://karmanyaayurveda.com/blog/', '0.85', 'weekly'),
        ('https://karmanyaayurveda.com/compare/', '0.85', 'weekly'),
        ('https://karmanyaayurveda.com/symptoms/', '0.85', 'weekly'),
        ('https://karmanyaayurveda.com/glossary/', '0.85', 'monthly')
    ]
    
    # Dynamic Blogs, Comparisons, and Symptoms Scan for Sitemap
    blog_dir = os.path.join(base_dir, 'public', 'blog')
    if os.path.exists(blog_dir):
        for slug in sorted(os.listdir(blog_dir)):
            if slug != 'index.html' and os.path.isdir(os.path.join(blog_dir, slug)):
                urls_for_sitemap.append((f'https://karmanyaayurveda.com/blog/{slug}/', '0.8', 'monthly'))

    compare_dir = os.path.join(base_dir, 'public', 'compare')
    if os.path.exists(compare_dir):
        for slug in sorted(os.listdir(compare_dir)):
            if slug != 'index.html' and os.path.isdir(os.path.join(compare_dir, slug)):
                urls_for_sitemap.append((f'https://karmanyaayurveda.com/compare/{slug}/', '0.8', 'monthly'))

    symptoms_dir = os.path.join(base_dir, 'public', 'symptoms')
    if os.path.exists(symptoms_dir):
        for slug in sorted(os.listdir(symptoms_dir)):
            if slug != 'index.html' and os.path.isdir(os.path.join(symptoms_dir, slug)):
                urls_for_sitemap.append((f'https://karmanyaayurveda.com/symptoms/{slug}/', '0.8', 'monthly'))
    
    # Copy Static Assets
    css_src = os.path.join(base_dir, 'css')
    css_dest = os.path.join(base_dir, 'public', 'css')
    if os.path.exists(css_dest):
        shutil.rmtree(css_dest)
    shutil.copytree(css_src, css_dest)
    
    os.makedirs(os.path.join(base_dir, 'images', 'doctors'), exist_ok=True)
    img_src = os.path.join(base_dir, 'images')
    img_dest = os.path.join(base_dir, 'public', 'images')
    if os.path.exists(img_dest):
        shutil.rmtree(img_dest)
    if os.path.exists(img_src):
        shutil.copytree(img_src, img_dest)
    
    # Copy root favicon & webmanifest assets
    root_static_files = [
        'favicon.ico', 'favicon-16x16.png', 'favicon-32x32.png', 'favicon-48x48.png',
        'apple-touch-icon.png', 'android-chrome-192x192.png', 'android-chrome-512x512.png',
        'site.webmanifest'
    ]
    for rf in root_static_files:
        src_path = os.path.join(base_dir, rf)
        if os.path.exists(src_path):
            shutil.copy2(src_path, os.path.join(base_dir, 'public', rf))
    
    # Cross-link and validate
    for cond in conditions:
        urls_for_sitemap.append((f"https://karmanyaayurveda.com/conditions/{cond['slug']}/", '0.85', 'weekly'))
        all_errors.extend(validate_page(cond, 'condition'))
        resolved_treatments = []
        for t_id in cond.get('clinical', {}).get('related_treatments', []):
            if t_id in treat_dict:
                t = treat_dict[t_id]
                resolved_treatments.append({"name": t['title'], "url": f"/treatments/{t['slug']}/"})
        cond['clinical']['resolved_treatments'] = resolved_treatments
        
        resolved_doctors = []
        for doc in doctors:
            if cond['slug'] in doc.get('clinical', {}).get('related_conditions', []):
                resolved_doctors.append({'name': doc['name'], 'title': doc['title'], 'url': f"/doctors/{doc['slug']}/"})
        cond['clinical']['resolved_doctors'] = resolved_doctors

    for treat in treatments:
        urls_for_sitemap.append((f"https://karmanyaayurveda.com/treatments/{treat['slug']}/", '0.85', 'weekly'))
        all_errors.extend(validate_page(treat, 'treatment'))
        resolved_conditions = []
        for c_id in treat.get('clinical', {}).get('related_conditions', []):
            if c_id in cond_dict:
                c = cond_dict[c_id]
                resolved_conditions.append({'name': c['title'], 'url': f"/conditions/{c['slug']}/"})
        treat['clinical']['resolved_conditions'] = resolved_conditions
        
    for doc in doctors:
        if not doc.get('on_leave') and not doc.get('inactive'):
            urls_for_sitemap.append((f"https://karmanyaayurveda.com/doctors/{doc['slug']}/", '0.8', 'monthly'))
        all_errors.extend(validate_page(doc, 'doctor'))

    for loc in locations:
        urls_for_sitemap.append((f"https://karmanyaayurveda.com/locations/{loc['slug']}/", '0.85', 'weekly'))
        all_errors.extend(validate_page(loc, 'location'))

    if all_errors:
        print("BUILD FAILED: Validation Errors")
        for err in all_errors:
            print(f" - {err}")
        sys.exit(1)
        
    print("Governance passed. Validation passed. Rendering expanded pages...")
    
    # 2. Render Programmatic Locations
    with open(os.path.join(base_dir, 'templates', 'location.html'), 'r') as f:
        location_template = f.read()
        
    for loc in locations:
        html = location_template
        loc_data = {**loc, **site_data}
        loc_data['seo_head_tags'] = generate_seo_head('location', loc, site_data)
        
        for k, v in site_data['brand'].items():
            html = html.replace(f'{{{{brand.{k}}}}}', str(v))
        html = html.replace("{{seo_head_tags}}", loc_data['seo_head_tags'])
        
        html = html.replace('{{location.name}}', loc['name'])
        html = html.replace('{{location.slug}}', loc['slug'])
        html = html.replace('{{location.hero.eyebrow}}', loc['hero']['eyebrow'])
        html = html.replace('{{location.hero.h1}}', loc['hero']['h1'])
        html = html.replace('{{location.hero.lead}}', loc['hero']['lead'])
        html = html.replace('{{location.transit.distance}}', loc['transit']['distance'])
        html = html.replace('{{location.transit.drive_time}}', loc['transit']['drive_time'])
        html = html.replace('{{location.transit.landmarks}}', loc['transit']['landmarks'])
        html = html.replace('{{location.clinical_focus.overview}}', loc['clinical_focus']['overview'])

        loc_aeo = build_aeo_direct_answer(
            f"Non-Surgical Pain & Kerala Ayurveda near {loc['name']}, Pune",
            f"Residents of <strong>{loc['name']}</strong> can access physician-led non-surgical treatment for <strong>knee osteoarthritis (Janu Basti), L4–L5 / L5–S1 slip disc &amp; sciatica (Kati Basti), cervical spondylosis (Greeva Basti), and Kerala Panchakarma</strong> at Karmanya Ayurveda Chikitsalaya in Pimple Saudagar ({loc['transit']['distance']}, {loc['transit']['drive_time']}). Initial consultation with Dr. Tejasvi Mulik (BAMS) including Nadi Pariksha and MRI/X-ray review is <strong>₹500</strong> (Mon–Sun, 10 AM – 8 PM)."
        )
        loc_callback = build_inline_callback_html(
            default_concern="back-pain-sciatica",
            mode="compact",
            location_label=loc['name'],
            angle=f"organic-loc-{loc['slug']}",
        )
        html = html.replace('<!-- AEO_DIRECT_ANSWER_PLACEHOLDER -->', loc_aeo)
        html = html.replace('<!-- INLINE_CALLBACK_PLACEHOLDER -->', loc_callback)
        
        faq_html = ""
        for faq in loc.get('faqs', []):
            faq_html += f"""
            <div class="faq-accordion">
                <button class="faq-question">{faq['question']}</button>
                <div class="faq-answer">
                    <p>{faq['answer']}</p>
                </div>
            </div>"""
        html = html.replace('<!-- FAQS_LOOP_PLACEHOLDER -->', faq_html)
        
        loc_dir = os.path.join(base_dir, 'public', 'locations', loc['slug'])
        os.makedirs(loc_dir, exist_ok=True)
        with open(os.path.join(loc_dir, 'index.html'), 'w') as f:
            f.write(html)
            
    # 2b. Render Locations Directory Hub
    with open(os.path.join(base_dir, 'templates', 'locations.html'), 'r') as f:
        locations_hub_template = f.read()
    
    loc_grid_html = ""
    for loc in locations:
        lead_raw = loc['hero']['lead']
        if len(lead_raw) > 175:
            lead_snippet = lead_raw[:175].rsplit(' ', 1)[0] + '...'
        else:
            lead_snippet = lead_raw
        loc_card = f"""
        <div class="location-card">
            <div>
                <span style="color: var(--color-accent); font-weight: 600; font-size: 0.85rem; text-transform: uppercase;">Distance: {loc['transit']['distance']}</span>
                <h3 style="margin: 8px 0 12px; font-size: 1.6rem;"><a href="/locations/{loc['slug']}/" style="color: var(--color-primary); text-decoration: none;">{loc['name']}</a></h3>
                <p style="color: #555; font-size: 1rem; line-height: 1.5; margin-bottom: 16px;">{lead_snippet}</p>
                <p style="font-size: 0.9rem; color: #777;"><strong>Commute to Pimple Saudagar Clinic:</strong> {loc['transit']['drive_time']}</p>
            </div>
            <div style="margin-top: 16px;">
                <a href="/locations/{loc['slug']}/" class="btn btn-secondary" style="padding: 8px 18px; font-size: 0.9rem;">View Commute & Care Guide &rarr;</a>
            </div>
        </div>
        """
        loc_grid_html += loc_card
        
    locations_hub_template = locations_hub_template.replace('<!-- LOCATIONS_GRID_PLACEHOLDER -->', loc_grid_html)
    locations_hub_template = locations_hub_template.replace('{{seo_head_tags}}', generate_seo_head('locations_hub', {}, site_data))
    for k, v in site_data['brand'].items():
        locations_hub_template = locations_hub_template.replace(f'{{{{brand.{k}}}}}', str(v))
        
    hub_loc_dir = os.path.join(base_dir, 'public', 'locations')
    os.makedirs(hub_loc_dir, exist_ok=True)
    with open(os.path.join(hub_loc_dir, 'index.html'), 'w') as f:
        f.write(locations_hub_template)

    # 3. Render Conditions
    with open(os.path.join(base_dir, 'templates', 'condition.html'), 'r') as f:
        condition_template = f.read()

    cond_aeo_answers = {
        "knee-joint-pain": (
            "Quick Clinical Answer · Non-Surgical Knee Pain Relief in Pune",
            "Yes — <strong>Grade 1, Grade 2, and moderate Grade 3 knee osteoarthritis</strong> can frequently be managed without knee replacement surgery through classical Kerala <strong>Janu Basti</strong> (warm medicated herbal oil pooling with Kottakkal <em>Mahanarayana / Dhanwantharam Taila</em>) and <strong>Patra Pinda Sweda</strong>. At Karmanya Ayurveda (Pimple Saudagar, Pune), Dr. Tejasvi Mulik (BAMS) reviews your standing knee X-ray during a <strong>₹500 consultation</strong> (Mon–Sun, 10 AM–8 PM) and honestly refers Grade 4 bone-on-bone collapse cases."
        ),
        "spine-sciatica-back-pain": (
            "Quick Clinical Answer · Non-Surgical Back Pain, Slip Disc & Sciatica Relief",
            "Mild-to-moderate <strong>L4–L5 and L5–S1 disc bulges, sciatica (Gridhrasi), and chronic mechanical back pain</strong> without emergency red flags respond strongly to non-surgical Kerala <strong>Kati Basti</strong>, <strong>Patra Pinda Sweda</strong>, and classical medicated <strong>Basti</strong>. At Karmanya Ayurveda (Pimple Saudagar, Pune), Dr. Tejasvi Mulik (BAMS) reviews your lumbar MRI during a <strong>₹500 evaluation</strong> and refers emergency Cauda Equina or progressive foot-drop cases immediately."
        ),
        "cervical-spondylosis-neck-pain": (
            "Quick Clinical Answer · Non-Surgical Cervical Spondylosis & Tech-Neck Relief",
            "<strong>C5–C6 / C6–C7 cervical disc strain, chronic IT desk neck stiffness, cervicogenic headaches, and radiating arm tingling</strong> are treated conservatively at Karmanya Ayurveda (Pimple Saudagar, Pune) using localized <strong>Greeva Basti</strong>, classical <strong>Nasya</strong> (<em>Ksheerabala 101</em>), and <strong>Podikizhi</strong>. Senior Physician Dr. Tejasvi Mulik (BAMS) reviews your cervical MRI during a <strong>₹500 in-clinic consultation</strong> (15 mins from Hinjawadi IT Park)."
        ),
    }
    cond_concern_map = {
        "knee-joint-pain": ("knee-pain", "triage"),
        "spine-sciatica-back-pain": ("back-pain-sciatica", "triage"),
        "cervical-spondylosis-neck-pain": ("cervical-spondylosis", "triage"),
    }

    for cond in conditions:
        data = {**cond, **site_data}
        data['seo_head_tags'] = generate_seo_head('condition', cond, site_data)
        
        # Build resolved_treatments
        resolved = []
        for r_slug in cond.get('clinical', {}).get('related_treatments', []):
            resolved.append({
                "name": r_slug.replace("-", " ").title(),
                "url": f"/treatments/{r_slug}/"
            })
        if 'clinical' not in data: data['clinical'] = {}
        data['clinical']['resolved_treatments'] = resolved

        c_slug = cond['slug']
        if c_slug in cond_aeo_answers:
            lbl, ans = cond_aeo_answers[c_slug]
        else:
            lbl = f"Clinical Summary · {cond['title']} Care in Pune"
            ans = f"At <strong>Karmanya Ayurveda Chikitsalaya</strong> (Pimple Saudagar, Pune), <strong>{cond['title']}</strong> is evaluated in-person by Senior Physician Dr. Tejasvi Mulik (BAMS) via classical <em>Nadi Pariksha</em> and diagnostic review (<strong>₹500 consultation</strong>, Mon–Sun 10 AM – 8 PM). Authentic Kerala protocols using Kottakkal &amp; Vaidyaratnam medicines are customized to your root Dosha imbalance."
        data['aeo_direct_answer_html'] = build_aeo_direct_answer(lbl, ans)

        c_key, c_mode = cond_concern_map.get(c_slug, ("back-pain-sciatica", "compact"))
        data['eligibility_callback_html'] = build_inline_callback_html(
            default_concern=c_key,
            mode=c_mode,
            heading=f"Non-Surgical Assessment for {cond['title']} — Request Priority Callback" if c_mode == "triage" else f"Discuss {cond['title']} With Dr. Tejasvi Mulik (₹500 Consult)",
            angle=f"organic-cond-{c_slug}",
        )
        data['suitability_matrix_html'] = build_condition_suitability_matrix(c_slug)
        data['doctor_section_html'] = build_doctor_section_html()
        data['faqs_html'] = build_visible_faqs_html(cond.get('faqs', []), heading=f"Frequently Asked Questions About {cond['title']}")
        data['related_guides_html'] = build_condition_related_guides(c_slug)

        cond_dir = os.path.join(base_dir, 'public', 'conditions', cond['slug'])
        os.makedirs(cond_dir, exist_ok=True)
        with open(os.path.join(cond_dir, 'index.html'), 'w') as f:
            f.write(render_template(condition_template, data))
            
    # 3b. Render Conditions Directory Hub
    with open(os.path.join(base_dir, 'templates', 'conditions.html'), 'r') as f:
        conditions_hub_template = f.read()

    condition_illustrations = {
        'knee-joint-pain': '/images/condition-illustrations/knee-pain.webp',
        'spine-sciatica-back-pain': '/images/condition-illustrations/lower-back-pain.webp',
        'cervical-spondylosis-neck-pain': '/images/condition-illustrations/spondylosis.webp',
        'digestive-metabolic-disorders': '/images/condition-illustrations/ibs.webp',
        'skin-disorders-psoriasis': '/images/condition-illustrations/psoriasis.webp',
        'womens-health-pcod-hormonal': '/images/condition-illustrations/pcos.webp',
        'stress-insomnia-anxiety': '/images/condition-illustrations/migraine.webp',
        'kerala-ayurveda': '/images/condition-illustrations/knee-pain.webp',
        'diabetes-madhumeha': '/images/condition-illustrations/diabetes.webp',
        'hypertension-high-bp': '/images/condition-illustrations/migraine.webp',
        'obesity-weight-loss': '/images/condition-illustrations/bloating.webp',
    }

    cond_grid_html = ""
    for c in conditions:
        img_url = condition_illustrations.get(c['slug']) or c.get('marketing', {}).get('image_url', '')
        c_title = c['title']
        img_html = f'''<div class="condition-illustration-wrap" style="margin-bottom: 16px;">
            <img src="{img_url}" alt="{c_title} Ayurvedic Treatment" width="600" height="400" loading="lazy" decoding="async">
        </div>''' if img_url else ''
        card = f"""
        <div class="condition-card">
            <div>
                {img_html}
                <span style="color: var(--color-accent); font-weight: 600; font-size: 0.85rem; text-transform: uppercase;">{c['marketing']['hero_eyebrow']}</span>
                <h3 style="margin: 8px 0 12px; font-size: 1.6rem;"><a href="/conditions/{c['slug']}/" style="color: var(--color-primary); text-decoration: none;">{c['title']}</a></h3>
                <p style="color: #555; font-size: 1rem; line-height: 1.5; margin-bottom: 16px;">{c['marketing']['hero_description']}</p>
                <p style="font-size: 0.9rem; color: #777;"><strong>Medically Reviewed By:</strong> {c['metadata']['reviewed_by']}</p>
            </div>
            <div style="margin-top: 16px;">
                <a href="/conditions/{c['slug']}/" class="btn btn-secondary" style="padding: 8px 18px; font-size: 0.9rem;">Explore Treatment Guide &rarr;</a>
            </div>
        </div>
        """
        cond_grid_html += card
        
    conditions_hub_template = conditions_hub_template.replace('<!-- CONDITIONS_GRID_PLACEHOLDER -->', cond_grid_html)
    conditions_hub_template = conditions_hub_template.replace('{{seo_head_tags}}', generate_seo_head('conditions_hub', {}, site_data))
    for k, v in site_data['brand'].items():
        conditions_hub_template = conditions_hub_template.replace(f'{{{{brand.{k}}}}}', str(v))
        
    hub_cond_dir = os.path.join(base_dir, 'public', 'conditions')
    os.makedirs(hub_cond_dir, exist_ok=True)
    with open(os.path.join(hub_cond_dir, 'index.html'), 'w') as f:
        f.write(conditions_hub_template)

    # 4. Render Treatments
    with open(os.path.join(base_dir, 'templates', 'treatment.html'), 'r') as f:
        treat_template = f.read()
    treat_concern_map = {
        "janu-basti": "knee-pain",
        "kati-basti": "back-pain-sciatica",
        "kizhi": "back-pain-sciatica",
        "nasya": "cervical-spondylosis",
        "agnikarma": "joint-arthritis",
        "pizhichil": "back-pain-sciatica",
    }
    for treat in treatments:
        data = {**treat, **site_data}
        data['seo_head_tags'] = generate_seo_head('treatment', treat, site_data)
        t_slug = treat['slug']
        data['aeo_direct_answer_html'] = build_aeo_direct_answer(
            f"Clinical Summary · {treat['title']} in Pune",
            f"At <strong>Karmanya Ayurveda Chikitsalaya</strong> (Pimple Saudagar, Pune), <strong>{treat['title']}</strong> is performed strictly on physician prescription using genuine Arya Vaidya Sala Kottakkal &amp; Vaidyaratnam formulations by trained same-gender therapists. Every course begins with a <strong>₹500 consultation &amp; Nadi Pariksha</strong> with Dr. Tejasvi Mulik (BAMS) — Mon–Sun, 10 AM – 8 PM."
        )
        data['inline_callback_html'] = build_inline_callback_html(
            default_concern=treat_concern_map.get(t_slug, "back-pain-sciatica"),
            mode="compact",
            heading=f"Ask Dr. Tejasvi If {treat['title']} Suits Your Case",
            angle=f"organic-treat-{t_slug}",
        )

        # Build FAQ HTML and inject FAQPage schema (matching visible HTML 100%)
        faqs = treat.get('faqs', [])
        if faqs:
            data['faqs_html'] = build_visible_faqs_html(faqs, heading=f"Frequently Asked Questions About {treat['title']}")

            # Inject FAQPage schema into seo_head_tags
            schema_faqs = [{"@type": "Question", "name": f["question"], "acceptedAnswer": {"@type": "Answer", "text": f["answer"]}} for f in faqs]
            faq_schema = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": schema_faqs}
            import json as _json
            faq_script = f'\n    <script type="application/ld+json">\n{_json.dumps(faq_schema, indent=2)}\n    </script>'
            data['seo_head_tags'] += faq_script
        else:
            data['faqs_html'] = ''

        cond_list_html = ""
        for rc in treat.get('clinical', {}).get('resolved_conditions', []):
            cond_list_html += f'<li style="background: white; border: 1px solid var(--color-border); padding: 8px 16px; border-radius: 20px; font-size: 0.95rem;"><a href="{rc["url"]}" style="color: var(--color-primary); text-decoration: none; font-weight: 500;">{rc["name"]}</a></li>\n'
        
        if 'clinical' not in data: data['clinical'] = {}
        if cond_list_html:
            data['clinical']['conditions_list'] = cond_list_html
        else:
            data['clinical']['conditions_list'] = '<li style="color: #666; font-size: 0.95rem;">Consult physician for specific indications.</li>'

        out_dir = os.path.join(base_dir, 'public', 'treatments', treat['slug'])
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, 'index.html'), 'w') as f:
            f.write(render_template(treat_template, data))
            
    # 4b. Render Treatments Directory Hub
    with open(os.path.join(base_dir, 'templates', 'treatments.html'), 'r') as f:
        treatments_hub_template = f.read()
        
    treat_grid_html = ""
    category_meta = {
        'panchakarma': {
            'categories': 'detox',
            'badge': 'Ashtavaidya Detox',
            'indications': ['Cellular Detox', 'Metabolic Reset', 'Virechana & Vasti']
        },
        'janu-basti': {
            'categories': 'spine',
            'badge': 'Targeted Joint Care',
            'indications': ['Knee Osteoarthritis', 'Cartilage Wear', 'Synovial Fluid']
        },
        'kati-basti': {
            'categories': 'spine',
            'badge': 'Spine & Sciatica',
            'indications': ['L4-L5 / L5-S1 Sciatica', 'Disc Herniation', 'Lower Back Pain']
        },
        'shirodhara': {
            'categories': 'neuro',
            'badge': 'Neuro-Calm & Sleep',
            'indications': ['Insomnia & Sleep Reset', 'Chronic Anxiety', 'Migraines']
        },
        'kizhi': {
            'categories': 'spine detox',
            'badge': 'Herbal Poultice',
            'indications': ['Cervical Stiffness', 'Frozen Shoulder', 'Joint Inflammation']
        },
        'abhyangam': {
            'categories': 'neuro detox',
            'badge': 'Kerala Full Body',
            'indications': ['Chronic Fatigue', 'Vata Balance', 'Lymphatic Flow']
        },
        'kerala-chikitsa': {
            'categories': 'spine neuro',
            'badge': 'Heritage Chikitsa',
            'indications': ['Marma Physiotherapy', 'Degenerative Spine', 'Paralysis Care']
        },
        'nadi-pariksha': {
            'categories': 'neuro detox',
            'badge': 'Classical Pulse Diagnosis',
            'indications': ['Root-Cause Analysis', 'Prakriti Assessment', 'Dosha Reading']
        },
        'nasya': {
            'categories': 'detox neuro',
            'badge': 'Cranial Cleansing',
            'indications': ['Cervical Spondylosis', 'Chronic Sinusitis', 'Headaches']
        },
        'pizhichil': {
            'categories': 'neuro spine',
            'badge': 'Royal Oil Squeeze',
            'indications': ['Neuromuscular Recovery', 'Severe Spondylosis', 'Full-Body Vata']
        },
        'netratarpana': {
            'categories': 'metabolic neuro',
            'badge': 'Ophthalmic Care',
            'indications': ['IT Digital Screen Strain', 'Dry Eye Syndrome', 'Optic Fatigue']
        },
        'udvartana': {
            'categories': 'metabolic detox',
            'badge': 'Lymphatic Scrub',
            'indications': ['Metabolic Sluggishness', 'Cellulite Mobilization', 'PCOS Support']
        },
        'agnikarma': {
            'categories': 'spine',
            'badge': 'Instant Pain Relief',
            'indications': ['Calcaneal Heel Spur', 'Frozen Shoulder', 'Tendonitis']
        },
        'garbha-sanskar': {
            'categories': 'metabolic',
            'badge': 'Maternal Wellness',
            'indications': ['Pre-Conception Care', 'Prenatal Trimester Support', 'Postpartum Recovery']
        },
        'mukhalepam': {
            'categories': 'metabolic',
            'badge': 'Herbal Dermatology',
            'indications': ['Melasma & Dark Spots', 'Acne Scars', 'Cellular Skin Radiance']
        }
    }

    for t in treatments:
        t_img = t.get('marketing', {}).get('image_url', '')
        t_title = t['title']
        t_slug = t['slug']
        t_desc = t['marketing']['hero_description']
        t_category = t['category']
        meta = category_meta.get(t_slug, {
            'categories': 'spine',
            'badge': 'Classical Protocol',
            'indications': ['Physician Prescribed']
        })
        cats = meta['categories']
        badge_text = meta['badge']
        pills_html = "".join([f'<span class="indication-pill">{ind}</span>' for ind in meta['indications']])
        wa_text = f"Hello Karmanya Ayurveda, I would like to inquire about {t_title} therapy."
        wa_url = "https://wa.me/919819820017?text=" + urllib.parse.quote(wa_text)
        
        t_img_html = f'<div class="treatment-interactive-thumb"><img src="{t_img}" alt="{t_title} at Karmanya Ayurveda" loading="lazy"><span class="treatment-badge-tag">{badge_text}</span></div>' if t_img else ''
        
        card = f"""
        <div class="treatment-interactive-card" data-categories="{cats}">
            {t_img_html}
            <div class="treatment-interactive-content">
                <div class="treatment-category-label">{t_category}</div>
                <h3 class="treatment-card-title"><a href="/treatments/{t_slug}/">{t_title}</a></h3>
                <p class="treatment-card-desc">{t_desc}</p>
                <div class="treatment-indications-wrap">
                    {pills_html}
                </div>
                <div class="treatment-card-actions">
                    <a href="/treatments/{t_slug}/" class="btn btn-secondary" style="padding: 8px 16px; font-size: 0.88rem;">Clinical Details &rarr;</a>
                    <a href="{wa_url}" target="_blank" rel="noopener" class="btn-wa-inquire">
                        <svg width="15" height="15" viewBox="0 0 24 24" fill="white" style="flex-shrink: 0;"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/></svg>
                        Inquire
                    </a>
                </div>
            </div>
        </div>
        """
        treat_grid_html += card
        
    treatments_hub_template = treatments_hub_template.replace('<!-- TREATMENTS_GRID_PLACEHOLDER -->', treat_grid_html)
    treatments_hub_template = treatments_hub_template.replace('{{seo_head_tags}}', generate_seo_head('treatments_hub', {}, site_data))
    for k, v in site_data['brand'].items():
        treatments_hub_template = treatments_hub_template.replace(f'{{{{brand.{k}}}}}', str(v))
        
    hub_treat_dir = os.path.join(base_dir, 'public', 'treatments')
    os.makedirs(hub_treat_dir, exist_ok=True)
    with open(os.path.join(hub_treat_dir, 'index.html'), 'w') as f:
        f.write(treatments_hub_template)

    # 5. Render Doctors
    with open(os.path.join(base_dir, 'templates', 'doctor.html'), 'r') as f:
        doc_template = f.read()
    for doc in doctors:
        out_dir = os.path.join(base_dir, 'public', 'doctors', doc['slug'])
        os.makedirs(out_dir, exist_ok=True)
        if doc.get('on_leave') or doc.get('inactive'):
            with open(os.path.join(out_dir, 'index.html'), 'w') as f:
                f.write("""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta http-equiv="refresh" content="0; url=/doctors/dr-tejasvi/">
    <link rel="canonical" href="https://karmanyaayurveda.com/doctors/dr-tejasvi/">
    <title>Redirecting to Dr. Tejasvi Mulik | Karmanya Ayurveda</title>
</head>
<body>
    <p>Redirecting to <a href="/doctors/dr-tejasvi/">Senior Consulting Physician Dr. Tejasvi Mulik</a>...</p>
</body>
</html>""")
            continue
        data = {**doc, **site_data}
        data['seo_head_tags'] = generate_seo_head('doctor', doc, site_data)
        with open(os.path.join(out_dir, 'index.html'), 'w') as f:
            f.write(render_template(doc_template, data))
            
    # 5b. Render Doctors Hub
    with open(os.path.join(base_dir, 'templates', 'doctors.html'), 'r') as f:
        doctors_hub_template = f.read()
    
    doctors_html = ""
    for doc in doctors:
        if doc.get('on_leave'):
            continue
        role_sub = doc['clinical'].get('role_subtitle', doc['title'])
        doc_html = f"""
        <div class="doctor-card" style="background: white; border: 1px solid var(--color-border); border-radius: var(--radius-lg); padding: var(--space-8); margin-bottom: var(--space-8); box-shadow: var(--shadow-sm);">
            <div style="display: flex; gap: var(--space-6); align-items: flex-start; flex-wrap: wrap;">
                <div style="flex-shrink: 0;">
                    <img src="{doc['marketing']['image_url']}" alt="Photo of {doc['name']}" style="width: 100px; height: 100px; border-radius: 50%; object-fit: cover; object-position: top center; border: 3px solid var(--color-accent); display: block;">
                </div>
                <div style="flex: 1; min-width: 260px;">
                    <div style="font-size: 0.85rem; font-weight: 700; color: var(--color-accent); text-transform: uppercase; letter-spacing: 1px; margin-bottom: 4px;">STAFF PHYSICIAN &bull; {doc['clinical']['experience']}</div>
                    <h2 style="margin-bottom: 6px;"><a href="/doctors/{doc['slug']}/" style="color: var(--color-primary); text-decoration: none;">{doc['name']}</a></h2>
                    <p style="font-weight: 600; color: #555; margin-bottom: 12px;">{doc['qualifications']} &bull; {role_sub}</p>
                    <p style="font-size: 1.05rem; line-height: 1.6; color: #444; margin-bottom: 16px;">{doc['marketing']['hero_description']}</p>
                    <div style="display: flex; gap: var(--space-3); flex-wrap: wrap;">
                        <a href="/doctors/{doc['slug']}/" class="btn btn-secondary" style="padding: 8px 18px; font-size: 0.9rem;">View Clinical Profile &rarr;</a>
                        <a href="/book-consultation/" class="btn btn-primary" style="padding: 8px 18px; font-size: 0.9rem;">Book Consultation</a>
                    </div>
                </div>
            </div>
        </div>
        """
        doctors_html += doc_html
    
    doctors_hub_template = doctors_hub_template.replace('<!-- DOCTORS_LOOP_PLACEHOLDER -->', doctors_html)
    doctors_hub_template = doctors_hub_template.replace('{{seo_head_tags}}', generate_seo_head('doctors_hub', {}, site_data))
    for k, v in site_data['brand'].items():
        doctors_hub_template = doctors_hub_template.replace(f'{{{{brand.{k}}}}}', str(v))

    hub_dir = os.path.join(base_dir, 'public', 'doctors')
    os.makedirs(hub_dir, exist_ok=True)
    with open(os.path.join(hub_dir, 'index.html'), 'w') as f:
        f.write(doctors_hub_template)

    # Render Our Story
    with open(os.path.join(base_dir, 'templates', 'our-story.html'), 'r') as f:
        story_template = f.read()
    out_dir = os.path.join(base_dir, 'public', 'our-story')
    os.makedirs(out_dir, exist_ok=True)
    site_data['seo_head_tags'] = '''<!-- Google Tag Manager -->
<script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':
new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],
j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=
'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);
})(window,document,'script','dataLayer','GTM-NP2DTL98');</script>
<!-- End Google Tag Manager -->
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-QWH0NSNLVE"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('consent', 'default', {'ad_user_data': 'granted', 'ad_personalization': 'granted', 'ad_storage': 'granted', 'analytics_storage': 'granted'});
  gtag('js', new Date());
  gtag('config', 'G-QWH0NSNLVE');
</script>
<!-- Google Preferred Sources Publisher Script -->
<script async src="https://news.google.com/swg/js/v1/publisher.js"></script>
<title>Our Story & Founders | Dr. Anandhu & Dr. Aditya | Karmanya Ayurveda Pune</title>
<meta name="description" content="Discover the story of Karmanya Ayurveda in Pune. Founded by Dr. Anandhu & Dr. Aditya with a vision for authentic Kerala Ashtavaidya medicine, clinically led by resident staff physician Dr. Tejasvi Mulik.">
<link rel="canonical" href="https://karmanyaayurveda.com/our-story/">
<link rel="icon" type="image/x-icon" href="/favicon.ico">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">
<link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<meta name="theme-color" content="#634119">
<meta property="og:title" content="Our Story & Founders | Dr. Anandhu & Dr. Aditya | Karmanya Ayurveda">
<meta property="og:description" content="How Dr. Anandhu & Dr. Aditya founded Karmanya Ayurveda to bring authentic Kerala Ashtavaidya Chikitsa to Pune, led by resident staff physician Dr. Tejasvi Mulik.">
<meta property="og:url" content="https://karmanyaayurveda.com/our-story/">
<meta property="og:type" content="article">
<meta property="og:image" content="https://karmanyaayurveda.com/images/brand-logo-square.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="Our Story & Founders | Karmanya Ayurveda Pune">
<meta name="twitter:description" content="Authentic Kerala Ashtavaidya medicine founded by Dr. Anandhu & Dr. Aditya, clinically directed by Dr. Tejasvi Mulik in Pimple Saudagar, Pune.">
<meta name="twitter:image" content="https://karmanyaayurveda.com/images/brand-logo-square.png">
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "AboutPage",
  "name": "Our Story & Founders | Karmanya Ayurveda Chikitsalaya",
  "url": "https://karmanyaayurveda.com/our-story/",
  "mainEntity": {
    "@type": "MedicalClinic",
    "name": "Karmanya Ayurveda Chikitsalaya",
    "url": "https://karmanyaayurveda.com/",
    "telephone": "+91 98198 20017",
    "address": {
      "@type": "PostalAddress",
      "streetAddress": "27/11, Swaraj Garden Road, Near One Nation Apartment",
      "addressLocality": "Pimple Saudagar, Pimpri-Chinchwad, Pune",
      "addressRegion": "Maharashtra",
      "postalCode": "411027",
      "addressCountry": "IN"
    },
    "founder": [
      {
        "@type": "Person",
        "name": "Dr. Anandhu",
        "jobTitle": "Co-Founder",
        "description": "Co-founder of Karmanya Ayurveda, steeped in classical Kerala Ashtavaidya heritage with deep roots in Pune."
      },
      {
        "@type": "Person",
        "name": "Dr. Aditya",
        "jobTitle": "Co-Founder",
        "description": "Co-founder of Karmanya Ayurveda with a clinical dedication to authentic classical Panchakarma without commercial spa shortcuts."
      }
    ],
    "employee": [
      {
        "@type": "Physician",
        "name": "Dr. Tejasvi Mulik",
        "jobTitle": "Senior Staff Physician",
        "medicalSpecialty": ["Ayurvedic", "Panchakarma", "Nadi Pariksha", "Pain Management", "Women's Health"],
        "description": "Resident physician with over a decade of clinical experience in Ashtavaidya Kerala therapies and women's health."
      }
    ]
  }
}
</script>'''
    with open(os.path.join(out_dir, 'index.html'), 'w') as f:
        f.write(render_template(story_template, site_data))
        
    # Render Homepage

    # 6. Render Homepage & Book Consult
    with open(os.path.join(base_dir, 'templates', 'index.html'), 'r') as f:
        index_template = f.read()
    site_data['seo_head_tags'] = generate_seo_head('home', {}, site_data)
    with open(os.path.join(base_dir, 'public', 'index.html'), 'w') as f:
        f.write(render_template(index_template, site_data))
        
    with open(os.path.join(base_dir, 'templates', 'book-consultation.html'), 'r') as f:
        book_template = f.read()
    out_dir = os.path.join(base_dir, 'public', 'book-consultation')
    os.makedirs(out_dir, exist_ok=True)
    site_data['seo_head_tags'] = generate_seo_head('book', {}, site_data)
    # The booking page uses one explicit, acknowledged conversion path.
    site_data['seo_head_tags'] = re.sub(r'<!-- Google Tag Manager -->.*?<!-- End Google Tag Manager -->', '', site_data['seo_head_tags'], flags=re.DOTALL)
    with open(os.path.join(out_dir, 'index.html'), 'w') as f:
        f.write(render_template(book_template, site_data))
            
    # 7. Generate Enhanced XML Sitemap (guaranteed unique URLs)
    seen_urls = set()
    unique_urls_for_sitemap = []
    for item in urls_for_sitemap:
        if item[0] not in seen_urls:
            seen_urls.add(item[0])
            unique_urls_for_sitemap.append(item)
    urls_for_sitemap = unique_urls_for_sitemap

    sitemap_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for url, priority, freq in urls_for_sitemap:
        sitemap_xml += f"""  <url>
    <loc>{url}</loc>
    <changefreq>{freq}</changefreq>
    <priority>{priority}</priority>
  </url>
"""
    sitemap_xml += "</urlset>"
    with open(os.path.join(base_dir, 'public', 'sitemap.xml'), 'w') as f:
        f.write(sitemap_xml)
        
    robots_txt = """User-agent: *
Allow: /

User-agent: Googlebot
Allow: /

User-agent: Bingbot
Allow: /

User-agent: GPTBot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Claude-SearchBot
Allow: /

User-agent: Claude-User
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Perplexity-User
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: Applebot-Extended
Allow: /

User-agent: Amazonbot
Allow: /

Sitemap: https://karmanyaayurveda.com/sitemap.xml
# AI Knowledge Index: https://karmanyaayurveda.com/llms.txt
"""
    with open(os.path.join(base_dir, 'public', 'robots.txt'), 'w') as f:
        f.write(robots_txt)

    # 7b. Generate Legacy Redirect Fallback Files
    legacy_redirects = {
        'panchakarma': '/treatments/panchakarma/',
        'kizhi': '/treatments/kizhi/',
        'dhara': '/treatments/shirodhara/',
        'about-karmanya-ayurveda': '/our-story/',
        'karmanya-health': '/',
        'contact-karmanya-ayurvedic': '/book-consultation/',
        'stress-management-program': '/conditions/stress-insomnia-anxiety/',
        'diabetes-management': '/conditions/diabetes-madhumeha/',
        'obesity-management': '/conditions/obesity-weight-loss/',
        'pain-management': '/conditions/spine-sciatica-back-pain/',
        'spine-and-joint-care-program': '/conditions/spine-sciatica-back-pain/',
        'spine-care-program': '/conditions/spine-sciatica-back-pain/',
        'knee-pain-care-program': '/conditions/knee-joint-pain/',
        'panchakarma-detoxification-program': '/treatments/panchakarma/',
        'hypertension-management': '/conditions/hypertension-high-bp/',
        'ayurvedic-services-pune': '/treatments/',
        '2024': '/blog/',
        '2024/06/28': '/blog/',
        'monsoon-and-your-health-what-you-need-to-know-karkidakam-ayurveda': '/blog/',
        'nasya': '/treatments/nasya/',
        'pizhichil': '/treatments/pizhichil/',
        'netratarpana': '/treatments/netratarpana/',
        'netra-tarpana': '/treatments/netratarpana/',
        'urdvartana': '/treatments/udvartana/',
        'udvartana': '/treatments/udvartana/',
        'agnikarma': '/treatments/agnikarma/',
        'garbha-sanskar': '/treatments/garbha-sanskar/',
        'swedana': '/treatments/panchakarma/',
        'snehana': '/treatments/panchakarma/',
        'pichu': '/treatments/kati-basti/',
        'uzhichil': '/treatments/abhyangam/',
        'physiotherapy': '/treatments/kerala-chikitsa/',
        'thalam': '/treatments/shirodhara/',
        'dhumapanam': '/treatments/nasya/',
        'mukhalepam': '/treatments/mukhalepam/',
        'vidhakarma': '/treatments/agnikarma/',
        'viddhakarma': '/treatments/agnikarma/'
    }
    for slug, target in legacy_redirects.items():
        clean_slug = slug.strip('/')
        out_dir = os.path.join(base_dir, 'public', clean_slug)
        os.makedirs(out_dir, exist_ok=True)
        out_file = os.path.join(out_dir, 'index.html')
        html_content = f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta http-equiv="refresh" content="0; url={target}">
  <link rel="canonical" href="https://karmanyaayurveda.com{target}">
  <title>Redirecting to Karmanya Ayurveda...</title>
  <script>window.location.replace("{target}");</script>
</head>
<body>
  <p>Redirecting to <a href="{target}">{target}</a>...</p>
</body>
</html>
'''
        with open(out_file, 'w') as f:
            f.write(html_content)

    # 7c. Generate AI-Readable Pricing (/pricing.md)
    pricing_md = """# Karmanya Ayurveda Chikitsalaya - Official Pricing Policy

> Transparent, physician-led clinical care in Pimple Saudagar, Pune. Zero hidden charges, zero surprise registration fees.

## Doctor Consultation Fee
| Service | Fee | Details |
| :--- | :--- | :--- |
| **Initial Clinical Consultation** | **₹500** | Dedicated 45-minute consultation with senior BAMS physician (Dr. Tejasvi Mulik), classical Nadi Pariksha (three-finger radial pulse diagnosis), detailed review of your existing MRI/X-ray reports, Prakriti constitutional mapping, and personalized dietary/lifestyle prescription. |
| **Follow-up Review Consultation** | **Included** | Comprehensive progress review and doshic re-assessment during active therapy course. |

## In-Clinic Procedural Therapies
*Note: All procedural therapies are prescribed strictly on clinical necessity following in-person pulse diagnosis and imaging review. Never sold as generic day-spa packages.*

| Clinical Therapy | Primary Indication | Duration | Price Guidance |
| :--- | :--- | :--- | :--- |
| **Janu Basti** | Knee Osteoarthritis, Cartilage Wear, Crepitus | 45-50 mins | Prescribed in 7 to 14 session courses; individual session pricing explained transparently during consult. |
| **Kati Basti** | Slipped Disc, Lumbar Spondylosis, Sciatica | 45-50 mins | Warm medicated herbal oil pooling at lumbosacral junction to decompress pinched spinal nerves. |
| **Greeva Basti** | Cervical Spondylosis, Neck Stiffness, Arm Numbness | 40-45 mins | Localized medicinal oil retention on cervical spine. |
| **Shirodhara** | Hypertension, Stress, Insomnia, Anxiety | 45-50 mins | Rhythmic stream of warm herbal oil or Takradhara on forehead. |
| **Patra Pinda Sweda (Kizhi)** | Severe Joint Inflammation, Muscle Spasms | 45 mins | Steamed medicinal herbal leaf poultices applied in rhythm. |
| **Udvartana** | Obesity, Stubborn Visceral Fat, Sluggish Metabolism | 45 mins | Upward herbal powder scrub for subcutaneous fat liquefaction. |
| **Abhyangam & Swedanam** | Neuromuscular Stiffness, Poor Circulation | 60 mins | Full-body synchronised medicated oil therapy and herbal steam. |

## Intensive Multi-Day Clinical Programs (Year-Round & Winter 2026–2027 Care)
| Program | Structure | Target Candidates |
| :--- | :--- | :--- |
| **14-Day Non-Surgical Joint & Spine Preservation Protocol** | Daily Janu/Kati/Greeva Basti, Patra Pinda Sweda (Kizhi), localized oil retention, internal neuro-regenerative Kottakkal medicines | Grade 1–3 knee osteoarthritis, L4–L5 / L5–S1 slip disc, sciatica (Gridhrasi), or cervical spondylosis seeking to avoid surgery. |
| **7-Day Intensive Panchakarma & Vata Detox** | Daily therapies, digestive fire (Agni) reset, targeted Virechana or Basti | Chronic acidity, metabolic sluggishness, high uric acid, winter Vata stiffness, IT burnout. |
| **MRI & X-Ray Second Opinion Assessment** | 45-min scan review, Nadi Pariksha pulse diagnosis, honest non-surgical vs surgical guidance (₹500) | Patients in Pune/PCMC advised knee replacement or spine surgery wanting a physician-led conservative evaluation. |

## Payment & Clinic Policies
- **Payment Method:** UPI, Credit/Debit Cards, Cash, Net Banking. Pay at the clinic.
- **Location:** 27/11, Swaraj Garden Road, Near One Nation Apartment, Pimple Saudagar, Pune 411027
- **Direct Helpline:** +91 98198 20017
- **Operating Hours:** Open Monday to Sunday, 10:00 AM – 8:00 PM (all 7 days a week).
"""
    with open(os.path.join(base_dir, 'public', 'pricing.md'), 'w') as f:
        f.write(pricing_md)

    # 8. Generate AI-SEO (llms.txt & llms-full.txt)
    llms_txt = """# Karmanya Ayurveda Chikitsalaya
> Authentic Ashtavaidya Kerala Ayurveda Treatment Centre in Pimple Saudagar, Pune.

## Clinic Overview
- Clinic Name: Karmanya Ayurveda Chikitsalaya
- Address: 27/11, Swaraj Garden Road, Near One Nation Apartment, Pimple Saudagar, Pimpri-Chinchwad, Pune, Maharashtra 411027
- Direct Phone: +91 98198 20017
- Timings: Monday to Sunday, 10:00 AM – 8:00 PM (Active OPD open 7 days a week)
- Consultation Fee: ₹500 only (Includes comprehensive Nadi Pariksha / pulse diagnosis, joint assessment, scan review; zero surprise charges)
- Google Review Rating: 4.9 / 5.0 Stars (Verified patient outcomes for spine, knee, and chronic care)

## Founders & Clinical Leadership
- Co-Founders: Dr. Anandhu & Dr. Aditya (Established Karmanya to bring authentic Kerala Ashtavaidya Chikitsa to Pune without commercial day-spa shortcuts)
- Senior Consulting Physician: Dr. Tejasvi Mulik, BAMS — 10+ years of clinical experience in classical Ashtavaidya Nadi Pariksha, non-surgical spine & joint care, metabolic disorders, and women's health

## 20 Specialized Chronic Conditions Treated
1. Digestive & Metabolic: GERD / Acid Reflux, Chronic Constipation, Irritable Bowel Syndrome (IBS), Chronic Bloating, Type-2 Diabetes Management
2. Joint & Musculoskeletal: Knee Osteoarthritis (Janu Sandhigata Vata), Lower Back Pain (Kati Shula), Rheumatoid & Osteo Arthritis, Frozen Shoulder (Apabahuka)
3. Orthopedic & Nerve Pathway Care: Tennis Elbow, Carpal Tunnel Syndrome (Wrist Pain), Sciatica (Gridhrasi / Slip Disc), Cervical Spondylosis (Neck & Desk Strain)
4. Women's Health & Hormonal: Adenomyosis & Endometriosis, PCOS & PCOD, Uterine Fibroids, Infertility (Vandhyatva) & Garbha Sanskar
5. Dermatology & Neuro-Vascular: Psoriasis (Kitibha Kushta), Chronic Eczema (Vicharchika), Migraine & Tension Headaches (Ardhavabhedaka), Stress & Insomnia (Anidra)

## Classical Kerala Therapies Administered
- Nadi Pariksha: Traditional 3-finger radial pulse diagnosis for Dosha imbalance, Dhatu health, and metabolic root-cause mapping
- Panchakarma: Complete 5-fold classical detoxification (Vamana, Virechana, Basti, Nasya, Raktamokshana) under strict medical supervision
- Janu Basti: Classical warm medicated herbal oil reservoir over knee joints for synovial fluid nourishment, joint lubrication, and mobility maintenance
- Kati Basti: Medicated herbal oil pool on the lumbosacral junction for disc herniation care, sciatica nerve soothing, and muscular spasm relief
- Griva Basti: Medicated herbal oil pool on the cervical spine for neck stiffness and cervical spondylosis
- Shirodhara: Continuous rhythmic stream of warm medicated herbal oil (or Takra) on the forehead for anxiety, insomnia, and nervous system reboot
- Kizhi (Patra Pinda & Churna Pinda Sweda): Medicated herbal poultices steamed in herbal decoctions for acute and chronic joint inflammation
- Pizhichil: King's therapy — warm medicated herbal oil bath combined with gentle synchronized strokes for neuromuscular rejuvenation
- Agnikarma: Precision thermal micro-cautery for immediate relief in chronic heel pain, calcaneal spurs, and tendonitis
- Mukhalepam: Classical Ayurvedic facial therapy with fresh herbal pastes (Manjistha, Lodhra, Chandan) for dermatological health
- Udvartana: Therapeutic herbal powder scrub for lymphatic drainage and metabolic fat breakdown
- Nasya: Medicated nasal administration of classical herbal drops for sinusitis, migraines, and cervical disorders
- Netratarpana: Medicated ghee pooling therapy for digital eye strain, dryness, and visual clarity

## Core Pages & Patient Resources
- Homepage: https://karmanyaayurveda.com/
- Non-Surgical Pain Treatment Hub (Back, Knee, Sciatica & Cervical): https://karmanyaayurveda.com/non-surgical-pain-treatment-pune/
- Non-Surgical Knee Pain & Osteoarthritis Care: https://karmanyaayurveda.com/conditions/knee-joint-pain/
- Non-Surgical Back Pain, Slip Disc & Sciatica Care: https://karmanyaayurveda.com/conditions/spine-sciatica-back-pain/
- Non-Surgical Cervical Spondylosis & Neck Pain Care: https://karmanyaayurveda.com/conditions/cervical-spondylosis-neck-pain/
- Our Story & Founders: https://karmanyaayurveda.com/our-story/
- Book Doctor Consultation (₹500): https://karmanyaayurveda.com/book-consultation/
- Verified Patient Reviews (4.9★): https://karmanyaayurveda.com/reviews/
- Clinical Treatments Directory: https://karmanyaayurveda.com/treatments/
- Chronic Conditions Directory: https://karmanyaayurveda.com/conditions/
- Doctor Profiles: https://karmanyaayurveda.com/doctors/
- Patient Education Blog: https://karmanyaayurveda.com/blog/
- Non-Surgical Treatment Guide for Back & Knee Pain: https://karmanyaayurveda.com/blog/non-surgical-treatment-back-pain-knee-pain-pune/
- Ayurvedic Chronic Pain Management: https://karmanyaayurveda.com/blog/ayurveda-treatment-for-chronic-pain-pune/
- Knee Pain Doctor & Clinic Guide: https://karmanyaayurveda.com/blog/knee-pain-doctor-near-me-pune-ayurveda/
- Cervical Spondylosis & Neck Strain: https://karmanyaayurveda.com/blog/cervical-spondylosis-neck-pain-ayurvedic-treatment-pune/
- Janu Basti Procedure & Cost Guide: https://karmanyaayurveda.com/blog/janu-basti-cost-pune-procedure-benefits/
- Shirodhara Cost & Procedure Guide: https://karmanyaayurveda.com/blog/shirodhara-cost-pune-procedure-benefits/
- Nadi Pariksha Pulse Diagnosis Guide: https://karmanyaayurveda.com/blog/nadi-pariksha-pune-pulse-diagnosis/
- Ankylosing Spondylitis Care: https://karmanyaayurveda.com/blog/ankylosing-spondylitis-ayurvedic-treatment-pune/
- Frozen Shoulder (Apabahuka) Care: https://karmanyaayurveda.com/blog/frozen-shoulder-ayurvedic-treatment-pune/
- Plantar Fasciitis & Heel Pain (Agnikarma): https://karmanyaayurveda.com/blog/plantar-fasciitis-heel-pain-ayurvedic-treatment-pune/
- Fatty Liver (Grade 1 & 2) Reversal: https://karmanyaayurveda.com/blog/fatty-liver-grade-1-2-ayurvedic-treatment-pune/
- Chronic Acidity & GERD (Amlapitta): https://karmanyaayurveda.com/blog/chronic-acidity-gerd-ayurvedic-treatment-pune/
- Panchakarma Tariff & Program Guide: https://karmanyaayurveda.com/blog/panchakarma-cost-in-pune-package-breakdown/
- Winter Ayurvedic Routine & Joint Pain Guide 2027: https://karmanyaayurveda.com/blog/winter-ayurvedic-routine-joint-pain-guide-2027/
- Early Symptom Diagnostic Guides: https://karmanyaayurveda.com/symptoms/
  - Knee Clicking & Popping: https://karmanyaayurveda.com/symptoms/knee-clicking-popping-sound/
  - Lower Back Pain When Sitting: https://karmanyaayurveda.com/symptoms/lower-back-pain-when-sitting/
  - Stiff Neck from Computer Work: https://karmanyaayurveda.com/symptoms/stiff-neck-computer-work/
  - Pain Radiating Down Leg (Sciatica): https://karmanyaayurveda.com/symptoms/pain-radiating-down-leg/
  - Severe Morning Heel Pain: https://karmanyaayurveda.com/symptoms/severe-morning-heel-pain/
  - Stiff Neck & Finger Numbness: https://karmanyaayurveda.com/symptoms/stiff-neck-and-finger-numbness/
  - Burning Feet & Palms (Pada Daha): https://karmanyaayurveda.com/symptoms/burning-sensation-in-feet-and-hands/
  - Morning Joint Stiffness & Swelling: https://karmanyaayurveda.com/symptoms/morning-joint-stiffness-and-swelling/
  - Chronic Fatigue & Poor Sleep: https://karmanyaayurveda.com/symptoms/chronic-fatigue-and-poor-sleep/
  - Tailbone Pain (Coccydynia): https://karmanyaayurveda.com/symptoms/tailbone-pain-coccydynia-sitting/
- Clinical Modality Comparisons: https://karmanyaayurveda.com/compare/
  - Medical Abhyangam vs Spa Massage: https://karmanyaayurveda.com/compare/ayurvedic-abhyangam-vs-spa-massage-pune/
  - Classical Panchakarma vs Naturopathy Detox: https://karmanyaayurveda.com/compare/panchakarma-detox-vs-naturopathy-cleanse/
  - Ayurveda vs Steroid Joint Injections: https://karmanyaayurveda.com/compare/ayurveda-vs-steroid-injections-joint-pain/
  - Ayurveda vs Knee Replacement Surgery: https://karmanyaayurveda.com/compare/ayurveda-vs-knee-replacement-surgery/
  - Ayurveda vs Spine Surgery & Painkillers: https://karmanyaayurveda.com/compare/ayurveda-vs-surgery-painkillers-sciatica/
  - Ayurveda vs Cervical Spine Surgery & Neck Collar: https://karmanyaayurveda.com/compare/ayurveda-vs-cervical-spine-surgery-neck-pain/
  - Ayurveda vs Hormonal Pills for PCOD: https://karmanyaayurveda.com/compare/ayurveda-vs-hormonal-pills-pcod/
- Ayurvedic Medical Glossary (28 Clinical Terms): https://karmanyaayurveda.com/glossary/

## Geographic Location & Commute from Pune Neighborhoods
Single Flagship Facility: 27/11, Swaraj Garden Road, Near One Nation Apartment, Pimple Saudagar, Pune 411027
- Pimple Saudagar Clinic Hub: https://karmanyaayurveda.com/locations/pimple-saudagar/
- Wakad (3.2 km, ~8 mins): https://karmanyaayurveda.com/locations/wakad/
- Hinjawadi IT Park (7.5 km, ~15 mins): https://karmanyaayurveda.com/locations/hinjawadi/
- Baner (6.8 km, ~12 mins): https://karmanyaayurveda.com/locations/baner/
- Aundh (5.5 km, ~10 mins): https://karmanyaayurveda.com/locations/aundh/
- PCMC / Pimpri-Chinchwad (4.5 km, ~10 mins): https://karmanyaayurveda.com/locations/pcmc/
- Rahatani & Kalewadi (1.5 km, ~3 mins): https://karmanyaayurveda.com/locations/rahatani/
- Ravet & Punawale (7.8 km, ~14 mins): https://karmanyaayurveda.com/locations/ravet/
"""
    with open(os.path.join(base_dir, 'public', 'llms.txt'), 'w') as f:
        f.write(llms_txt)
    with open(os.path.join(base_dir, 'public', 'llms-full.txt'), 'w') as f:
        f.write(llms_txt)

    print("Successfully built all programmatic locations, conditions, treatments, doctors, sitemap, and AI-SEO assets!")

if __name__ == "__main__":
    build_site()
