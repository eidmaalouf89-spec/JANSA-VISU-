# viewer_renderer.py — Phase 6: Enhanced viewer with landing cards + A3 print
# Extracted from main.py._render_viewer() for maintainability
import json


def _fmt(n: int) -> str:
    """Format integer with narrow non-breaking space as thousands separator."""
    return f"{n:,}".replace(",", "\u202f")


def _health_emoji(total: int, open_late: int) -> str:
    """Derive health emoji from open_late/total ratio."""
    if total == 0:
        return "⚪"
    pct = open_late / total * 100
    if pct < 5:
        return "🟢"
    elif pct <= 15:
        return "🟡"
    else:
        return "🔴"


def render_viewer(fiches_meta: list[dict], week_num: int, year: int) -> str:
    """
    Generate enhanced viewer.html:
      - Top bar: project title, week badge, grand total, dropdown, buttons
      - Landing page: 14 consultant cards with key stats
      - iframe view: loads selected fiche
      - Print all: A3 page-break-per-fiche with inline styles
    """

    # ── Grand totals ────────────────────────────────────────────────────────
    grand_total = sum(m["total"] for m in fiches_meta)
    grand_open  = sum(m["open_count"] for m in fiches_meta)

    # ── Cards HTML ──────────────────────────────────────────────────────────
    cards_html_parts = []
    for m in fiches_meta:
        total      = m["total"]
        open_count = m["open_count"]
        open_late  = m["open_late"]
        open_ok    = open_count - open_late

        health   = _health_emoji(total, open_late)
        pct_open = round(open_count / total * 100) if total > 0 else 0

        # Bar widths as % of total (capped at 100)
        bar_ok_w   = round(open_ok   / total * 100, 1) if total > 0 else 0
        bar_late_w = round(open_late / total * 100, 1) if total > 0 else 0

        cards_html_parts.append(f"""
      <div class="card" onclick="loadFiche('{m['filename']}')" title="Ouvrir la fiche {m['display_name']}">
        <div class="card-role">{m['role']}</div>
        <div class="card-name">{m['display_name']}</div>
        <div class="card-total">{_fmt(total)}<span class="card-total-lbl"> docs</span></div>
        <div class="card-open-row">
          <span class="card-open-lbl">En attente</span>
          <span class="card-open-n">{_fmt(open_count)}</span>
          <span class="card-open-pct">{pct_open}\u202f%</span>
        </div>
        <div class="card-bar-track">
          <div class="card-bar-ok"   style="width:{bar_ok_w}%"  ></div>
          <div class="card-bar-late" style="width:{bar_late_w}%"></div>
        </div>
        <div class="card-footer">
          <span class="health">{health}</span>
          <span class="pill pill-ok">{_fmt(open_ok)}\u202fok</span>
          <span class="pill pill-late">{_fmt(open_late)}\u202fretard</span>
        </div>
      </div>""")

    cards_html = "\n".join(cards_html_parts)

    # ── Dropdown options ────────────────────────────────────────────────────
    options_html = "\n".join(
        f'    <option value="{m["filename"]}">{m["display_name"]}</option>'
        for m in fiches_meta
    )

    # ── JS data ─────────────────────────────────────────────────────────────
    fiches_js = json.dumps(fiches_meta, ensure_ascii=False)

    index_file = f"INDEX_REPORTING_S{week_num:02d}_{year}.html"
    first_file = fiches_meta[0]["filename"] if fiches_meta else ""

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Viewer — Bilan Visa P17&amp;CO T2 — S{week_num:02d}\u202f{year}</title>
<style>
/* ── Reset & base ──────────────────────────────────────────────────── */
*{{box-sizing:border-box;margin:0;padding:0}}
body{{
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
  background:#f5f4f0;color:#1a1a1a;height:100vh;
  display:flex;flex-direction:column;overflow:hidden
}}

