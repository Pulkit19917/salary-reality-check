from datetime import date
import pandas as pd
import requests
import streamlit as st

st.set_page_config(
    page_title="Salary Reality Check | Data & Dollars",
    page_icon="💹",
    layout="centered",
    initial_sidebar_state="collapsed",
)

API_BASE = "https://api.frankfurter.dev/v1"
TIMEOUT_SECONDS = 15

# 2026 US Annual Average Base-Pay Hike (%) by Industry (Payscale / Mercer / WorldatWork benchmarks)
US_INDUSTRY_BASE_HIKE = {
    "Information Technology & Software": 3.6,
    "Logistics, Supply Chain & Port Operations": 3.9,
    "Banking, Finance & Insurance": 3.4,
    "Manufacturing & Heavy Engineering": 3.4,
    "Healthcare & Pharmaceuticals": 3.3,
    "Consulting, Media & Marketing": 3.9,
    "Other": 3.4,
}

# Industry -> {Designation: role_adjustment_pct}
INDUSTRY_ROLES = {
    "Information Technology & Software": {
        "Software Engineer / Developer": 0.1,
        "Senior Software Engineer": 0.2,
        "Data Analyst / BI Analyst": 0.0,
        "Data Scientist / ML Engineer": 0.3,
        "Product Manager": 0.2,
        "DevOps / Cloud Engineer": 0.2,
        "QA / Test Engineer": -0.1,
        "Engineering Manager / Tech Lead": 0.3,
        "Other": 0.0,
    },
    "Logistics, Supply Chain & Port Operations": {
        "Operations Executive / Coordinator": -0.1,
        "Site / Yard Manager": 0.1,
        "Fleet / Equipment Manager": 0.1,
        "Logistics & Dispatch Manager": 0.1,
        "Supply Chain Analyst": 0.0,
        "Safety & Compliance Officer": 0.0,
        "General Manager - Operations": 0.2,
        "Other": 0.0,
    },
    "Banking, Finance & Insurance": {
        "Financial Analyst": 0.0,
        "Accountant / Senior Accountant": -0.1,
        "Chartered Accountant (CA) / CPA": 0.1,
        "Relationship Manager": 0.0,
        "Risk & Compliance Analyst": 0.1,
        "Investment Banker / Associate": 0.3,
        "Branch / Portfolio Manager": 0.2,
        "Other": 0.0,
    },
    "Manufacturing & Heavy Engineering": {
        "Production Engineer": 0.0,
        "Maintenance Engineer": 0.0,
        "Quality Control / Assurance Engineer": -0.1,
        "Plant Manager": 0.2,
        "Project Engineer / Manager": 0.1,
        "Procurement Specialist": 0.0,
        "Other": 0.0,
    },
    "Healthcare & Pharmaceuticals": {
        "Medical Representative": -0.1,
        "Pharmacist": 0.0,
        "Clinical Research Associate": 0.2,
        "Doctor / Specialist": 0.3,
        "Healthcare Administrator": 0.1,
        "R&D Scientist": 0.3,
        "Other": 0.0,
    },
    "Consulting, Media & Marketing": {
        "Management Consultant": 0.2,
        "Business Analyst": 0.0,
        "Digital Marketing Specialist": -0.1,
        "Content / Brand Manager": 0.0,
        "Sales Executive / Account Manager": 0.0,
        "HR / Talent Acquisition Specialist": -0.1,
        "Other": 0.0,
    },
    "Other": {
        "Executive / Associate": -0.1,
        "Senior Executive / Specialist": 0.0,
        "Assistant Manager": 0.0,
        "Manager": 0.1,
        "Senior Manager": 0.2,
        "Director / VP": 0.3,
        "Other": 0.0,
    },
}


def get_us_benchmark_hike(industry: str, designation: str) -> float:
    """Return estimated US annual average salary hike (%) for industry + designation."""
    base = US_INDUSTRY_BASE_HIKE.get(industry, 3.4)
    adj = INDUSTRY_ROLES.get(industry, {}).get(designation, 0.0)
    return round(base + adj, 2)


