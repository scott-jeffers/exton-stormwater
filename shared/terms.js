/* The notice a visitor agrees to before using the site, the same one Scott Jeffers' other stormwater sites show. shared/shell.js loads it on every page except
   the license page, so anyone can read the full terms without agreeing. Colors come from shared/atlas.css. */
{
const SITE = {
  place: 'Flood Atlas',
  notOfficial: 'It is not a government website.',
  extra: 'The communities covered here and their counties have extra permission. Firms they hire do not.',
  owners: 'Anthropocene Engineering, LLC or Scott Jeffers',
  terms: '../license.html#terms', license: '../license.html',   // from the folder this file is in
  version: '2027-01-02',   // change this date only when the terms change: everyone is then asked again
  key: 'terms-flood-atlas'
};
// The answer stays in this browser. The cookie lets one answer cover flood-atlas.com and its subdomains; storage backs it up. It holds only the date of the terms.
const ours = /(^|\.)flood-atlas\.com$/.test(location.hostname);
function readAnswer() {
  const cookie = document.cookie.split('; ').find(c => c.startsWith(SITE.key + '='));
  if (cookie) return cookie.slice(SITE.key.length + 1);
  try { return localStorage.getItem(SITE.key); } catch { return null; }
}
function saveAnswer(version) {
  document.cookie = `${SITE.key}=${version}; path=/; max-age=34560000; SameSite=Lax${ours ? '; domain=flood-atlas.com; Secure' : ''}`;   // 400 days, the longest browsers allow
  try { localStorage.setItem(SITE.key, version); } catch { /* storage is off: the cookie is enough */ }
}

const from = document.currentScript.src, address = page => new URL(page, from).href;   // so that pages in any folder can load this file
if (readAnswer() === SITE.version) saveAnswer(SITE.version);   // each visit renews the cookie
else {
  const style = document.createElement('style'), box = document.createElement('dialog');
  style.textContent = `
.terms-box { --color-ink: var(--fa-ink); --color-ink-2: var(--fa-river-d); --color-muted: var(--fa-ink2); --color-paper: var(--fa-card); --color-focus: var(--fa-river); --radius-pill: 10px; }
.terms-box::backdrop { --color-ink: #13263a; }
.terms-box { box-sizing: border-box; width: min(36rem, calc(100% - 2rem)); max-height: calc(100dvh / var(--k, 1) - 2rem); margin: auto; padding: clamp(1.25rem, 4vw, 2rem); padding-bottom: 0; overflow-y: auto; border: 1px solid var(--color-ink, CanvasText); background: var(--color-paper, Canvas); color: var(--color-ink, CanvasText); font: 400 16px/1.5 var(--fa-sans); }
.terms-box::backdrop { background: var(--color-ink, black); opacity: 0.6; }
.terms-box h2 { margin: 0; max-width: none; font-size: 1.5rem; line-height: 1.2; } .terms-box h2:focus { outline: none; }
.terms-box ul { margin: 1rem 0; padding: 0 0 0 1.2em; list-style: disc; } .terms-box li { display: list-item; margin: 0.5rem 0 0; padding: 0; border: 0; } .terms-box p { margin: 0.75rem 0 0; max-width: none; }
.terms-box a { color: inherit; text-decoration: underline; text-underline-offset: 0.2em; }
.terms-box div { position: sticky; bottom: 0; margin-top: 0.5rem; padding: 0.75rem 0 clamp(1rem, 4vw, 1.75rem); background: var(--color-paper, Canvas); }
.terms-box button { display: block; width: 100%; min-height: 48px; border: 1px solid var(--color-ink, CanvasText); border-radius: var(--radius-pill, 6px); background: var(--color-ink, CanvasText); color: var(--color-paper, Canvas); font: inherit; font-weight: 650; cursor: pointer; }
.terms-box button:hover { background: var(--color-ink-2, CanvasText); } .terms-box button:active { background: var(--color-muted, CanvasText); }
.terms-box :is(a, button):focus-visible { outline: 3px solid var(--color-focus, Highlight); outline-offset: 3px; }`;
  box.className = 'terms-box'; box.setAttribute('aria-labelledby', 'terms-title');
  box.innerHTML = `<h2 id="terms-title" tabindex="-1" autofocus>Before you use this site</h2>
<ul><li><b>This is not engineering work or engineering advice.</b> ${SITE.notOfficial} Don’t use it for design, permitting, construction or decisions in an emergency.</li>
<li><b>These maps are planning drafts, not a finding about any one property.</b> Do not use them to appraise a home, set or deny insurance or a loan, or set a price or rent. Homeowners and renters may use them to understand and reduce their own flood risk, and to ask for help. Nothing here changes what the law requires you to disclose.</li>
<li><b>Free to use with credit,</b> but not for commercial use without written permission. ${SITE.extra}</li>
<li><b>Everything is provided as is.</b> It may be incomplete, out of date or wrong. As far as the law allows, you agree not to hold ${SITE.owners} liable, or bring a claim against them, over anything on this site.</li></ul>
<p><a href="${address(SITE.terms)}">Read the full terms</a> or <a href="${address(SITE.license)}">the license</a>. You don’t have to agree first.</p><div><button type="button">I agree</button></div>`;
  let agreed = false; box.querySelector('button').onclick = () => { agreed = true; saveAnswer(SITE.version); box.close(); box.remove(); style.remove(); };
  box.addEventListener('cancel', e => e.preventDefault()); box.addEventListener('close', () => { if (!agreed) box.showModal(); });   // Escape is not an answer
  document.head.append(style); document.body.append(box); box.showModal();
}
}