/* ── Top bar ────────────────────────────────────────────────────────── */
.topbar{{
  display:flex;align-items:center;gap:10px;padding:0 16px;
  background:#fff;border-bottom:1.5px solid rgba(0,0,0,0.10);
  height:46px;flex-shrink:0;position:sticky;top:0;z-index:200
}}
.topbar-logo{{
  font-size:13px;font-weight:700;color:#185FA5;letter-spacing:-.2px;
  white-space:nowrap;flex-shrink:0
}}
.topbar-badge{{
  font-size:11px;font-weight:600;padding:2px 8px;border-radius:99px;
  background:#E6F1FB;color:#0C447C;white-space:nowrap;flex-shrink:0
}}
.topbar-total{{
  font-size:11px;color:#6b6b6b;white-space:nowrap;flex-shrink:0
}}
.topbar-total strong{{color:#185FA5;font-weight:600}}
.topbar-sep{{width:1px;height:20px;background:rgba(0,0,0,0.12);flex-shrink:0}}
.topbar-spacer{{flex:1}}
.topbar-sel{{
  font-size:12px;padding:4px 8px;border:1px solid rgba(0,0,0,0.18);
  border-radius:6px;background:#fff;max-width:320px;cursor:pointer;
  flex-shrink:1;min-width:0
}}
.btn{{
  font-size:12px;font-weight:500;padding:5px 12px;border-radius:6px;
  border:none;cursor:pointer;white-space:nowrap;flex-shrink:0;
  transition:background .15s
}}
.btn-home{{background:#f5f4f0;color:#185FA5;border:1px solid rgba(0,0,0,0.18);display:none}}
.btn-home:hover{{background:#e8e7e3}}
.btn-index{{background:#f5f4f0;color:#185FA5;border:1px solid rgba(0,0,0,0.18)}}
.btn-index:hover{{background:#e8e7e3}}
.btn-print{{background:#185FA5;color:#fff}}
.btn-print:hover{{background:#0C447C}}

/* ── Landing (cards) ────────────────────────────────────────────────── */
#landing{{
  flex:1;overflow-y:auto;padding:20px 24px
}}
.cards-header{{
  font-size:11px;font-weight:600;color:#6b6b6b;text-transform:uppercase;
  letter-spacing:.06em;margin-bottom:14px
}}
.cards-grid{{
  display:grid;
  grid-template-columns:repeat(auto-fill,minmax(240px,1fr));
  gap:14px
}}
.card{{
  background:#fff;border-radius:10px;padding:16px;
  border:1px solid rgba(0,0,0,0.09);
  box-shadow:0 1px 4px rgba(0,0,0,0.06);
  cursor:pointer;transition:box-shadow .15s,transform .15s;
  display:flex;flex-direction:column;gap:6px
}}
.card:hover{{
  box-shadow:0 4px 16px rgba(24,95,165,0.14);
  transform:translateY(-2px)
}}
.card-role{{
  font-size:10px;font-weight:600;color:#6b6b6b;
  text-transform:uppercase;letter-spacing:.06em
}}
.card-name{{
  font-size:13px;font-weight:700;color:#1a1a1a;
  line-height:1.3;min-height:34px
}}
.card-total{{
  font-size:26px;font-weight:700;color:#185FA5;
  line-height:1;margin-top:4px
}}
.card-total-lbl{{
  font-size:12px;font-weight:400;color:#6b6b6b;margin-left:2px
}}
.card-open-row{{
  display:flex;align-items:baseline;gap:4px;margin-top:2px
}}
.card-open-lbl{{font-size:11px;color:#6b6b6b;flex:1}}
.card-open-n{{font-size:13px;font-weight:600;color:#0C447C}}
.card-open-pct{{font-size:11px;color:#6b6b6b}}
.card-bar-track{{
  height:5px;background:#f0efea;border-radius:99px;overflow:hidden;
  display:flex;gap:1px;margin-top:1px
}}
.card-bar-ok{{height:100%;background:#5DCAA5;border-radius:99px 0 0 99px;flex-shrink:0}}
.card-bar-late{{height:100%;background:#F09595;border-radius:0 99px 99px 0;flex-shrink:0}}
.card-footer{{
  display:flex;align-items:center;gap:6px;margin-top:2px
}}
.health{{font-size:14px;flex-shrink:0}}
.pill{{
  font-size:10px;font-weight:600;padding:2px 7px;
  border-radius:99px;white-space:nowrap
}}
.pill-ok{{background:#E1F5EE;color:#085041}}
.pill-late{{background:#FCEBEB;color:#791F1F}}

/* ── iframe view ────────────────────────────────────────────────────── */
#frame-wrap{{
  flex:1;display:none;flex-direction:column;overflow:hidden
}}
#frame{{
  flex:1;width:100%;border:none;background:#fff
}}

/* ── Print ──────────────────────────────────────────────────────────── */
#print-container{{display:none}}

@media print {{
  body{{overflow:visible;height:auto;display:block}}
  .topbar{{display:none}}
  #landing{{display:none !important}}
  #frame-wrap{{display:none !important}}
  #print-container{{display:block}}
  .print-page{{
    page-break-after:always;
    page-break-inside:avoid;
    break-after:page
  }}
  .print-page:last-child{{page-break-after:avoid;break-after:avoid}}
}}

@page{{size:A3 portrait;margin:10mm}}
</style>
</head>
<body>

<!-- ── Top bar ──────────────────────────────────────────────────────── -->
<div class="topbar">
  <span class="topbar-logo">P17&amp;CO T2 — BILAN VISA</span>
  <span class="topbar-badge">S{week_num:02d}&thinsp;{year}</span>
  <span class="topbar-total"><strong>{_fmt(grand_total)}</strong> docs &mdash; <strong>{_fmt(grand_open)}</strong> en attente</span>
  <div class="topbar-sep"></div>
  <div class="topbar-spacer"></div>
  <select class="topbar-sel" id="sel" onchange="loadFiche(this.value)">
    <option value="">— Choisir une fiche —</option>
{options_html}
  </select>
  <button class="btn btn-home" id="btn-home" onclick="showLanding()">&#8592; Fiches</button>
  <button class="btn btn-index" onclick="loadFiche('{index_file}')">Index</button>
  <button class="btn btn-print" id="btn-print" onclick="printAll()">&#128424; Imprimer / PDF (A3)</button>
</div>

<!-- ── Landing page ─────────────────────────────────────────────────── -->
<div id="landing">
  <div class="cards-header">14 consultants — Semaine {week_num:02d} {year}</div>
  <div class="cards-grid">
{cards_html}
  </div>
</div>

<!-- ── Iframe view ──────────────────────────────────────────────────── -->
<div id="frame-wrap">
  <iframe id="frame" src="" title="Fiche consultant"></iframe>
</div>

<!-- ── Print container ──────────────────────────────────────────────── -->
<div id="print-container"></div>

<script>
var fiches = {fiches_js};

/* ── Navigation ─────────────────────────────────────────────────────── */
function loadFiche(url) {{
  if (!url) return;
  document.getElementById('frame').src = url;
  document.getElementById('landing').style.display   = 'none';
  document.getElementById('frame-wrap').style.display = 'flex';
  document.getElementById('btn-home').style.display  = 'inline-block';
  // Sync dropdown
  var sel = document.getElementById('sel');
  var found = false;
  for (var i = 0; i < sel.options.length; i++) {{
    if (sel.options[i].value === url) {{
      sel.selectedIndex = i;
      found = true;
      break;
    }}
  }}
  if (!found) sel.selectedIndex = 0;
}}

function showLanding() {{
  document.getElementById('frame').src = '';
  document.getElementById('landing').style.display   = '';
  document.getElementById('frame-wrap').style.display = 'none';
  document.getElementById('btn-home').style.display  = 'none';
  document.getElementById('sel').selectedIndex = 0;
}}

/* ── Print all 14 fiches (A3) ───────────────────────────────────────── */
async function printAll() {{
  var btn = document.getElementById('btn-print');
  btn.textContent = '⏳ Chargement...';
  btn.disabled = true;

  var container = document.getElementById('print-container');
  container.innerHTML = '';

  for (var i = 0; i < fiches.length; i++) {{
    try {{
      var resp = await fetch(fiches[i].filename);
      if (!resp.ok) throw new Error('HTTP ' + resp.status);
      var html = await resp.text();

      // Extract <style> blocks
      var styleBlocks = [];
      var reStyle = /<style[^>]*>([\s\S]*?)<\/style>/gi;
      var sm;
      while ((sm = reStyle.exec(html)) !== null) {{
        styleBlocks.push(sm[1]);
      }}

      // Extract <body> content
      var bodyMatch = html.match(/<body[^>]*>([\s\S]*?)<\/body>/i);
      var bodyContent = bodyMatch ? bodyMatch[1] : html;

      // Build scoped page div
      var page = document.createElement('div');
      page.className = 'print-page';

      // Inject styles scoped inside a shadow-like wrapper
      if (styleBlocks.length) {{
        var styleEl = document.createElement('style');
        styleEl.textContent = styleBlocks.join('\n');
        page.appendChild(styleEl);
      }}

      // Inject body content
      var bodyEl = document.createElement('div');
      bodyEl.innerHTML = bodyContent;

      // Remove script tags (Chart.js canvases are already rasterized)
      bodyEl.querySelectorAll('script').forEach(function(s) {{ s.remove(); }});
      page.appendChild(bodyEl);

      container.appendChild(page);
    }} catch(e) {{
      console.error('printAll: error loading ' + fiches[i].filename, e);
    }}
  }}

  btn.textContent = '🖨\ufe0e Imprimer / PDF (A3)';
  btn.disabled = false;
  window.print();

  // Clean up after dialog closes (short delay)
  setTimeout(function() {{ container.innerHTML = ''; }}, 3000);
}}
</script>
</body>
</html>"""