def flag_svg(country: str, width: int = 22, height: int = 15) -> str:
    """Inline SVG flags so desktop browsers never render regional indicator letters."""
    if country == "IN":
        return (
            f'<svg width="{width}" height="{height}" viewBox="0 0 3 2" '
            'style="display:block;border-radius:2px;flex-shrink:0;">'
            '<rect width="3" height="0.67" y="0" fill="#FF9933"/>'
            '<rect width="3" height="0.67" y="0.67" fill="#FFFFFF"/>'
            '<rect width="3" height="0.66" y="1.33" fill="#138808"/>'
            '<circle cx="1.5" cy="1" r="0.24" fill="none" stroke="#000080" stroke-width="0.08"/>'
            "</svg>"
        )
    return (
        f'<svg width="{width}" height="{height}" viewBox="0 0 20 14" '
        'style="display:block;border-radius:2px;flex-shrink:0;">'
        '<rect width="20" height="14" fill="#B22234"/>'
        '<path d="M0,1.54H20M0,4.62H20M0,7.69H20M0,10.77H20M0,13.85H20" stroke="#FFFFFF" stroke-width="1.08"/>'
        '<rect width="8.5" height="7.5" fill="#3C3B6E"/>'
        "</svg>"
    )


@st.cache_data(ttl=3600, show_spinner=False)
def get_usd_inr_rate(rate_date: date | None = None):
    """Return (INR per USD, effective date) from Frankfurter."""
    endpoint = (
        f"{API_BASE}/latest"
        if rate_date is None
        else f"{API_BASE}/{rate_date.isoformat()}"
    )
    response = requests.get(
        endpoint,
        params={"base": "USD", "symbols": "INR"},
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    payload = response.json()
    rate = payload.get("rates", {}).get("INR")
    effective_date = payload.get("date")
    if rate is None or effective_date is None:
        raise ValueError("The exchange-rate provider did not return a USD/INR rate.")
    return float(rate), date.fromisoformat(effective_date)


def money(value: float, currency: str) -> str:
    return f"₹{value:,.2f}" if currency == "INR" else f"${value:,.2f}"


def verdict_sentence(inr_pct: float, usd_pct: float) -> str:
    """One plain line that says what the hike is really worth in USD terms."""
    inr, usd = round(inr_pct, 1), round(usd_pct, 1)

    def moved(v):
        return "did not change" if v == 0 else f"{'rose' if v > 0 else 'fell'} {abs(v):.1f}%"

    if inr > 0 and usd < 0:
        return f"Your salary {moved(inr)} in rupees, but {moved(usd)} in dollars."
    if inr > 0 and 0 < usd < inr:
        return f"Your {inr:.1f}% hike in rupees is only {usd:.1f}% in dollars."
    return f"Your salary {moved(inr)} in rupees and {moved(usd)} in dollars."


def comparison_cards_html(res: dict) -> str:
    """Animated reveal: the INR hike looks big first, then the USD-terms figure takes over."""
    inr_pct, usd_pct = round(res["inr_hike_pct"], 2), round(res["usd_change_pct"], 2)

    # Today's salary converted back at the old rate: its worth in USD terms, shown in rupees
    adjusted_inr = res["current_usd"] * res["historical_rate"]
    difference = adjusted_inr - res["current_salary"]
    arrow = "↓" if difference < -0.5 else ("↑" if difference > 0.5 else "=")
    note = (
        f'<div class="note">({arrow} Your {money(res["current_salary"], "INR")} is worth '
        f'<b>{money(adjusted_inr, "INR")}</b> at the old dollar rate)</div>'
    )

    def card(pct, other, flag, title, sub, meta, banner, extra=""):
        role = "looks" if banner == "in" else "real"
        tag = "LOOKS LIKE" if banner == "in" else "IN USD TERMS"
        color = "#34d399" if pct > 0 else ("#f87171" if pct < 0 else "#60a5fa")
        width = max(abs(pct), 0.01) / max(abs(inr_pct), abs(usd_pct), 0.01) * 100
        return f"""
        <div class="card {role}">
          <div class="banner {banner}">{flag_svg(flag, 24, 16)}<span>{title}</span></div>
          <div class="body">
            <div class="badge-row"><span class="badge">{tag}</span></div>
            <div class="value" style="color:{color}" data-target="{pct}">{pct:+.2f}%</div>
            <div class="track"><div class="fill" style="--w:{width:.1f}%;background:{color}"></div></div>
            <div class="sub">{sub}</div>
            <div class="meta">{meta}</div>
            {extra}
          </div>
        </div>"""

    cards = card(
        inr_pct, usd_pct, "IN", "INR Salary Hike",
        f'{res["inr_diff"]:+,.0f} ₹ / month',
        f'{money(res["previous_salary"], "INR")} → {money(res["current_salary"], "INR")}',
        "in",
    ) + card(
        usd_pct, inr_pct, "US", "USD Hike",
        f'{res["usd_diff"]:+,.2f} $ / month',
        f'{money(res["previous_usd"], "USD")} → {money(res["current_usd"], "USD")}',
        "us", note,
    )

    return """
    <style>
      * { box-sizing:border-box; margin:0; padding:0; font-family:'Source Sans Pro',system-ui,sans-serif; }
      body { background:transparent; }
      .row { display:flex; gap:14px; height:310px; padding:10px 6px; align-items:stretch; }
      .card { flex:1 1 0; min-width:0; background:linear-gradient(180deg,#0f172a,#111827);
              border:1.5px solid #334155; border-radius:18px; overflow:hidden; opacity:0;
              animation:rise .6s ease-out forwards; }
      .card + .card { animation-delay:.15s; }
      .card { transition:flex-grow .9s cubic-bezier(.2,.8,.2,1), opacity .6s, border-color .6s; }
      .row .looks { flex-grow:1.55; }
      .row .real { flex-grow:.8; }
      .row.go .looks { flex-grow:.8; }
      .row.go .real { flex-grow:1.55; border-color:#60a5fa; }
      .go .real .banner { box-shadow:inset 0 -2px #60a5fa; }
      .go .real { animation:rise .6s ease-out forwards, glow 2.4s 1s ease-in-out infinite; }
      .banner { display:flex; align-items:center; gap:9px; padding:11px 14px; font-size:12px;
                font-weight:800; letter-spacing:1px; text-transform:uppercase; color:#f1f5f9; }
      .banner.in { background:linear-gradient(90deg,rgba(255,153,51,.3),#1e293b,rgba(19,136,8,.3)); }
      .banner.us { background:linear-gradient(90deg,rgba(60,59,110,.6),#1e293b,rgba(178,34,52,.35)); }
      .body { padding:10px 18px; }
      .badge-row { height:24px; }
      .badge { display:inline-block; background:#1d4ed8; color:#fff; font-size:10.5px; font-weight:800;
               padding:3px 10px; border-radius:99px; letter-spacing:1px; white-space:nowrap;
               animation:pop .5s .5s cubic-bezier(.3,1.8,.5,1) both; }
      .looks .badge { background:#475569; }
      .value { height:92px; display:flex; align-items:center; font-weight:900; letter-spacing:-1.5px;
               white-space:nowrap; font-variant-numeric:tabular-nums;
               font-size:clamp(28px,7vw,46px); transition:font-size .8s cubic-bezier(.2,.8,.2,1); }
      .looks .value, .go .real .value { font-size:clamp(34px,11.5vw,78px); }
      .real .value, .go .looks .value { font-size:clamp(20px,4.6vw,30px); }
      .track { height:7px; background:#1e293b; border-radius:99px; overflow:hidden; margin-bottom:10px; }
      .fill { height:100%; width:0; border-radius:99px; animation:bar 1.2s .3s ease-out forwards; }
      .sub { color:#cbd5e1; font-size:14px; font-weight:600; }
      .meta { color:#94a3b8; font-size:11.5px; margin-top:4px; }
      .banner { height:46px; line-height:1.15; }
      @media (max-width:480px) {
        .row { gap:8px; padding:10px 4px; }
        .banner { font-size:9.5px; letter-spacing:.2px; padding:6px 8px; gap:6px; }
        .banner svg { width:16px; height:11px; }
        .body { padding:10px 10px; }
        .sub { font-size:12px; }
        .meta { font-size:10px; }
      }
      .note { color:#fbbf24; font-size:12px; line-height:1.35; margin-top:8px; opacity:0; }
      .go .note { animation:pop .5s .7s ease-out forwards; }
      @keyframes rise { from{opacity:0; transform:translateY(22px)} to{opacity:1; transform:none} }
      @keyframes glow { 0%,100%{box-shadow:0 0 0 rgba(96,165,250,0)} 50%{box-shadow:0 0 9px rgba(96,165,250,.75)} }
      @keyframes pop { from{opacity:0; transform:scale(.4)} to{opacity:1; transform:scale(1)} }
      @keyframes bar { to{width:var(--w)} }
    </style>
    <div class="row" id="row">""" + cards + """</div>
    <script>
      const fmt = v => (v >= 0 ? "+" : "") + v.toFixed(2) + "%";
      document.querySelectorAll(".value").forEach(el => {
        const target = parseFloat(el.dataset.target);
        let start = null;
        el.textContent = fmt(0);
        const step = t => {
          start = start || t;
          const p = Math.min((t - start) / 1300, 1);
          el.textContent = fmt(target * (1 - Math.pow(1 - p, 3)));
          if (p < 1) requestAnimationFrame(step);
        };
        requestAnimationFrame(step);
      });
      setTimeout(() => document.getElementById("row").classList.add("go"), 2400);
    </script>
    """


default_prev_date = date(
    date.today().year - 1, date.today().month, min(date.today().day, 28)
)
st.session_state.setdefault("calc_result", None)

st.markdown(
    """
    <style>
      .block-container {
        padding-top: 1.75rem;
        padding-bottom: 2.5rem;
        max-width: 820px;
      }
      .hero-card {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
        border: 1px solid #334155;
        border-radius: 16px;
        padding: 22px 26px;
        margin-bottom: 18px;
      }
      .hero-eyebrow {
        font-size: 11.5px;
        letter-spacing: 2.2px;
        font-weight: 700;
        color: #60a5fa;
        text-transform: uppercase;
      }
      .hero-title {
        margin: 5px 0 6px 0;
        font-size: 1.95rem;
        font-weight: 800;
        color: #f8fafc;
        line-height: 1.15;
      }
      .hero-subtitle {
        color: #94a3b8;
        font-size: 14.5px;
        margin: 0;
      }
      .section-label {
        font-size: 12.5px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1px;
        color: #64748b;
        margin-bottom: 10px;
      }
      .fx-strip {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 10px 14px;
        margin-bottom: 14px;
        font-size: 13px;
        color: #334155;
      }
      .big-card {
        background: linear-gradient(180deg, #0f172a 0%, #111827 100%);
        border: 1.5px solid #3b82f6;
        border-radius: 16px;
        overflow: hidden;
        box-shadow: 0 10px 26px rgba(0, 0, 0, 0.22);
        height: 100%;
      }
      .big-banner {
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 11px 20px;
        font-size: 12.5px;
        font-weight: 800;
        letter-spacing: 1.1px;
        text-transform: uppercase;
        border-bottom: 1px solid rgba(148, 163, 184, 0.2);
      }
      .banner-in {
        background: linear-gradient(90deg, rgba(255,153,51,0.24) 0%, rgba(30,41,59,0.92) 60%, rgba(19,136,8,0.24) 100%);
        color: #fef3c7;
      }
      .banner-us {
        background: linear-gradient(90deg, rgba(60,59,110,0.48) 0%, rgba(30,41,59,0.92) 60%, rgba(178,34,52,0.3) 100%);
        color: #dbeafe;
      }
      .big-body {
        padding: 20px 24px 22px 24px;
      }
      .big-value {
        display: flex;
        align-items: center;
        min-height: 62px;
        font-size: 46px;
        font-weight: 900;
        line-height: 1.05;
        letter-spacing: -1px;
      }
      .big-sub {
        font-size: 15px;
        color: #cbd5e1;
        margin-top: 10px;
        font-weight: 600;
      }
      .big-meta {
        font-size: 12px;
        color: #94a3b8;
        margin-top: 4px;
      }
      .mini-card {
        background: #0f172a;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 9px 12px;
        height: 100%;
        animation: miniIn .6s 1.8s ease-out both;
      }
      .mini-title {
        font-size: 10px;
        color: #94a3b8;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        margin-bottom: 4px;
      }
      .mini-value {
        font-size: 15px;
        font-weight: 800;
        line-height: 1.15;
      }
      .mini-sub {
        font-size: 10px;
        color: #94a3b8;
        margin-top: 3px;
      }
      @keyframes miniIn { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: none; } }
      .verdict { font-size: 1.3rem; font-weight: 800; line-height: 1.35; margin: 4px 0 8px 0; }
      .needed { background: #fffbeb; border: 1px solid #f59e0b; border-radius: 12px; padding: 14px 18px; color: #0f172a; margin-bottom: 4px; }
      .needed-title { font-size: 13px; font-weight: 700; }
      .needed-value { font-size: 22px; font-weight: 900; margin: 2px 0; }
      .needed-sub { font-size: 13px; color: #475569; }
      .analysis-box {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 16px 18px;
        margin-bottom: 14px;
        color: #0f172a;
        line-height: 1.6;
        font-size: 14.5px;
      }
      .bar-row {
        margin-bottom: 10px;
      }
      .bar-label {
        display: flex;
        justify-content: space-between;
        font-size: 12.5px;
        color: #334155;
        font-weight: 600;
        margin-bottom: 4px;
      }
      .bar-track {
        width: 100%;
        height: 9px;
        background: #e2e8f0;
        border-radius: 999px;
        overflow: hidden;
      }
      .bar-fill {
        height: 100%;
        border-radius: 999px;
      }
      .pos { color: #34d399; }
      .neg { color: #f87171; }
      .neu { color: #60a5fa; }
      .profile-pill {
        display: inline-block;
        background: #0f172a;
        border: 1px solid #334155;
        color: #e2e8f0;
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 12.5px;
        font-weight: 500;
        margin: 0 6px 8px 0;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- Hero Header ---
st.markdown(
    """
    <div class="hero-card">
      <div class="hero-eyebrow">Data & Dollars</div>
      <div class="hero-title">Salary Reality Check</div>
      <p class="hero-subtitle">
        Primary comparison: your INR appraisal hike vs. USD-equivalent growth — with secondary benchmarks below.
      </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- Step 1: Role & Industry ---
with st.container(border=True):
    st.markdown('<div class="section-label">1 · Your Profile & US Benchmark</div>', unsafe_allow_html=True)
    p_col1, p_col2 = st.columns(2)

    with p_col1:
        industry = st.selectbox(
            "Industry",
            options=list(INDUSTRY_ROLES.keys()),
            index=0,
            help="Updates available designations and the locked US annual benchmark.",
        )

    with p_col2:
        designation_option = st.selectbox(
            "Designation",
            options=list(INDUSTRY_ROLES[industry].keys()),
            index=0,
            help="Select your role or choose 'Other' to enter a custom title.",
        )

    custom_designation = ""
    if designation_option == "Other":
        custom_designation = st.text_input(
            "Custom designation",
            placeholder="e.g., Senior Operations Analyst",
        )

    final_designation = (
        custom_designation.strip()
        if designation_option == "Other" and custom_designation.strip()
        else designation_option
    )

    default_us_hike = get_us_benchmark_hike(industry, designation_option)
    st.caption(
        f"2026 US Benchmark Hike for {final_designation} in {industry}: "
        f"{default_us_hike:.2f}% / year"
    )

# --- Step 2: Salary Details Form ---
with st.form("salary_calculator", border=True):
    st.markdown('<div class="section-label">2 · Salary & Appraisal Details</div>', unsafe_allow_html=True)

    s_col1, s_col2 = st.columns(2)
    with s_col1:
        previous_salary = st.number_input(
            "Monthly salary before appraisal (₹)",
            min_value=1.0,
            value=50000.0,
            step=1000.0,
        )
    with s_col2:
        current_salary = st.number_input(
            "Current monthly salary after appraisal (₹)",
            min_value=1.0,
            value=55000.0,
            step=1000.0,
        )

    d_col1, d_col2 = st.columns(2)
    with d_col1:
        appraisal_date = st.date_input(
            "Previous appraisal effective date",
            value=default_prev_date,
            max_value=date.today(),
            help="Weekend/holiday dates resolve to the latest prior ECB reference rate.",
        )
    with d_col2:
        us_benchmark_pct = st.number_input(
            "US peer annual hike benchmark (%)",
            min_value=0.0,
            max_value=50.0,
            value=float(default_us_hike),
            step=0.1,
            format="%.2f",
            disabled=True,
            help="Locked to the selected Industry + Designation benchmark.",
        )

    submitted = st.form_submit_button(
        "Calculate Salary Reality Check →",
        type="primary",
        use_container_width=True,
    )

if submitted:
    if current_salary <= 0 or previous_salary <= 0:
        st.error("Please enter salary amounts greater than zero.")
    else:
        try:
            with st.spinner("Fetching historical and latest USD/INR rates..."):
                historical_rate, historical_rate_date = get_usd_inr_rate(appraisal_date)
                current_rate, current_rate_date = get_usd_inr_rate(None)

            inr_diff = current_salary - previous_salary
            inr_hike_pct = (inr_diff / previous_salary) * 100
            previous_usd = previous_salary / historical_rate
            current_usd = current_salary / current_rate
            usd_diff = current_usd - previous_usd
            usd_change_pct = (usd_diff / previous_usd) * 100

            fx_move_pct = ((current_rate - historical_rate) / historical_rate) * 100
            fx_drag_pct = usd_change_pct - inr_hike_pct

            days_elapsed = max((current_rate_date - historical_rate_date).days, 1)
            years_elapsed = days_elapsed / 365.25
            annualized_inr_hike_pct = (
                (((current_salary / previous_salary) ** (1 / years_elapsed)) - 1) * 100
            )
            annualized_usd_hike_pct = (
                (((current_usd / previous_usd) ** (1 / years_elapsed)) - 1) * 100
            )
            period_us_benchmark_pct = (
                ((1 + us_benchmark_pct / 100) ** years_elapsed) - 1
            ) * 100
            vs_us_annual_spread = annualized_usd_hike_pct - us_benchmark_pct
            us_peer_usd_equiv = previous_usd * (1 + period_us_benchmark_pct / 100)

            results_df = pd.DataFrame(
                {
                    "Metric": [
                        "Industry",
                        "Designation",
                        "Monthly Salary in INR",
                        "USD/INR Exchange Rate",
                        "Monthly Salary in USD",
                        "Total Period Growth (%)",
                        "Annualized Growth Rate (%/yr)",
                    ],
                    f"Before ({historical_rate_date:%d %b %Y})": [
                        industry,
                        final_designation,
                        money(previous_salary, "INR"),
                        f"₹{historical_rate:,.4f} / USD",
                        money(previous_usd, "USD"),
                        "—",
                        "—",
                    ],
                    f"Current ({current_rate_date:%d %b %Y})": [
                        industry,
                        final_designation,
                        money(current_salary, "INR"),
                        f"₹{current_rate:,.4f} / USD",
                        money(current_usd, "USD"),
                        f"{usd_change_pct:+.2f}% (INR: {inr_hike_pct:+.2f}%)",
                        f"{annualized_usd_hike_pct:+.2f}% / yr",
                    ],
                    f"US Peer ({final_designation})": [
                        industry,
                        final_designation,
                        "—",
                        "1.0000 USD",
                        money(us_peer_usd_equiv, "USD"),
                        f"{period_us_benchmark_pct:+.2f}% (pro-rated)",
                        f"{us_benchmark_pct:+.2f}% / yr",
                    ],
                }
            )

            st.session_state["calc_result"] = {
                "industry": industry,
                "designation": final_designation,
                "previous_salary": previous_salary,
                "current_salary": current_salary,
                "inr_diff": inr_diff,
                "inr_hike_pct": inr_hike_pct,
                "historical_rate": historical_rate,
                "historical_rate_date": historical_rate_date,
                "current_rate": current_rate,
                "current_rate_date": current_rate_date,
                "previous_usd": previous_usd,
                "current_usd": current_usd,
                "usd_diff": usd_diff,
                "usd_change_pct": usd_change_pct,
                "fx_move_pct": fx_move_pct,
                "fx_drag_pct": fx_drag_pct,
                "days_elapsed": days_elapsed,
                "years_elapsed": years_elapsed,
                "annualized_inr_hike_pct": annualized_inr_hike_pct,
                "annualized_usd_hike_pct": annualized_usd_hike_pct,
                "us_benchmark_pct": us_benchmark_pct,
                "period_us_benchmark_pct": period_us_benchmark_pct,
                "vs_us_annual_spread": vs_us_annual_spread,
                "us_peer_usd_equiv": us_peer_usd_equiv,
                "results_df": results_df,
            }
        except requests.exceptions.RequestException:
            st.error(
                "Couldn't retrieve exchange rates right now. Check your connection and try again."
            )
        except (ValueError, KeyError) as error:
            st.error(f"Unable to calculate using the exchange-rate data: {error}")

# --- Results Section ---
res = st.session_state.get("calc_result")
if res:
    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("Main Comparison: INR Hike vs. USD Hike")

    st.markdown(
        f"""
        <span class="profile-pill">🏢 {res["industry"]}</span>
        <span class="profile-pill">💼 {res["designation"]}</span>
        <span class="profile-pill">📅 {res["historical_rate_date"]:%d %b %Y} → {res["current_rate_date"]:%d %b %Y} ({res["years_elapsed"]:.2f} yrs)</span>
        """,
        unsafe_allow_html=True,
    )

    fx_dir = "weakened" if res["fx_move_pct"] > 0 else "strengthened"
    st.markdown(
        f"""
        <div class="fx-strip">
          <span><strong>USD/INR:</strong> ₹{res["historical_rate"]:.2f} → ₹{res["current_rate"]:.2f}</span>
          <span>·</span>
          <span><strong>INR {fx_dir}:</strong> {res["fx_move_pct"]:+.2f}%</span>
          <span>·</span>
          <span><strong>US Benchmark:</strong> {res["us_benchmark_pct"]:.2f}% / yr</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    inr_pct = res["inr_hike_pct"]
    usd_pct = res["usd_change_pct"]

    inr_cls = "pos" if inr_pct > 0 else ("neg" if inr_pct < 0 else "neu")
    usd_cls = "pos" if usd_pct > 0 else ("neg" if usd_pct < 0 else "neu")
    spread_cls = "pos" if res["vs_us_annual_spread"] > 0 else ("neg" if res["vs_us_annual_spread"] < 0 else "neu")
    fx_cls = "pos" if res["fx_drag_pct"] > 0 else ("neg" if res["fx_drag_pct"] < 0 else "neu")

    st.markdown(
        f'<div class="verdict">{verdict_sentence(inr_pct, usd_pct)}</div>',
        unsafe_allow_html=True,
    )

    # BIG PRIMARY CARDS (animated)
    if hasattr(st, "iframe"):
        st.iframe(comparison_cards_html(res), height=312)
    else:  # older Streamlit versions
        import streamlit.components.v1 as components

        components.html(comparison_cards_html(res), height=312)

    # WHAT HIKE DID I NEED to keep the same USD salary?
    needed_salary = res["previous_salary"] * res["current_rate"] / res["historical_rate"]
    needed_pct = (needed_salary / res["previous_salary"] - 1) * 100
    gap = res["current_salary"] - needed_salary
    gap_text = (
        f"You are {money(abs(gap), 'INR')} a month short."
        if gap < -0.5
        else (
            f"You are {money(gap, 'INR')} a month ahead."
            if gap > 0.5
            else "You are exactly level."
        )
    )
    st.markdown(
        f"""
        <div class="needed">
          <div class="needed-title">What hike did I need to stay level in USD?</div>
          <div class="needed-value">{needed_pct:+.2f}% &nbsp;·&nbsp; {money(needed_salary, "INR")} / month</div>
          <div class="needed-sub">{gap_text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    # SMALL SECONDARY CARDS
    s1, s2 = st.columns(2)
    with s1:
        st.markdown(
            f"""
            <div class="mini-card">
              <div class="mini-title">vs US Benchmark ({res["us_benchmark_pct"]:.2f}%/yr)</div>
              <div class="mini-value {spread_cls}">{res["vs_us_annual_spread"]:+.2f}%</div>
              <div class="mini-sub">Annualized USD gap ({res["period_us_benchmark_pct"]:+.2f}% pro-rated US avg)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with s2:
        fx_title = "FX Boost vs INR" if res["fx_drag_pct"] > 0 else "FX Drag vs INR"
        st.markdown(
            f"""
            <div class="mini-card">
              <div class="mini-title">{fx_title}</div>
              <div class="mini-value {fx_cls}">{res["fx_drag_pct"]:+.2f}%</div>
              <div class="mini-sub">₹{res["historical_rate"]:.2f} → ₹{res["current_rate"]:.2f}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # Tabs: Clear Analysis first, then Charts & Shareable Summary
    tab_analysis, tab_chart, tab_share = st.tabs(
        ["📊 Analysis", "📈 Charts", "📋 Shareable Summary"]
    )

    with tab_analysis:
        if usd_pct < 0:
            verdict_line = (
                f"<strong>Bottom line:</strong> Your INR hike was <strong>{inr_pct:+.2f}%</strong>, "
                f"but rupee depreciation absorbed the entire gain, leaving USD value <strong>{usd_pct:+.2f}%</strong>."
            )
        elif res["vs_us_annual_spread"] >= 0:
            verdict_line = (
                f"<strong>Bottom line:</strong> Strong growth. Your USD-equivalent hike (<strong>{usd_pct:+.2f}%</strong>, "
                f"<strong>{res['annualized_usd_hike_pct']:+.2f}%/yr</strong>) beats the US <strong>{res['designation']}</strong> "
                f"benchmark (<strong>{res['us_benchmark_pct']:.2f}%/yr</strong>)."
            )
        else:
            verdict_line = (
                f"<strong>Bottom line:</strong> Positive in USD (<strong>{usd_pct:+.2f}%</strong>), "
                f"but your annualized USD pace (<strong>{res['annualized_usd_hike_pct']:+.2f}%/yr</strong>) trails the US "
                f"<strong>{res['designation']}</strong> benchmark (<strong>{res['us_benchmark_pct']:.2f}%/yr</strong>)."
            )

        fx_impact_note = (
            f"Currency movement shaved <strong>{abs(res['fx_drag_pct']):.2f} pp</strong> off your INR hike."
            if res["fx_drag_pct"] < 0
            else f"Currency movement added <strong>{res['fx_drag_pct']:+.2f} pp</strong> to your INR hike."
        )
        peer_gap_note = (
            f"You are <strong>{res['vs_us_annual_spread']:+.2f}%/yr</strong> vs. US peer average "
            f"(target USD pay for this period: <strong>{money(res['us_peer_usd_equiv'], 'USD')}/mo</strong> vs. your "
            f"<strong>{money(res['current_usd'], 'USD')}/mo</strong>)."
        )

        st.markdown(
            f"""
            <div class="analysis-box">
              <p style="margin:0 0 8px 0;">{verdict_line}</p>
              <ul style="margin:0; padding-left:18px;">
                <li>{fx_impact_note}</li>
                <li>{peer_gap_note}</li>
              </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.dataframe(res["results_df"], hide_index=True, use_container_width=True)

    with tab_chart:
        ann_inr = res["annualized_inr_hike_pct"]
        max_rate = max(
            abs(ann_inr),
            abs(res["annualized_usd_hike_pct"]),
            abs(res["us_benchmark_pct"]),
            1.0,
        )

        def pct_width(val: float) -> float:
            return min(max((abs(val) / max_rate) * 100, 4.0), 100.0)

        st.markdown("**Annualized Pace Comparison (%/yr)**")
        st.markdown(
            f"""
            <div class="bar-row">
              <div class="bar-label"><span>Your INR Hike (annualized)</span><span>{ann_inr:+.2f}%</span></div>
              <div class="bar-track"><div class="bar-fill" style="width:{pct_width(ann_inr)}%; background:#3b82f6;"></div></div>
            </div>
            <div class="bar-row">
              <div class="bar-label"><span>Your USD Hike (annualized)</span><span>{res["annualized_usd_hike_pct"]:+.2f}%</span></div>
              <div class="bar-track"><div class="bar-fill" style="width:{pct_width(res["annualized_usd_hike_pct"])}%; background:#10b981;"></div></div>
            </div>
            <div class="bar-row">
              <div class="bar-label"><span>US Peer Benchmark</span><span>{res["us_benchmark_pct"]:.2f}%</span></div>
              <div class="bar-track"><div class="bar-fill" style="width:{pct_width(res["us_benchmark_pct"])}%; background:#8b5cf6;"></div></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("**Monthly USD Equivalent ($/mo)**")
        usd_chart_df = pd.DataFrame(
            {
                "USD / Month": [
                    round(res["previous_usd"], 2),
                    round(res["current_usd"], 2),
                    round(res["us_peer_usd_equiv"], 2),
                ]
            },
            index=["Before", "Your Current", "If US Avg Hike"],
        )
        st.bar_chart(usd_chart_df, height=230, use_container_width=True)

    with tab_share:
        summary_text = (
            f"Salary Reality Check ({res['designation']} · {res['industry']})\n"
            f"• INR Hike: {inr_pct:+.2f}% ({money(res['previous_salary'], 'INR')} → {money(res['current_salary'], 'INR')})\n"
            f"• USD-Equivalent Hike: {usd_pct:+.2f}% ({money(res['previous_usd'], 'USD')} → {money(res['current_usd'], 'USD')})\n"
            f"• Annualized USD Pace: {res['annualized_usd_hike_pct']:+.2f}%/yr vs US Peer Avg {res['us_benchmark_pct']:.2f}%/yr "
            f"({res['vs_us_annual_spread']:+.2f}%)"
        )
        st.code(summary_text, language="text")

    st.download_button(
        "⬇️ Download full benchmark report (CSV)",
        data=res["results_df"].to_csv(index=False).encode("utf-8"),
        file_name="salary_reality_check_us_benchmark.csv",
        mime="text/csv",
        use_container_width=True,
    )

    st.caption(
        "FX Source: Frankfurter API (ECB reference-rate data). "
        "US Benchmark Source: 2026 US Employer Salary Budget Surveys (Payscale, Mercer & WorldatWork)."
    )

st.divider()
st.markdown(
    """
    <div style="color:#94a3b8; font-size:13px; line-height:1.5;">
      <strong>Note:</strong> USD conversion and US percentage-hike comparisons measure relative currency growth,
      not absolute purchasing power parity (PPP) or local cost of living.
    </div>
    <div style="text-align:center; color:#64748b; font-size:12px; padding-top:14px;">
      DATA & DOLLARS · Where Finance Meets Technology
    </div>
    """,
    unsafe_allow_html=True,
)