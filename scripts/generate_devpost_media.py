"""
Generate Devpost-optimized 3:2 ratio (1500x1000) PNG gallery assets for Meridian.

Outputs ready-to-upload PNGs (< 5 MB each) in `devpost-media/`:
  - 01_meridian_thumbnail_hero_3x2.png   (Primary Devpost Thumbnail / Best Logo hero)
  - 02_meridian_logo_identity_3x2.png    (Logo System & Symbolism Sheet / Best Logo)
  - 03_benchmark_equity_3x2.png          (20-Year Walk-Forward Equity & Drawdowns)
  - 04_regime_honesty_3x2.png            (Crisis Protection vs Bull Lag Scorecard)
  - 05_cost_breakeven_3x2.png            (0-100 bps Friction Sensitivity Breakeven)
  - 06_cscv_overfitting_audit_3x2.png    (Real Grid vs Zero-Alpha Overfit Trap PBO)
"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BRAND_DIR = PROJECT_ROOT / "brand"
OUT_DIR = PROJECT_ROOT / "devpost-media"
FIG_DIR = PROJECT_ROOT / "research" / "outputs"
EDGE_PATH = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


def _render_html_to_png(html: str, out_png: Path, width: int = 1500, height: int = 1000) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        html_path = Path(tmp) / "slide.html"
        profile_dir = Path(tmp) / "edge_profile"
        html_path.write_text(html, encoding="utf-8")
        cmd = [
            str(EDGE_PATH),
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            "--hide-scrollbars",
            f"--user-data-dir={profile_dir}",
            f"--window-size={width},{height}",
            f"--screenshot={out_png}",
            html_path.as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=25)


def _pad_chart_to_3x2(src_png: Path, dst_png: Path, caption: str, subcaption: str) -> None:
    canvas = Image.new("RGB", (1500, 1000), (247, 246, 242))
    img = Image.open(src_png).convert("RGB")
    max_w, max_h = 1420, 810
    scale = min(max_w / img.width, max_h / img.height)
    new_size = (int(img.width * scale), int(img.height * scale))
    img_resized = img.resize(new_size, Image.Resampling.LANCZOS)

    x_off = (1500 - new_size[0]) // 2
    y_off = 128 + (810 - new_size[1]) // 2
    canvas.paste(img_resized, (x_off, y_off))

    draw = ImageDraw.Draw(canvas)
    # Crisp editorial top accent bar
    draw.rectangle([0, 0, 1500, 8], fill=(13, 122, 95))
    try:
        font_title = ImageFont.truetype("georgiab.ttf", 34)
        font_sub = ImageFont.truetype("segoeui.ttf", 19)
        font_foot = ImageFont.truetype("seguisb.ttf", 15)
    except Exception:
        font_title = ImageFont.load_default()
        font_sub = ImageFont.load_default()
        font_foot = ImageFont.load_default()

    draw.text((48, 34), caption, fill=(15, 23, 42), font=font_title)
    draw.text((48, 82), subcaption, fill=(71, 85, 105), font=font_sub)
    draw.line([(48, 954), (1452, 954)], fill=(203, 213, 225), width=1)
    draw.text(
        (48, 964),
        "MERIDIAN · EVIDENCE-FIRST AI FINANCE WORKBENCH   |   2007–2026 REAL + CRSP DATA   |   ZERO LOOK-AHEAD VERIFIED   |   EDUCATIONAL DEMO",
        fill=(100, 116, 139),
        font=font_foot,
    )
    canvas.save(dst_png, format="PNG", optimize=True)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    logo_dark_svg = (BRAND_DIR / "meridian-logo.svg").read_text(encoding="utf-8")
    logo_light_svg = (BRAND_DIR / "meridian-logo-light.svg").read_text(encoding="utf-8")

    # 1. Primary 3:2 Hero Thumbnail (1500x1000)
    hero_html = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1500px; height: 1000px; overflow: hidden;
    background: radial-gradient(circle at 82% 24%, rgba(16,185,129,0.18), transparent 46%),
                radial-gradient(circle at 18% 84%, rgba(245,158,11,0.12), transparent 42%),
                linear-gradient(135deg, #090E1A 0%, #0F172A 55%, #0D1F22 100%);
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    color: #F8FAFC;
    position: relative;
  }}
  .grid {{
    position: absolute; inset: 0;
    background-image: linear-gradient(to right, rgba(148,163,184,0.07) 1px, transparent 1px),
                      linear-gradient(to bottom, rgba(148,163,184,0.07) 1px, transparent 1px);
    background-size: 75px 75px;
  }}
  .wrap {{
    position: relative; z-index: 2; padding: 84px 96px; height: 100%;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  .top {{ display: flex; align-items: center; justify-content: space-between; }}
  .badge {{
    display: inline-flex; align-items: center; gap: 10px;
    padding: 10px 20px; border-radius: 999px;
    background: rgba(16,185,129,0.12); border: 1px solid rgba(52,211,153,0.4);
    color: #A7F3D0; font-size: 16px; font-weight: 600; letter-spacing: 0.08em;
    text-transform: uppercase;
  }}
  .dot {{ width: 9px; height: 9px; border-radius: 50%; background: #34D399; }}
  .brand-row {{ display: flex; align-items: center; gap: 44px; margin-top: 24px; }}
  .emblem svg {{ width: 210px; height: 210px; filter: drop-shadow(0 24px 48px rgba(0,0,0,0.45)); }}
  .wordmark h1 {{
    font-family: Georgia, 'Times New Roman', serif;
    font-size: 104px; font-weight: 700; letter-spacing: 0.14em; line-height: 1;
    color: #FFFFFF;
  }}
  .wordmark .sub {{
    margin-top: 16px; font-size: 24px; font-weight: 600;
    letter-spacing: 0.24em; color: #34D399; text-transform: uppercase;
  }}
  .pitch {{
    margin-top: 38px; max-width: 1180px; font-size: 35px; line-height: 1.42; color: #E2E8F0;
  }}
  .pitch strong {{ color: #F59E0B; font-weight: 600; }}
  .kpis {{
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 22px; margin-top: 44px;
  }}
  .kpi {{
    background: rgba(15, 23, 42, 0.72); border: 1px solid rgba(148,163,184,0.22);
    border-radius: 18px; padding: 24px 26px;
  }}
  .kpi-lbl {{ font-size: 13px; letter-spacing: 0.12em; text-transform: uppercase; color: #94A3B8; font-weight: 600; }}
  .kpi-val {{ margin-top: 10px; font-family: Consolas, monospace; font-size: 38px; font-weight: 700; color: #34D399; }}
  .kpi-val.amber {{ color: #FBBF24; }}
  .kpi-val.blue {{ color: #60A5FA; }}
  .kpi-sub {{ margin-top: 8px; font-size: 15px; color: #CBD5E1; line-height: 1.35; }}
  .foot {{
    display: flex; justify-content: space-between; align-items: center;
    padding-top: 22px; border-top: 1px solid rgba(148,163,184,0.2);
    font-size: 16px; color: #94A3B8; letter-spacing: 0.04em;
  }}
</style></head>
<body>
  <div class="grid"></div>
  <div class="wrap">
    <div>
      <div class="top">
        <div class="badge"><span class="dot"></span> AI in Finance: Investing &amp; Financial Decisions</div>
        <div style="font-family: Consolas, monospace; font-size: 16px; color: #94A3B8;">ZERO LOOK-AHEAD VERIFIED · SHA-256 REPRODUCIBLE</div>
      </div>
      <div class="brand-row">
        <div class="emblem">{logo_dark_svg}</div>
        <div class="wordmark">
          <h1>MERIDIAN</h1>
          <div class="sub">Evidence-First AI Finance Lab</div>
        </div>
      </div>
      <p class="pitch">
        Test investing &amp; personal finance ideas across portfolios, causal market regimes, risk shocks, and financial access — then inspect the <strong>statistical proof and exact failure modes</strong>.
      </p>
    </div>
    <div>
      <div class="kpis">
        <div class="kpi">
          <div class="kpi-lbl">Tail Drawdown Cut</div>
          <div class="kpi-val">-49%</div>
          <div class="kpi-sub">HMM-HRP -16.6% vs 60/40 -32.5% (2007–2026)</div>
        </div>
        <div class="kpi">
          <div class="kpi-lbl">Conformal Coverage</div>
          <div class="kpi-val blue">79.7%</div>
          <div class="kpi-sub">Actual vs 80% target across 2,070 OOS forecasts</div>
        </div>
        <div class="kpi">
          <div class="kpi-lbl">Overfit Trap Caught</div>
          <div class="kpi-val amber">77.4% PBO</div>
          <div class="kpi-sub">CSCV exposes 0-alpha noise mirage live</div>
        </div>
        <div class="kpi">
          <div class="kpi-lbl">Cost Breakeven</div>
          <div class="kpi-val amber">~12 bps</div>
          <div class="kpi-sub">Honest proof of where passive 60/40 wins</div>
        </div>
      </div>
      <div class="foot">
        <span>Causal Forward HMM · Split Conformal Black-Litterman · DSR &amp; CSCV PBO · Fama-French 5F HAC · Personal Decision Studio</span>
        <span>Educational Demo · MIT Open Source</span>
      </div>
    </div>
  </div>
</body></html>"""
    _render_html_to_png(hero_html, OUT_DIR / "01_meridian_thumbnail_hero_3x2.png")

    # 2. Dedicated Logo & Brand System Sheet (1500x1000) — Built for "Best Logo" Award
    brand_html = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1500px; height: 1000px; overflow: hidden;
    background: #F7F6F2; color: #0F172A;
    font-family: 'Segoe UI', system-ui, sans-serif;
    padding: 58px 72px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  .eyebrow {{ font-size: 14px; font-weight: 700; letter-spacing: 0.2em; text-transform: uppercase; color: #0D7A5F; }}
  h1 {{ font-family: Georgia, serif; font-size: 46px; margin-top: 8px; color: #0F172A; }}
  .subtitle {{ font-size: 19px; color: #475569; margin-top: 8px; max-width: 1050px; }}
  .main-grid {{ display: grid; grid-template-columns: 1.15fr 1fr; gap: 36px; margin-top: 32px; flex: 1; }}
  .panel {{ background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 22px; padding: 34px; display: flex; flex-direction: column; justify-content: space-between; }}
  .panel.dark {{ background: #0B101B; border-color: #1E293B; color: #F8FAFC; }}
  .marks-row {{ display: flex; align-items: center; justify-content: space-around; gap: 24px; padding: 18px 0; }}
  .mark-box {{ text-align: center; }}
  .mark-box svg {{ width: 196px; height: 196px; }}
  .mark-cap {{ margin-top: 14px; font-size: 14px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: #64748B; }}
  .panel.dark .mark-cap {{ color: #94A3B8; }}
  .anatomy {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 16px; }}
  .note {{ background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 14px; padding: 16px 18px; }}
  .note-t {{ font-size: 14px; font-weight: 700; color: #0F172A; }}
  .note-d {{ font-size: 13.5px; color: #475569; margin-top: 5px; line-height: 1.45; }}
  .swatches {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-top: 22px; }}
  .sw {{ border-radius: 14px; padding: 16px; color: #FFF; font-family: Consolas, monospace; font-size: 13px; }}
  .sw span {{ display: block; font-family: 'Segoe UI', sans-serif; font-weight: 700; font-size: 13px; margin-bottom: 4px; }}
  .wordlock {{
    display: flex; align-items: center; gap: 28px;
    padding: 26px 32px; border-radius: 18px; background: #131B2E; border: 1px solid #1E293B;
  }}
  .wordlock svg {{ width: 88px; height: 88px; }}
  .wl-title {{ font-family: Georgia, serif; font-size: 50px; font-weight: 700; letter-spacing: 0.14em; color: #FFFFFF; }}
  .wl-sub {{ font-size: 14px; letter-spacing: 0.25em; color: #34D399; font-weight: 600; margin-top: 4px; }}
  .foot {{ display: flex; justify-content: space-between; font-size: 14px; color: #64748B; padding-top: 18px; border-top: 1px solid #E2E8F0; }}
</style></head>
<body>
  <div>
    <div class="eyebrow">Visual Brand Identity &amp; Geometric Logo System</div>
    <h1>Meridian — Precision Measurement &amp; Epistemic Humility</h1>
    <p class="subtitle">An original architectural emblem fusing a calibrated compass meridian (reference baselines), geometric "M" trajectory, and translucent Split Conformal confidence bands.</p>
  </div>

  <div class="main-grid">
    <div class="panel">
      <div>
        <div class="eyebrow" style="color:#475569;">Dual-Surface Emblem Variants</div>
        <div class="marks-row">
          <div class="mark-box">{logo_dark_svg}<div class="mark-cap">Primary Obsidian Mark</div></div>
          <div class="mark-box">{logo_light_svg}<div class="mark-cap">Editorial Paper Mark</div></div>
        </div>
      </div>
      <div class="anatomy">
        <div class="note">
          <div class="note-t">1. Calibrated Compass Ring</div>
          <div class="note-d">Dashed coordinate ticks anchor strategies to empirical baselines (60/40 &amp; 1/N).</div>
        </div>
        <div class="note">
          <div class="note-t">2. Geometric &ldquo;M&rdquo; Trajectory</div>
          <div class="note-d">Emerald gradient monogram evoking multi-regime risk-managed compounding.</div>
        </div>
        <div class="note">
          <div class="note-t">3. Conformal Uncertainty Arc</div>
          <div class="note-d">Translucent band + amber arc encode Split Conformal &amp; bootstrap confidence intervals.</div>
        </div>
        <div class="note">
          <div class="note-t">4. Meridian Axis &amp; Fulcrum</div>
          <div class="note-d">North diamond + fulcrum balance precision clarity from 16px favicon to hero banner.</div>
        </div>
      </div>
    </div>

    <div class="panel dark">
      <div>
        <div class="eyebrow" style="color:#34D399;">Horizontal Lockup &amp; Typography</div>
        <div class="wordlock" style="margin-top: 22px;">
          {logo_dark_svg}
          <div>
            <div class="wl-title">MERIDIAN</div>
            <div class="wl-sub">EVIDENCE-FIRST AI FINANCE LAB</div>
          </div>
        </div>

        <div style="margin-top: 28px; display: grid; grid-template-columns: 1fr 1fr; gap: 18px;">
          <div style="background:#131B2E; border:1px solid #1E293B; border-radius:14px; padding:18px;">
            <div style="font-size:12px; color:#94A3B8; text-transform:uppercase; letter-spacing:0.12em;">Editorial Serif</div>
            <div style="font-family:Georgia,serif; font-size:28px; margin-top:6px; color:#F8FAFC;">Newsreader</div>
            <div style="font-size:13px; color:#94A3B8; margin-top:4px;">Calm institutional authority for headlines.</div>
          </div>
          <div style="background:#131B2E; border:1px solid #1E293B; border-radius:14px; padding:18px;">
            <div style="font-size:12px; color:#94A3B8; text-transform:uppercase; letter-spacing:0.12em;">Tabular Numerals</div>
            <div style="font-family:Consolas,monospace; font-size:26px; margin-top:6px; color:#34D399;">0.58 · -16.6%</div>
            <div style="font-size:13px; color:#94A3B8; margin-top:4px;">JetBrains Mono for vertical decimal alignment.</div>
          </div>
        </div>
      </div>

      <div>
        <div class="eyebrow" style="color:#94A3B8;">Accessible WCAG AA+ Color System</div>
        <div class="swatches">
          <div class="sw" style="background:#0D7A5F;"><span>Evidence</span>#0D7A5F</div>
          <div class="sw" style="background:#D97706;"><span>Caution</span>#D97706</div>
          <div class="sw" style="background:#B91C1C;"><span>Tail Risk</span>#B91C1C</div>
          <div class="sw" style="background:#1D4ED8;"><span>Baseline</span>#1D4ED8</div>
        </div>
      </div>
    </div>
  </div>

  <div class="foot">
    <span>Original Vector Brand Assets in brand/ (meridian-logo.svg · meridian-logo-light.svg · meridian-wordmark.svg · favicon.svg · social-card.svg)</span>
    <span>Meridian Design System v1.0</span>
  </div>
</body></html>"""
    _render_html_to_png(brand_html, OUT_DIR / "02_meridian_logo_identity_3x2.png")

    # 3-6. Pad our 4 verified publication benchmark charts cleanly into 3:2 1500x1000 Devpost gallery frames
    chart_specs = [
        (
            "fig1_equity_and_drawdowns.png",
            "03_benchmark_equity_3x2.png",
            "Walk-Forward Multi-Asset Arena (2007–2026)",
            "Net of 15 bps friction & T+1 lag · Red bands mark strictly causal Forward-Filtered HMM Crisis states.",
        ),
        (
            "fig2_regime_scorecard.png",
            "04_regime_honesty_3x2.png",
            "Regime Honesty Map: Crisis Shielding vs. Bull-Market Lag",
            "Transparently compares 2008, 2011, 2018, 2020, and 2022 crash protection against 2023–2026 60/40 outperformance.",
        ),
        (
            "fig3_cost_sensitivity.png",
            "05_cost_breakeven_3x2.png",
            "Transaction-Cost Breakeven Discovery (~12 bps Threshold)",
            "Active regime rotation leads below 10 bps, ties near 15 bps, and trails low-turnover 60/40 above 25 bps.",
        ),
        (
            "fig4_cscv_overfitting_audit.png",
            "06_cscv_overfitting_audit_3x2.png",
            "CSCV Probability of Backtest Overfitting Audit (924 Splits)",
            "Real 18-config portfolio grid (35.6% PBO) vs. 36-rule Zero-Alpha Synthetic Overfitting Trap (77.4% PBO caught red-handed).",
        ),
    ]
    for src, dst, cap, sub in chart_specs:
        _pad_chart_to_3x2(FIG_DIR / src, OUT_DIR / dst, cap, sub)

    print(f"Generated 6 Devpost 3:2 PNG gallery assets in {OUT_DIR}:")
    for p in sorted(OUT_DIR.glob("*.png")):
        print(f"  {p.name:40s} {p.stat().st_size / 1024:6.1f} KB")


if __name__ == "__main__":
    main()
