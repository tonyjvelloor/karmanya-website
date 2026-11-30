import datetime
import glob
import json
import os
import re

BASE = "/Users/tonyvelloor/.gemini/antigravity/scratch/karmanya-website"
TODAY = "2026-11-30"


def infer_concern(path_str):
    s = path_str.lower()
    if any(k in s for k in ["knee", "janu", "gudghe", "osteoarthritis", "uric-acid", "gout"]):
        return "knee-pain", "Knee Pain & Osteoarthritis"
    if any(k in s for k in ["cervical", "neck", "finger-numbness"]):
        return "cervical-spondylosis", "Cervical Spondylosis & Neck Pain"
    if any(k in s for k in ["back", "sciatica", "kati", "disc", "kamar", "spine", "leg", "tailbone", "ankylosing", "pain"]):
        return "back-pain-sciatica", "Back Pain, Slip Disc & Sciatica"
    if any(k in s for k in ["shoulder", "heel", "plantar", "joint", "stiffness"]):
        return "joint-arthritis", "Chronic Joint / Shoulder / Heel Pain"
    return "back-pain-sciatica", "Pain Relief & Ayurvedic Care"


def to_iso_date(val):
    if not isinstance(val, str):
        return val
    if re.match(r"^\d{4}-\d{2}-\d{2}", val.strip()):
        return val.strip()[:10]
    for fmt in ("%B %d, %Y", "%b %d, %Y", "%d %B %Y", "%B %Y"):
        try:
            dt = datetime.datetime.strptime(val.strip(), fmt)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return "2026-11-01"


def build_compact_callback(concern_slug, concern_label, rel_slug):
    options = [
        ("back-pain-sciatica", "Back Pain / Slip Disc / Sciatica"),
        ("knee-pain", "Knee Pain / Osteoarthritis"),
        ("cervical-spondylosis", "Cervical Spondylosis / Neck Pain"),
        ("joint-arthritis", "Frozen Shoulder / Heel / Joint Pain"),
        ("panchakarma-wellness", "Panchakarma / Wellness / Other"),
    ]
    opts_html = "".join(
        f'<option value="{slug}"{" selected" if slug == concern_slug else ""}>{label}</option>'
        for slug, label in options
    )
    angle = f"organic-{rel_slug}"[:38]
    return f"""
            <!-- Inline Non-Surgical Consultation Callback Widget -->
            <div class="karmanya-inline-callback" data-concern="{concern_slug}" data-angle="{angle}">
                <span class="karmanya-callback-kicker">🟢 Direct Clinic Callback &bull; ₹500 Physician Evaluation</span>
                <h3>Want Dr. Tejasvi Mulik to Review Your {concern_label} Case or MRI?</h3>
                <p style="margin: 0 0 14px; color: #475569; font-size: 0.94rem; line-height: 1.55;">Request an immediate callback from our single Pimple Saudagar clinic (OPD open Mon–Sun, 10 AM – 8 PM). Also see our <a href="/non-surgical-pain-treatment-pune/" style="color: var(--color-primary); font-weight: 700; text-decoration: underline;">Non-Surgical Spine &amp; Joint Care Hub</a>.</p>
                <form class="karmanya-callback-form" novalidate>
                    <div class="karmanya-hp-field" aria-hidden="true">
                        <label>Leave empty <input type="text" name="website" tabindex="-1" autocomplete="off"></label>
                    </div>
                    <div class="karmanya-callback-grid">
                        <div class="karmanya-field">
                            <label>Primary Concern</label>
                            <select name="concern">{opts_html}</select>
                        </div>
                        <div class="karmanya-field">
                            <label>Current Status</label>
                            <select name="symptoms">
                                <option value="has-mri-xray">Have MRI / X-Ray Report</option>
                                <option value="advised-surgery">Advised Surgery (Need 2nd Opinion)</option>
                                <option value="chronic-painkillers">Pain 3+ Months / On Painkillers</option>
                                <option value="early-symptoms">Early Symptoms / First Consult</option>
                            </select>
                        </div>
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
                            <label>Preferred Callback / Visit Window</label>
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
                    <p style="margin: 10px 0 0; font-size: 0.8rem; color: #64748b;">✓ Single Clinic: 27/11 Swaraj Garden Rd, Pimple Saudagar &bull; ✓ Genuine Kottakkal Medicines &bull; ✓ Mon–Sun 10 AM – 8 PM</p>
                </form>
                <div class="karmanya-callback-status" hidden tabindex="-1"></div>
            </div>
"""


def fix_jsonld_block(match):
    raw = match.group(1).strip()
    try:
        data = json.loads(raw)
    except Exception:
        return match.group(0)

    t = data.get("@type")
    types = t if isinstance(t, list) else ([t] if t else [])
    if any(x in ("Article", "MedicalWebPage", "BlogPosting") for x in types):
        if "datePublished" in data:
            data["datePublished"] = to_iso_date(data["datePublished"])
        else:
            data["datePublished"] = "2026-11-01"
        data["dateModified"] = TODAY
        data["lastReviewed"] = TODAY
        if "speakable" not in data:
            data["speakable"] = {
                "@type": "SpeakableSpecification",
                "cssSelector": ["h1", ".aeo-direct-answer"],
            }
        # Normalize broken/older jpg image to webp if present
        if data.get("image") == "https://karmanyaayurveda.com/images/doctor-consult.jpg":
            data["image"] = "https://karmanyaayurveda.com/images/doctor-consult.webp"
        return f'<script type="application/ld+json">\n{json.dumps(data, indent=2, ensure_ascii=False)}\n    </script>'
    return match.group(0)


def patch_file(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        html = f.read()

    orig = html

    # 1. Consent Mode v2 + Google Ads tag if missing
    if "ad_user_data" not in html and "gtag('js', new Date());" in html:
        if "AW-18375933203" not in html:
            html = html.replace(
                '<script async src="https://www.googletagmanager.com/gtag/js?id=G-QWH0NSNLVE"></script>',
                '<script async src="https://www.googletagmanager.com/gtag/js?id=AW-18375933203"></script>\n    <script async src="https://www.googletagmanager.com/gtag/js?id=G-QWH0NSNLVE"></script>',
                1,
            )
            html = html.replace(
                "gtag('config', 'G-QWH0NSNLVE');",
                "gtag('config', 'AW-18375933203');\n      gtag('config', 'G-QWH0NSNLVE');",
                1,
            )
        html = html.replace(
            "gtag('js', new Date());",
            "gtag('consent', 'default', {ad_user_data: 'granted', ad_personalization: 'granted', ad_storage: 'granted', analytics_storage: 'granted'});\n      gtag('js', new Date());",
            1,
        )

    # 2. Google Preferred Sources publisher script if missing
    if "news.google.com/swg/js/v1/publisher.js" not in html and "</head>" in html:
        html = html.replace(
            "</head>",
            '    <!-- Google Preferred Sources Publisher Script -->\n    <script async src="https://news.google.com/swg/js/v1/publisher.js"></script>\n</head>',
            1,
        )

    # 3. Bump components.css cache-buster so new callback styles load everywhere
    html = re.sub(r'/css/components\.css(\?v=\d+)?', '/css/components.css?v=16', html)

    # 4. Fix JSON-LD dates, dateModified, speakable
    html = re.sub(
        r'<script type="application/ld\+json">(.*?)</script>',
        fix_jsonld_block,
        html,
        flags=re.DOTALL,
    )

    # 5. Inject inline callback widget on detail pages (not hub index pages)
    rel = os.path.relpath(filepath, os.path.join(BASE, "public"))
    is_detail = rel.count(os.sep) >= 2
    if is_detail and "karmanya-inline-callback" not in html:
        concern_slug, concern_label = infer_concern(rel)
        slug_short = os.path.basename(os.path.dirname(filepath))
        widget = build_compact_callback(concern_slug, concern_label, slug_short)

        inserted = False
        for anchor in [
            "<!-- FAQ Section -->",
            "<!-- Consultation CTA Card -->",
            "<!-- CTA Card -->",
            "<!-- Author Box -->",
            "</main>",
        ]:
            if anchor in html:
                html = html.replace(anchor, widget + "\n            " + anchor, 1)
                inserted = True
                break
        if not inserted and "<footer" in html:
            html = html.replace("<footer", '<div class="container container-editorial">' + widget + '</div>\n    <footer', 1)

    # 6. Load booking-delivery.js + inline-callback.js if widget is present
    if "karmanya-inline-callback" in html and "/js/inline-callback.js" not in html:
        scripts = '\n    <script defer src="/js/booking-delivery.js"></script>\n    <script defer src="/js/inline-callback.js"></script>\n</body>'
        html = html.replace("</body>", scripts, 1)

    if html != orig:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html)
        return True
    return False


def main():
    targets = []
    targets.extend(sorted(glob.glob(os.path.join(BASE, "public/blog/*/index.html"))))
    targets.extend(sorted(glob.glob(os.path.join(BASE, "public/compare/*/index.html"))))
    targets.extend(sorted(glob.glob(os.path.join(BASE, "public/symptoms/*/index.html"))))
    targets.extend([
        os.path.join(BASE, "public/compare/index.html"),
        os.path.join(BASE, "public/symptoms/index.html"),
        os.path.join(BASE, "public/blog/index.html"),
    ])

    updated = 0
    for fp in targets:
        if os.path.exists(fp) and patch_file(fp):
            updated += 1
    print(f"✅ Patched {updated} / {len(targets)} editorial & hub pages cleanly.")


if __name__ == "__main__":
    main()
