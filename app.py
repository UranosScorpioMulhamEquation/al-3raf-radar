# -*- coding: utf-8 -*-
"""
رادار العرّاف الدولي والشركات — الإصدار الاستشاري المطور (astro_radar_streamlit.py)
متوافق تماماً مع مكتبة Swiss Ephemeris (pyswisseph) وحسابات التنجيم العربي والفارسي والغربي
للأفراد والدول والشركات والمؤسسات التجارية.

أبرز الإضافات والتطويرات الفلكية والبرمجية دون أي اختصار:
1. دعم كامل لخيار "شركة" (تنجيم الشركات والمؤسسات) إلى جانب "ذكر" و"أنثى" و"دولة".
2. منظومة الدلالات الـ 100 المخصصة للشركات (الهيكلية، الحوكمة، السيولة، الائتمان والديون،
   الشراكات، العقود، الكوادر، الابتكار، التوسع الدولي، والمخاطر الخفية والسيبرانية).
3. محرك قوالب الأحداث السنوية للشركات (CORPORATE_TEMPLATES) وقسم التشخيص الهيكلي والمالي
   لأهم 3 فرص إيجابية وأهم 3 مخاطر سلبية في الواجهة وفي التقرير القابل للطباعة.
4. تطوير شامل للواجهة الرسومية بالخلفية الغامقة الداكنة والألوان الأمامية البيضاء الناصعة (#FFFFFF)
   في جميع الحقول والبطاقات والجداول ودائرة البروج الفلكية.
5. الحفاظ الكامل على دقة الوقت (HH:MM:SS)، الارتفاع الفلكي للشمس (swe.azalt)،
   التسيير بمطالع البلد ومفتاح نايبود (0.985647335°/سنة)، ومسح العبور بـ 36 رصداً سنوياً.
"""
import datetime
import html
import math
import os
import uuid
from typing import Dict, List, Optional, Tuple

import pandas as pd
import streamlit as st
import swisseph as swe

# ==================== إعدادات الأمان ونظام الترخيص وثوابت التسيير ====================
KEY_FILE = "license.key"
NAIBOD_RATE = 0.985647335


def get_machine_id() -> str:
    return hex(uuid.getnode())


def generate_password(mid: str) -> str:
    digits = "".join(filter(str.isdigit, mid))
    if not digits:
        try:
            digits = str(int(mid, 16))
        except Exception:
            return "Error"
    num = int(digits)
    result = round(abs(num / 2 * 3.14))
    return str(result)[:6]


if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = os.path.exists(KEY_FILE)
if not st.session_state["authenticated"]:
    st.set_page_config(page_title="نظام الأمان والتحقق", layout="centered")

    st.markdown(
        """
        <style>
        html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
            direction: rtl !important;
            text-align: right !important;
            background-color: #050811 !important;
            color: #F8FAFC !important;
        }

        [data-testid="stMarkdownContainer"], p, label, h1, h2, h3, span {
            color: #F8FAFC !important;
        }

        /* الإبقاء على نص التنبيهات والرسائل الملونة واضحاً */
        [data-testid="stAlert"] p, [data-testid="stAlert"] span, [data-testid="stAlert"] a {
            color: #0F172A !important;
        }

        div[data-baseweb="input"], div[data-baseweb="base-input"] {
            background-color: #FFFFFF !important;
            border: 1px solid rgba(255, 255, 255, 0.35) !important;
        }

        div[data-baseweb="input"] input, div[data-baseweb="base-input"] input {
            color: #0F172A !important;
            background-color: #FFFFFF !important;
        }

        .stButton > button, .stButton > button * {
            background-color: #111A2E !important;
            color: #FFFFFF !important;
            border: 1.5px solid #E5B869 !important;
            font-weight: 700 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.title("🛡️ تفعيل نظام الأمان الفلكي")
    st.warning("الرجاء إرسال معرف الجهاز (Machine ID) للمطور للتفعيل: mulham81ahmed@gmail.com")

    mid = get_machine_id()
    st.info(f"Machine ID: {mid}")
    pwd = st.text_input("أدخل مفتاح التفعيل:", type="password")

    if st.button("تفعيل النظام"):
        if pwd == generate_password(mid):
            with open(KEY_FILE, "w") as f:
                f.write(pwd)
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.error("مفتاح التفعيل غير صحيح.")

    st.stop()


try:
    import geonamescache
except ImportError:
    geonamescache = None

try:
    import zoneinfo
except Exception:
    zoneinfo = None

try:
    from timezonefinder import TimezoneFinder
    _TF = TimezoneFinder()
except Exception:
    _TF = None


# ==============================================================================
# 1. إعدادات الصفحة والتصميم العربي الداكن بالألوان الأمامية البيضاء الناصعة
# ==============================================================================
st.set_page_config(
    page_title="رادار العرّاف الدولي والشركات - تطوير استرو رادار",
    page_icon="🪐",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Amiri:wght@700&family=IBM+Plex+Sans+Arabic:wght@300;400;500;600;700&display=swap');

    :root {
        --font-main: 'IBM Plex Sans Arabic', -apple-system, BlinkMacSystemFont, sans-serif;
        --font-title: 'Amiri', Georgia, serif;
        --bg-space: #04070E;
        --bg-surface: #0A101E;
        --card-bg: #0D1526;
        --card-border: rgba(229, 184, 105, 0.32);
        --gold-glow: #F59E0B;
        --starlight-gold: #E5B869;
        --text-primary: #FFFFFF;
        --text-secondary: #FFFFFF;
        --accent-blue: #38BDF8;
    }

    html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        direction: rtl !important;
        text-align: right !important;
        font-family: var(--font-main) !important;
        background-color: var(--bg-space) !important;
        background-image:
            radial-gradient(circle at 88% 8%, rgba(56, 189, 248, 0.08) 0%, transparent 38%),
            radial-gradient(circle at 12% 92%, rgba(229, 184, 105, 0.07) 0%, transparent 38%),
            linear-gradient(180deg, #04070E 0%, #090F1D 100%) !important;
        color: #FFFFFF !important;
    }

    [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"] {
        background: #04070E !important;
        color: #FFFFFF !important;
    }
    div[data-testid="stHorizontalBlock"] { gap: 1.2rem !important; }

    /* ضمان وضوح كافة النصوص والعناوين والتسميات والجداول باللون الأبيض الناصع (#FFFFFF) */
    h1, h2, h3, h4, h5, h6,
    [data-testid="stMarkdownContainer"],
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stMarkdownContainer"] span,
    [data-testid="stMarkdownContainer"] strong,
    [data-testid="stMarkdownContainer"] small,
    [data-testid="stWidgetLabel"],
    [data-testid="stWidgetLabel"] p,
    [data-testid="stWidgetLabel"] label,
    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p,
    .stCaption,
    [data-testid="stRadio"] label,
    [data-testid="stRadio"] p,
    [data-testid="stCheckbox"] label,
    [data-testid="stCheckbox"] p,
    [data-testid="stSlider"] label,
    [data-testid="stSlider"] div,
    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary p,
    button[data-baseweb="tab"],
    button[data-baseweb="tab"] p,
    button[data-baseweb="tab"] span {
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
    }

    [data-testid="stAlert"],
    [data-testid="stAlertContainer"],
    [data-testid="stNotification"],
    div[role="alert"] {
        border-radius: 12px !important;
    }
    [data-testid="stAlert"] *,
    [data-testid="stAlert"] p,
    [data-testid="stAlert"] span,
    [data-testid="stAlert"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stAlertContainer"] *,
    [data-testid="stAlertContainer"] p,
    [data-testid="stAlertContainer"] span,
    [data-testid="stAlertContainer"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stNotification"] *,
    [data-testid="stNotification"] p,
    [data-testid="stNotification"] span,
    div[role="alert"] *,
    div[role="alert"] p,
    div[role="alert"] span,
    div[role="alert"] [data-testid="stMarkdownContainer"] p,
    section[data-testid="stSidebar"] [data-testid="stAlert"] *,
    section[data-testid="stSidebar"] [data-testid="stAlert"] p,
    section[data-testid="stSidebar"] [data-testid="stAlertContainer"] *,
    section[data-testid="stSidebar"] [data-testid="stAlertContainer"] p,
    section[data-testid="stSidebar"] div[role="alert"] p {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
    }

    .stTabs [data-baseweb="tab-list"] {
        background-color: #09101E !important;
        border: 1px solid rgba(255, 255, 255, 0.14) !important;
        border-radius: 12px !important;
        padding: 6px !important;
        gap: 6px !important;
    }

    .stTabs [data-baseweb="tab"] {
        background-color: transparent !important;
        border-radius: 8px !important;
        padding: 8px 16px !important;
        font-weight: 600 !important;
    }

    .stTabs [aria-selected="true"] {
        background-color: #16223B !important;
        border: 1px solid rgba(229, 184, 105, 0.55) !important;
    }

    .astro-banner {
        position: relative;
        background: linear-gradient(135deg, #0D1528 0%, #070C17 100%);
        border: 1px solid var(--card-border);
        border-radius: 18px;
        padding: 26px 32px;
        margin-bottom: 24px;
        box-shadow: 0 14px 36px rgba(0, 0, 0, 0.65);
        overflow: hidden;
    }

    .astro-banner h1 {
        font-family: var(--font-title) !important;
        font-size: 32px !important;
        font-weight: 700 !important;
        margin: 0 !important;
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
        text-shadow: 0 2px 14px rgba(229, 184, 105, 0.25);
    }

    .astro-banner p {
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
        font-size: 14.5px !important;
        margin: 8px 0 0 0 !important;
        line-height: 1.7;
    }

    div[data-testid="stMetric"] {
        background: var(--card-bg) !important;
        border: 1px solid rgba(255, 255, 255, 0.16) !important;
        border-radius: 14px !important;
        padding: 16px 22px !important;
        box-shadow: 0 6px 22px rgba(0, 0, 0, 0.45);
    }

    div[data-testid="stMetric"] label,
    div[data-testid="stMetric"] [data-testid="stMetricLabel"],
    div[data-testid="stMetric"] [data-testid="stMetricLabel"] p {
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
        font-size: 13.5px !important;
    }

    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
        font-size: 25px !important;
        font-weight: 700 !important;
    }

    div[data-testid="stMetric"] [data-testid="stMetricDelta"],
    div[data-testid="stMetric"] [data-testid="stMetricDelta"] *,
    div[data-testid="stMetric"] [data-testid="stMetricDelta"] svg {
        background-color: #FFFFFF !important;
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        fill: #000000 !important;
    }

    div[data-baseweb="input"],
    div[data-baseweb="base-input"],
    div[data-baseweb="select"] > div,
    [data-baseweb="popover"],
    [data-baseweb="menu"],
    ul[role="listbox"],
    li[role="option"] {
        background-color: #FFFFFF !important;
        border-color: rgba(255, 255, 255, 0.22) !important;
        border-radius: 10px !important;
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
    }

    li[role="option"]:hover, li[role="option"][aria-selected="true"] {
        background-color: #E2E8F0 !important;
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
    }

    .stTextInput input, .stNumberInput input, .stDateInput input,
    [data-testid="stDateInput"] input,
    div[data-baseweb="input"] input, div[data-baseweb="base-input"] input {
        border: none !important;
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        caret-color: #000000 !important;
        font-family: var(--font-main) !important;
        padding: 8px 12px !important;
        direction: rtl !important;
        text-align: right !important;
    }

    .stTextInput input::placeholder,
    .stNumberInput input::placeholder,
    .stDateInput input::placeholder {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        opacity: 0.75 !important;
    }

    div[data-baseweb="select"] input {
        border: none !important;
        padding: 0 !important;
        margin: 0 !important;
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
    }

    div[data-baseweb="select"] div,
    div[data-baseweb="select"] span,
    div[data-baseweb="select"] [data-testid="stMarkdownContainer"] p {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        text-align: right !important;
    }

    div[data-baseweb="select"] svg,
    .stNumberInput button svg,
    .stDateInput svg {
        fill: #000000 !important;
        color: #000000 !important;
    }

    .stButton > button,
    .stDownloadButton > button {
        background: linear-gradient(135deg, #131D34 0%, #0C1324 100%) !important;
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
        font-weight: 700 !important;
        border: 1.5px solid #E5B869 !important;
        border-radius: 10px !important;
        padding: 10px 26px !important;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.45) !important;
    }
    .stButton > button p,
    .stButton > button span,
    .stDownloadButton > button p,
    .stDownloadButton > button span {
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
    }
    .stButton > button:hover,
    .stDownloadButton > button:hover {
        background: linear-gradient(135deg, #1C2B4D 0%, #111A30 100%) !important;
        border-color: #FBBF24 !important;
    }

    [data-testid="stDataFrame"], [data-testid="stTable"] {
        background-color: #09101E !important;
        border: 1px solid rgba(255, 255, 255, 0.16) !important;
        border-radius: 12px !important;
        color: #FFFFFF !important;
    }

    section[data-testid="stSidebar"] {
        background: #060A13 !important;
        border-left: 1px solid rgba(255, 255, 255, 0.14) !important;
        direction: rtl !important;
        text-align: right !important;
        color: #FFFFFF !important;
    }

    section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p,
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    section[data-testid="stSidebar"] [data-testid="stRadio"] label,
    section[data-testid="stSidebar"] [data-testid="stRadio"] p,
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 {
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
    }
    section[data-testid="stSidebar"] [data-baseweb="input"] *,
    section[data-testid="stSidebar"] [data-baseweb="base-input"] *,
    section[data-testid="stSidebar"] [data-baseweb="select"] *,
    section[data-testid="stSidebar"] [data-testid="stDateInput"] *,
    section[data-testid="stSidebar"] input,
    section[data-testid="stSidebar"] [data-testid="stAlert"] *,
    section[data-testid="stSidebar"] [data-testid="stAlert"] [data-testid="stMarkdownContainer"] p,
    section[data-testid="stSidebar"] [data-testid="stAlertContainer"] *,
    section[data-testid="stSidebar"] [data-testid="stAlertContainer"] [data-testid="stMarkdownContainer"] p,
    section[data-testid="stSidebar"] div[role="alert"] *,
    section[data-testid="stSidebar"] div[role="alert"] [data-testid="stMarkdownContainer"] p {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
    }

    .year-card {
        background: #0C1426;
        border: 1px solid rgba(255, 255, 255, 0.18);
        border-radius: 14px;
        padding: 16px 20px;
        margin-bottom: 12px;
        color: #FFFFFF !important;
    }
    .year-card-good { border-right: 4px solid #10B981; }
    .year-card-bad { border-right: 4px solid #EF4444; }
    .cutter-badge {
        display: inline-block;
        background: rgba(190, 18, 60, 0.35);
        border: 1px solid rgba(255, 255, 255, 0.35);
        color: #FFFFFF;
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 12.5px;
        margin-left: 6px;
        margin-bottom: 4px;
    }

    .mundane-box {
        background: linear-gradient(135deg, #0B1528 0%, #070E1C 100%);
        border: 1px solid rgba(56, 189, 248, 0.45);
        border-radius: 16px;
        padding: 20px 24px;
        margin: 14px 0 18px 0;
        color: #FFFFFF !important;
    }
    .mundane-item {
        background: #050912;
        border: 1px solid rgba(255, 255, 255, 0.14);
        border-radius: 10px;
        padding: 12px 14px;
        margin-bottom: 10px;
        color: #FFFFFF !important;
    }

    .corporate-box {
        background: linear-gradient(135deg, #0B1426 0%, #060B16 100%);
        border: 1px solid rgba(229, 184, 105, 0.48);
        border-radius: 16px;
        padding: 22px 26px;
        margin: 14px 0 18px 0;
        color: #FFFFFF !important;
    }
    .corporate-grid-4 {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
        gap: 12px;
        margin-bottom: 16px;
    }
    .corporate-diag-card {
        background: #050912;
        border: 1px solid rgba(255, 255, 255, 0.16);
        border-radius: 12px;
        padding: 12px 14px;
        color: #FFFFFF !important;
    }
    .corporate-item {
        background: #050912;
        border: 1px solid rgba(255, 255, 255, 0.15);
        border-radius: 10px;
        padding: 12px 14px;
        margin-bottom: 10px;
        color: #FFFFFF !important;
    }

    @media print {
        section[data-testid="stSidebar"], .stButton, .stDownloadButton { display: none !important; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)
st.markdown(
    """
    <div class="astro-banner">
        <h1>☉ رادار العرّاف الدولي والشركات - تطوير استرو رادار (Swiss Ephemeris الدقيق)</h1>
        <p style="font-weight: 500; color: #FFFFFF; margin-bottom: 4px;">المنظومة الفلكية العربية والفارسية والغربية للأفراد والدول والشركات بدقة الثواني ومطالع البلد لمدة 120 سنة</p>
        <p style="font-size: 13.5px; color: #FFFFFF;">الوقت الدقيق (HH:MM:SS) • التسيير بمطالع نايبود (120 سنة) • أهم 3 أحداث إيجابية و3 سلبية سنوياً • التنجيم الدولي للدول وتنجيم الشركات • الأدلة المئة</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# 2. قاعدة بيانات دول العالم ومدنها
# ==============================================================================
ARABIC_COUNTRY_NAMES: Dict[str, str] = {
    "SA": "المملكة العربية السعودية", "EG": "مصر", "AE": "الإمارات العربية المتحدة",
    "IQ": "العراق", "SY": "سوريا", "JO": "الأردن", "LB": "لبنان", "PS": "فلسطين",
    "KW": "الكويت", "QA": "قطر", "BH": "البحرين", "OM": "سلطنة عُمان",
    "YE": "اليمن", "MA": "المغرب", "DZ": "الجزائر", "TN": "تونس",
    "LY": "ليبيا", "SD": "السودان", "MR": "موريتانيا", "SO": "الصومال",
    "DJ": "جيبوتي", "KM": "جزر القمر", "TR": "تركيا", "IR": "إيران",
    "GB": "المملكة المتحدة", "US": "الولايات المتحدة الأمريكية", "FR": "فرنسا",
    "DE": "ألمانيا", "IT": "إيطاليا", "ES": "إسبانيا", "CA": "كندا",
    "AU": "أستراليا", "RU": "روسيا", "CN": "الصين", "JP": "اليابان",
    "IN": "الهند", "PK": "باكستان", "ID": "إندونيسيا", "MY": "ماليزيا",
    "BR": "البرازيل", "AR": "الأرجنتين", "MX": "المكسيك", "ZA": "جنوب أفريقيا",
    "NG": "نيجيريا", "KE": "كينيا", "ET": "إثيوبيا", "NL": "هولندا",
    "BE": "بلجيكا", "CH": "سويسرا", "AT": "النمسا", "SE": "السويد",
    "NO": "النرويج", "DK": "الدنمارك", "FI": "فنلندا", "PL": "بولندا",
    "GR": "اليونان", "PT": "البرتغال", "IE": "أيرلندا", "KR": "كوريا الجنوبية",
    "TH": "تايلاند", "VN": "فيتنام", "PH": "الفلبين", "BD": "بنغلاديش",
    "AF": "أفغانستان", "UZ": "أوزبكستان", "KZ": "كازاخستان", "AZ": "أذربيجان",
    "NZ": "نيوزيلندا", "SG": "سنغافورة", "CU": "كوبا", "CO": "كولومبيا",
    "CL": "تشيلي", "PE": "بيرو", "VE": "فنزويلا",
}

ARABIC_CITY_LABELS: Dict[str, str] = {
    "Riyadh": "الرياض", "Jeddah": "جدة", "Mecca": "مكة المكرمة", "Makkah": "مكة المكرمة",
    "Medina": "المدينة المنورة", "Dammam": "الدمام", "Khobar": "الخبر", "Taif": "الطائف",
    "Abha": "أبها", "Tabuk": "تبوك", "Cairo": "القاهرة", "Alexandria": "الإسكندرية",
    "Giza": "الجيزة", "Luxor": "الأقصر", "Aswan": "أسوان", "Dubai": "دبي",
    "Abu Dhabi": "أبوظبي", "Sharjah": "الشارقة", "Baghdad": "بغداد", "Basra": "البصرة",
    "Mosul": "الموصل", "Erbil": "أربيل", "Damascus": "دمشق", "Aleppo": "حلب",
    "Homs": "حمص", "Latakia": "اللاذقية", "Amman": "عمّان", "Irbid": "إربد",
    "Beirut": "بيروت", "Tripoli": "طرابلس", "Jerusalem": "القدس", "Gaza": "غزة",
    "Kuwait City": "مدينة الكويت", "Doha": "الدوحة", "Manama": "المنامة", "Muscat": "مسقط",
    "Sanaa": "صنعاء", "Aden": "عدن", "Casablanca": "الدار البيضاء", "Rabat": "الرباط",
    "Marrakesh": "مراكش", "Algiers": "الجزائر", "Tunis": "تونس", "Khartoum": "الخرطوم",
    "Istanbul": "إسطنبول", "Ankara": "أنقرة", "Tehran": "طهران", "London": "لندن",
    "Paris": "باريس", "Berlin": "برلين", "Madrid": "مدريد", "Rome": "روما",
    "New York": "نيويورك", "Los Angeles": "لوس أنجلوس", "Toronto": "تورونتو",
    "Tokyo": "طوكيو", "Beijing": "بكين", "Moscow": "موسكو",
}

FALLBACK_COUNTRIES_CITIES: Dict[str, Dict] = {
    "SA": {"name": "المملكة العربية السعودية", "cities": [
        {"name": "الرياض", "lat": 24.7136, "lon": 46.6753, "pop": 7676654, "tz": "Asia/Riyadh"},
        {"name": "جدة", "lat": 21.4858, "lon": 39.1925, "pop": 4697000, "tz": "Asia/Riyadh"},
        {"name": "مكة المكرمة", "lat": 21.3891, "lon": 39.8579, "pop": 2427924, "tz": "Asia/Riyadh"},
        {"name": "المدينة المنورة", "lat": 24.5247, "lon": 39.5692, "pop": 1512000, "tz": "Asia/Riyadh"},
        {"name": "الدمام", "lat": 26.4207, "lon": 50.0888, "pop": 1252523, "tz": "Asia/Riyadh"},
    ]},
    "EG": {"name": "مصر", "cities": [
        {"name": "القاهرة", "lat": 30.0444, "lon": 31.2357, "pop": 10107125, "tz": "Africa/Cairo"},
        {"name": "الإسكندرية", "lat": 31.2001, "lon": 29.9187, "pop": 5480000, "tz": "Africa/Cairo"},
        {"name": "الجيزة", "lat": 30.0131, "lon": 31.2089, "pop": 4367343, "tz": "Africa/Cairo"},
    ]},
    "AE": {"name": "الإمارات العربية المتحدة", "cities": [
        {"name": "دبي", "lat": 25.2048, "lon": 55.2708, "pop": 3564931, "tz": "Asia/Dubai"},
        {"name": "أبوظبي", "lat": 24.4539, "lon": 54.3773, "pop": 1540000, "tz": "Asia/Dubai"},
    ]},
    "SY": {"name": "سوريا", "cities": [
        {"name": "دمشق", "lat": 33.5138, "lon": 36.2765, "pop": 2584771, "tz": "Asia/Damascus"},
        {"name": "حلب", "lat": 36.2021, "lon": 37.1343, "pop": 2222000, "tz": "Asia/Damascus"},
        {"name": "حمص", "lat": 34.7324, "lon": 36.7137, "pop": 1033096, "tz": "Asia/Damascus"},
    ]},
    "IQ": {"name": "العراق", "cities": [
        {"name": "بغداد", "lat": 33.3152, "lon": 44.3661, "pop": 7665000, "tz": "Asia/Baghdad"},
        {"name": "البصرة", "lat": 30.5085, "lon": 47.7804, "pop": 2150000, "tz": "Asia/Baghdad"},
        {"name": "الموصل", "lat": 36.3350, "lon": 43.1189, "pop": 1739800, "tz": "Asia/Baghdad"},
    ]},
    "JO": {"name": "الأردن", "cities": [{"name": "عمّان", "lat": 31.9454, "lon": 35.9284, "pop": 4007526, "tz": "Asia/Amman"}]},
    "LB": {"name": "لبنان", "cities": [{"name": "بيروت", "lat": 33.8938, "lon": 35.5018, "pop": 2424000, "tz": "Asia/Beirut"}]},
    "PS": {"name": "فلسطين", "cities": [
        {"name": "القدس", "lat": 31.7683, "lon": 35.2137, "pop": 936425, "tz": "Asia/Jerusalem"},
        {"name": "غزة", "lat": 31.5017, "lon": 34.4668, "pop": 590481, "tz": "Asia/Gaza"},
    ]},
    "KW": {"name": "الكويت", "cities": [{"name": "مدينة الكويت", "lat": 29.3759, "lon": 47.9774, "pop": 3000000, "tz": "Asia/Kuwait"}]},
    "QA": {"name": "قطر", "cities": [{"name": "الدوحة", "lat": 25.2854, "lon": 51.5310, "pop": 2382000, "tz": "Asia/Qatar"}]},
    "BH": {"name": "البحرين", "cities": [{"name": "المنامة", "lat": 26.2285, "lon": 50.5860, "pop": 635000, "tz": "Asia/Bahrain"}]},
    "OM": {"name": "سلطنة عُمان", "cities": [{"name": "مسقط", "lat": 23.5880, "lon": 58.3829, "pop": 1720000, "tz": "Asia/Muscat"}]},
    "YE": {"name": "اليمن", "cities": [{"name": "صنعاء", "lat": 15.3694, "lon": 44.1910, "pop": 2957000, "tz": "Asia/Aden"}]},
    "MA": {"name": "المغرب", "cities": [
        {"name": "الدار البيضاء", "lat": 33.5731, "lon": -7.5898, "pop": 3359818, "tz": "Africa/Casablanca"},
        {"name": "الرباط", "lat": 34.0209, "lon": -6.8416, "pop": 577827, "tz": "Africa/Casablanca"},
    ]},
    "DZ": {"name": "الجزائر", "cities": [{"name": "الجزائر", "lat": 36.7538, "lon": 3.0588, "pop": 3915811, "tz": "Africa/Algiers"}]},
    "TN": {"name": "تونس", "cities": [{"name": "تونس", "lat": 36.8065, "lon": 10.1815, "pop": 1056247, "tz": "Africa/Tunis"}]},
    "LY": {"name": "ليبيا", "cities": [{"name": "طرابلس", "lat": 32.8872, "lon": 13.1913, "pop": 1176000, "tz": "Africa/Tripoli"}]},
    "SD": {"name": "السودان", "cities": [{"name": "الخرطوم", "lat": 15.5007, "lon": 32.5599, "pop": 5274321, "tz": "Africa/Khartoum"}]},
}


def _estimate_utc_offset(
    lat: float,
    lon: float,
    birth_date: Optional[datetime.date] = None,
    tz_hint: str = "",
) -> float:
    if zoneinfo is not None:
        tz_name = tz_hint.strip() if tz_hint else ""
        if not tz_name and _TF is not None:
            try:
                tz_name = _TF.timezone_at(lat=lat, lng=lon) or ""
            except Exception:
                tz_name = ""
        if tz_name:
            try:
                tz = zoneinfo.ZoneInfo(tz_name)
                ref_dt = (
                    datetime.datetime(birth_date.year, birth_date.month, birth_date.day, 12, 0, tzinfo=tz)
                    if birth_date is not None
                    else datetime.datetime.now(tz)
                )
                off = ref_dt.utcoffset()
                if off is not None:
                    return round((off.total_seconds() / 3600.0) * 4) / 4.0
            except Exception:
                pass
    return round((lon / 15.0) * 2) / 2.0


@st.cache_data(show_spinner=False)
def load_all_world_countries_and_cities() -> Tuple[List[Dict], Dict[str, List[Dict]], bool]:
    """استدعاء كافة دول العالم ومدنها عبر دوال مكتبة geonamescache محلياً."""
    arab_set = {
        "SA", "EG", "AE", "IQ", "SY", "JO", "LB", "PS", "KW", "QA",
        "BH", "OM", "YE", "MA", "DZ", "TN", "LY", "SD", "MR", "SO", "DJ", "KM",
    }
    if geonamescache is not None:
        try:
            gc = geonamescache.GeonamesCache(min_city_population=500)
        except TypeError:
            gc = geonamescache.GeonamesCache()
        raw_countries = gc.get_countries()
        raw_cities = gc.get_cities()

        cities_by_country: Dict[str, List[Dict]] = {}
        seen_names: Dict[str, set] = {}
        for _cid, c in raw_cities.items():
            cc = str(c.get("countrycode", "")).upper()
            cname = str(c.get("name", "")).strip()
            if not cc or not cname:
                continue
            key = cname.lower()
            if key in seen_names.setdefault(cc, set()):
                continue
            seen_names[cc].add(key)
            cities_by_country.setdefault(cc, []).append(
                {
                    "name": cname,
                    "name_ar": ARABIC_CITY_LABELS.get(cname, cname),
                    "lat": float(c.get("latitude") or 0.0),
                    "lon": float(c.get("longitude") or 0.0),
                    "pop": int(c.get("population") or 0),
                    "tz": str(c.get("timezone") or ""),
                }
            )

        for _cc, clist in cities_by_country.items():
            clist.sort(key=lambda x: (0 if x["name_ar"] != x["name"] else 1, -x["pop"]))

        countries_list = []
        for cc, info in raw_countries.items():
            cc_up = str(cc).upper()
            en_name = str(info.get("name", cc_up))
            ar_name = ARABIC_COUNTRY_NAMES.get(cc_up, en_name)
            if not cities_by_country.get(cc_up):
                capital = str(info.get("capital", "") or en_name)
                cities_by_country[cc_up] = [
                    {
                        "name": capital,
                        "name_ar": ARABIC_CITY_LABELS.get(capital, capital),
                        "lat": 0.0,
                        "lon": 0.0,
                        "pop": int(info.get("population") or 1000),
                        "tz": "",
                    }
                ]
            countries_list.append(
                {
                    "code": cc_up,
                    "name_ar": ar_name,
                    "name_en": en_name,
                    "is_arab": cc_up in arab_set,
                    "city_count": len(cities_by_country[cc_up]),
                }
            )

        countries_list.sort(key=lambda x: (0 if x["is_arab"] else 1, x["name_ar"]))
        return countries_list, cities_by_country, True

    countries_list = []
    cities_by_country = {}
    for cc, ar_name in ARABIC_COUNTRY_NAMES.items():
        fb = FALLBACK_COUNTRIES_CITIES.get(cc)
        cl = [
            {
                "name": item["name"],
                "name_ar": item["name"],
                "lat": item["lat"],
                "lon": item["lon"],
                "pop": item.get("pop", 100000),
                "tz": item.get("tz", ""),
            }
            for item in (fb["cities"] if fb else [{"name": ar_name, "lat": 24.7136, "lon": 46.6753, "pop": 100000, "tz": ""}])
        ]
        countries_list.append(
            {
                "code": cc,
                "name_ar": ar_name,
                "name_en": cc,
                "is_arab": cc in arab_set,
                "city_count": len(cl),
            }
        )
        cities_by_country[cc] = cl
    countries_list.sort(key=lambda x: (0 if x["is_arab"] else 1, x["name_ar"]))
    return countries_list, cities_by_country, False


# ==============================================================================
# 3. الثوابت الفلكية العربية والفارسية والغربية + دلالات البيوت للشركات والدول والأفراد
# ==============================================================================
PLANETS_SWE = {
    "Sun": (swe.SUN, "الشمس", "☉", True, False, 19, 69.5, 120, 15.0),
    "Moon": (swe.MOON, "القمر", "☽", True, False, 25, 66.5, 108, 12.0),
    "Mercury": (swe.MERCURY, "عطارد", "☿", False, False, 20, 48.0, 76, 7.0),
    "Venus": (swe.VENUS, "الزهرة", "♀", True, False, 8, 45.0, 82, 7.0),
    "Mars": (swe.MARS, "المريخ", "♂", False, True, 15, 40.5, 66, 8.0),
    "Jupiter": (swe.JUPITER, "المشتري", "♃", True, False, 12, 45.5, 79, 9.0),
    "Saturn": (swe.SATURN, "زحل", "♄", False, True, 30, 43.5, 57, 9.0),
}

OUTER_PLANETS_SWE = {
    "Uranus": (swe.URANUS, "أورانوس", "♅", "قاطع جيلي: المفاجآت والقطيعة والانقلابات السريعة والتغيير الهيكلي"),
    "Neptune": (swe.NEPTUNE, "نبتون", "♆", "قاطع جيلي: الغموض والوهم والخفاء والعلل الباطنية والاحتيال"),
    "Pluto": (swe.PLUTO, "بلوتو", "♇", "قاطع جيلي: الجذور والتحولات القسرية وإعادة الهيكلة والأزمات الكبرى"),
}

NODES_LABELS = {
    "NorthNode": ("الرأس (العقدة الشمالية)", "☊", "يزيد ويمد الدلالة عند الاقتران (طبيعة سعد وتوسع)"),
    "SouthNode": ("الذنب (العقدة الجنوبية)", "☋", "ينقص ويقطع الدلالة عند الاقتران (طبيعة نحس واستنزاف)"),
}

PLANET_MOIETIES = {
    "Sun": 7.5,
    "Moon": 6.0,
    "Saturn": 4.5,
    "Jupiter": 4.5,
    "Mars": 4.0,
    "Venus": 3.5,
    "Mercury": 3.5,
}

ZODIAC_SIGNS = [
    ("الحمل", "♈", "Mars", "Sun", "Sun", "Jupiter", "Saturn", [(6, "Jupiter"), (12, "Venus"), (20, "Mercury"), (25, "Mars"), (30, "Saturn")], ("Mars", "Sun", "Venus")),
    ("الثور", "♉", "Venus", "Moon", "Venus", "Moon", "Mars", [(8, "Venus"), (14, "Mercury"), (22, "Jupiter"), (27, "Saturn"), (30, "Mars")], ("Mercury", "Moon", "Saturn")),
    ("الجوزاء", "♊", "Mercury", None, "Saturn", "Mercury", "Jupiter", [(6, "Mercury"), (12, "Jupiter"), (17, "Venus"), (24, "Mars"), (30, "Saturn")], ("Jupiter", "Mars", "Sun")),
    ("السرطان", "♋", "Moon", "Jupiter", "Venus", "Mars", "Moon", [(7, "Mars"), (13, "Venus"), (19, "Mercury"), (26, "Jupiter"), (30, "Saturn")], ("Venus", "Mercury", "Moon")),
    ("الأسد", "♌", "Sun", None, "Sun", "Jupiter", "Saturn", [(6, "Jupiter"), (11, "Venus"), (18, "Saturn"), (24, "Mercury"), (30, "Mars")], ("Saturn", "Jupiter", "Mars")),
    ("العذراء", "♍", "Mercury", "Mercury", "Venus", "Moon", "Mars", [(7, "Mercury"), (17, "Venus"), (21, "Jupiter"), (28, "Mars"), (30, "Saturn")], ("Sun", "Venus", "Mercury")),
    ("الميزان", "♎", "Venus", "Saturn", "Saturn", "Mercury", "Jupiter", [(6, "Saturn"), (14, "Mercury"), (21, "Jupiter"), (28, "Venus"), (30, "Mars")], ("Moon", "Saturn", "Jupiter")),
    ("العقرب", "♏", "Mars", None, "Venus", "Mars", "Moon", [(7, "Mars"), (11, "Venus"), (19, "Mercury"), (24, "Jupiter"), (30, "Saturn")], ("Mars", "Sun", "Venus")),
    ("القوس", "♐", "Jupiter", None, "Sun", "Jupiter", "Saturn", [(12, "Jupiter"), (17, "Venus"), (21, "Mercury"), (26, "Saturn"), (30, "Mars")], ("Mercury", "Moon", "Saturn")),
    ("الجدي", "♑", "Saturn", "Mars", "Venus", "Moon", "Mars", [(7, "Mercury"), (14, "Jupiter"), (22, "Venus"), (26, "Saturn"), (30, "Mars")], ("Jupiter", "Mars", "Sun")),
    ("الدلو", "♒", "Saturn", None, "Saturn", "Mercury", "Jupiter", [(7, "Mercury"), (13, "Venus"), (20, "Jupiter"), (25, "Mars"), (30, "Saturn")], ("Venus", "Mercury", "Moon")),
    ("الحوت", "♓", "Jupiter", "Venus", "Venus", "Mars", "Moon", [(12, "Venus"), (16, "Jupiter"), (19, "Mercury"), (28, "Mars"), (30, "Saturn")], ("Saturn", "Jupiter", "Mars")),
]

HOUSE_TITLES = {
    1: "البيت الأول (الطالع والنفس)",
    2: "البيت الثاني (المال والرزق)",
    3: "البيت الثالث (الإخوة والأقارب والأسفار القريبة)",
    4: "البيت الرابع (الأب والأهل والعقار والأصول)",
    5: "البيت الخامس (الأولاد والحب والعشيق)",
    6: "البيت السادس (الصحة والأمراض والخدمة)",
    7: "البيت السابع (الزوج والشراكة والخصوم الظاهرون)",
    8: "البيت الثامن (الميراث والديون والفقد وأموال الزوج والجنس)",
    9: "البيت التاسع (السفر البعيد والهجرة والتعليم الجامعي)",
    10: "البيت العاشر (العمل والمنصب والأم والسلطان)",
    11: "البيت الحادي عشر (الأصدقاء والعلاقات الاجتماعية وأرباح المشاريع)",
    12: "البيت الثاني عشر (الأعداء السريون والسحرة والمؤامرات)",
}

HOUSE_TITLES_STATE = {
    1: "البيت الأول (الشعب والكيان العام للدولة)",
    2: "البيت الثاني (الخزانة العامة والمالية والعملة)",
    3: "البيت الثالث (الإعلام والاتصالات والبنية التحتية القريبة)",
    4: "البيت الرابع (أرض الدولة والعقار والزراعة والمعارضة الداخلية)",
    5: "البيت الخامس (الأجيال الصاعدة والتعليم والترفيه والبورصة)",
    6: "البيت السادس (الصحة العامة والجيش والخدمات المدنية)",
    7: "البيت السابع (المعاهدات الدولية والخصوم الخارجيون والحروب)",
    8: "البيت الثامن (الديون السيادية والمصارف والضرائب والأزمات)",
    9: "البيت التاسع (العلاقات الخارجية والقضاء والتشريعات العليا)",
    10: "البيت العاشر (رأس الدولة والحكومة والسيادة والهيبة الدولية)",
    11: "البيت الحادي عشر (البرلمان والتحالفات وعوائد المشاريع الوطنية)",
    12: "البيت الثاني عشر (الأمن السري والاستخبارات والمؤامرات والأزمات الخفية)",
}

HOUSE_TITLES_CORPORATE = {
    1: "البيت الأول (الهوية المؤسسية والهيكلة التأسيسية والعلامة التجارية)",
    2: "البيت الثاني (السيولة النقدية ورأس المال العامل والإيرادات)",
    3: "البيت الثالث (التسويق والمبيعات والفروع المحلية واللوجستيات)",
    4: "البيت الرابع (المقر الرئيسي والأصول الثابتة والمصانع ومجلس المؤسسين)",
    5: "البيت الخامس (المنتجات الجديدة والبحث والتطوير R&D والامتيازات)",
    6: "البيت السادس (الكوادر والموظفون والتشغيل اليومي والجودة)",
    7: "البيت السابع (الشركاء والاندماجات M&A وكبار العملاء والمنافسون)",
    8: "البيت الثامن (القروض والتمويل الاستثماري والضرائب وإعادة الهيكلة)",
    9: "البيت التاسع (التوسع الدولي والتصدير والقضاء التجاري والتراخيص)",
    10: "البيت العاشر (الإدارة العليا CEO ومجلس الإدارة والسمعة السوقية)",
    11: "البيت الحادي عشر (صافي الأرباح والمساهمون والمستثمرون والتحالفات)",
    12: "البيت الثاني عشر (المخاطر الخفية والأمن السيبراني والفساد الداخلي)",
}


def get_house_titles(gender: str) -> Dict[int, str]:
    if gender == "شركة":
        return HOUSE_TITLES_CORPORATE
    if gender == "دولة":
        return HOUSE_TITLES_STATE
    return HOUSE_TITLES


_EPHE_INITIALIZED = False
_ACTIVE_EPHE_FLAG = swe.FLG_MOSEPH


def _init_swisseph() -> int:
    global _EPHE_INITIALIZED, _ACTIVE_EPHE_FLAG
    if _EPHE_INITIALIZED:
        return _ACTIVE_EPHE_FLAG
    env_path = os.environ.get("SE_EPHE_PATH", "").strip()
    local_ephe = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ephe")
    ephe_path = env_path if env_path else (local_ephe if os.path.isdir(local_ephe) else "")
    swe.set_ephe_path(ephe_path)
    try:
        jd_test = swe.julday(2000, 1, 1, 12.0, swe.GREG_CAL)
        swe.calc_ut(jd_test, swe.SUN, swe.FLG_SWIEPH | swe.FLG_SPEED)
        _ACTIVE_EPHE_FLAG = swe.FLG_SWIEPH
    except Exception:
        _ACTIVE_EPHE_FLAG = swe.FLG_MOSEPH
    _EPHE_INITIALIZED = True
    return _ACTIVE_EPHE_FLAG


def norm_deg(deg: float) -> float:
    return deg % 360.0


def format_deg_min(lon: float) -> str:
    lon = norm_deg(lon)
    sign_idx = int(lon // 30) % 12
    deg_in = lon % 30.0
    d = int(deg_in)
    m = int(round((deg_in - d) * 60))
    if m == 60:
        d += 1
        m = 0
    if d >= 30:
        d = 0
        sign_idx = (sign_idx + 1) % 12
    return f"{d:02d}° {m:02d}' {ZODIAC_SIGNS[sign_idx][0]}"


def format_deg_min_sec(lon: float) -> str:
    lon = norm_deg(lon)
    sign_idx = int(lon // 30) % 12
    deg_in = lon % 30.0
    d = int(deg_in)
    rem_m = (deg_in - d) * 60.0
    m = int(rem_m)
    s = int(round((rem_m - m) * 60.0))
    if s == 60:
        m += 1
        s = 0
    if m == 60:
        d += 1
        m = 0
    if d >= 30:
        d = 0
        sign_idx = (sign_idx + 1) % 12
    return f"{d:02d}° {m:02d}' {s:02d}\" {ZODIAC_SIGNS[sign_idx][0]}"


def whole_sign_house(point_lon: float, asc_lon: float) -> int:
    asc_s = int(norm_deg(asc_lon) // 30) % 12
    pt_s = int(norm_deg(point_lon) // 30) % 12
    return ((pt_s - asc_s) % 12) + 1


def quadrant_house(point_lon: float, cusps: Tuple[float, ...]) -> int:
    pt = norm_deg(point_lon)
    for i in range(12):
        c1 = norm_deg(cusps[i])
        c2 = norm_deg(cusps[(i + 1) % 12])
        if c1 <= c2:
            if c1 <= pt < c2:
                return i + 1
        else:
            if pt >= c1 or pt < c2:
                return i + 1
    return 1


def get_term_ruler(lon: float) -> str:
    sign_idx = int(norm_deg(lon) // 30) % 12
    deg = norm_deg(lon) % 30.0
    for end_deg, ruler in ZODIAC_SIGNS[sign_idx][7]:
        if deg < end_deg:
            return ruler
    return ZODIAC_SIGNS[sign_idx][7][-1][1]


def get_face_ruler(lon: float) -> str:
    sign_idx = int(norm_deg(lon) // 30) % 12
    deg = norm_deg(lon) % 30.0
    face_idx = min(2, int(deg // 10))
    return ZODIAC_SIGNS[sign_idx][8][face_idx]


def dignity_breakdown_at_lon(lon: float, is_diurnal: bool) -> Dict[str, Tuple[int, List[str]]]:
    """حساب أصحاب الحظوظ الخمسة في درجة معينة مع إدراج شريك المثلثة بتوافق تام."""
    sign_idx = int(norm_deg(lon) // 30) % 12
    sign = ZODIAC_SIGNS[sign_idx]
    scores: Dict[str, int] = {pid: 0 for pid in PLANETS_SWE}
    labels: Dict[str, List[str]] = {pid: [] for pid in PLANETS_SWE}

    dom = sign[2]
    scores[dom] += 5
    labels[dom].append("بيت")

    if sign[3]:
        ex = sign[3]
        scores[ex] += 4
        labels[ex].append("شرف")

    trip = sign[4] if is_diurnal else sign[5]
    scores[trip] += 3
    labels[trip].append("مثلثة")

    part_trip = sign[6]
    if part_trip != trip:
        scores[part_trip] += 2
        labels[part_trip].append("شريك مثلثة")

    term = get_term_ruler(lon)
    scores[term] += 2
    labels[term].append("حد")

    face = get_face_ruler(lon)
    scores[face] += 1
    labels[face].append("وجه")

    return {pid: (scores[pid], labels[pid]) for pid in PLANETS_SWE}


def angular_dist(a: float, b: float) -> float:
    d = abs(norm_deg(a) - norm_deg(b))
    return 360.0 - d if d > 180.0 else d


def signed_angular_diff(a: float, b: float) -> float:
    return ((norm_deg(a) - norm_deg(b) + 180.0) % 360.0) - 180.0


def detect_aspect(
    lon1: float,
    lon2: float,
    max_orb: float = 6.0,
    speed1: Optional[float] = None,
    speed2: Optional[float] = None,
) -> Optional[Tuple[str, float, bool, bool]]:
    """كشف أقرب اتصال فلكي (أقل جرم) بدقة، مع دعم معرفة الإقبال والانصراف."""
    dist = angular_dist(lon1, lon2)
    aspects = [
        (0.0, "اقتران", False, False),
        (60.0, "تسديس", False, True),
        (90.0, "تربيع", True, False),
        (120.0, "تثليث", False, True),
        (180.0, "مقابلة", True, False),
    ]
    best: Optional[Tuple[str, float, bool, bool]] = None
    best_orb = max_orb + 1.0
    for target, name, is_hard, is_soft in aspects:
        orb = abs(dist - target)
        if orb <= max_orb and orb < best_orb:
            best_orb = orb
            best = (name, orb, is_hard, is_soft)
    return best


def is_aspect_applying(lon1: float, speed1: float, lon2: float, speed2: float) -> bool:
    """تحديد ما إذا كان الاتصال مقبلاً (Applying) أم منصرفاً (Separating) وفق الحركة الساعية."""
    dt = 1.0 / 24.0
    d_now = angular_dist(lon1, lon2)
    d_next = angular_dist(lon1 + speed1 * dt, lon2 + speed2 * dt)
    for target in (0.0, 60.0, 90.0, 120.0, 180.0):
        if abs(d_now - target) <= 12.0:
            return abs(d_next - target) < abs(d_now - target)
    return False


def essential_dignity(planet_id: str, lon: float, is_diurnal: bool) -> Tuple[int, List[str]]:
    """حساب الحظوظ الذاتية متطابقاً تماماً مع نظام النقاط الخمسة."""
    sign_idx = int(norm_deg(lon) // 30) % 12
    opp_idx = (sign_idx + 6) % 12
    sign = ZODIAC_SIGNS[sign_idx]
    opp_sign = ZODIAC_SIGNS[opp_idx]
    score = 0
    labels = []
    if sign[2] == planet_id:
        score += 5
        labels.append("بيت")
    if sign[3] == planet_id:
        score += 4
        labels.append("شرف")
    trip = sign[4] if is_diurnal else sign[5]
    if trip == planet_id:
        score += 3
        labels.append("مثلثة")
    elif sign[6] == planet_id:
        score += 2
        labels.append("شريك مثلثة")
    if get_term_ruler(lon) == planet_id:
        score += 2
        labels.append("حد")
    if get_face_ruler(lon) == planet_id:
        score += 1
        labels.append("وجه")
    if opp_sign[2] == planet_id:
        score -= 5
        labels.append("وبال")
    if opp_sign[3] == planet_id:
        score -= 4
        labels.append("هبوط")
    if not labels:
        labels.append("غريب")
    return score, labels


def solar_condition(planet_id: str, p_lon: float, sun_lon: float) -> Tuple[str, int]:
    """حساب حال الكوكب من الشمس: صميم القلب (Cazimi) أو الاحتراق (Combust) أو تحت الشعاع."""
    if planet_id == "Sun":
        return "نور ذاتي", 0
    d = angular_dist(p_lon, sun_lon)
    if d <= (17.0 / 60.0):
        return "في صميم القلب (Cazimi)", 3
    if d <= 8.5:
        return "محترق بالشمس", -4
    if d <= 15.0:
        return "تحت الشعاع", -2
    return "مشرّق/مغرّب حرّ", 0


# ==============================================================================
# 4. حسابات Swiss Ephemeris الدقيقة: الإحداثيات، الميل الكلي، المطالع، والاجتماع السابق
# ==============================================================================
def _calc_planet_full(jd_ut: float, swe_id: int) -> Tuple[float, float, float, float]:
    base_flag = _init_swisseph()
    xx = None
    for ephe_flag in (base_flag | swe.FLG_SPEED, swe.FLG_MOSEPH | swe.FLG_SPEED):
        try:
            xx, _ = swe.calc_ut(jd_ut, swe_id, ephe_flag)
            break
        except Exception:
            continue
    if xx is None:
        xx, _ = swe.calc_ut(jd_ut, swe_id, swe.FLG_MOSEPH | swe.FLG_SPEED)
    return norm_deg(xx[0]), float(xx[1]), float(xx[2]), float(xx[3])


def _calc_planet_lon(jd_ut: float, swe_id: int) -> Tuple[float, float]:
    lon, _lat, _dist, spd = _calc_planet_full(jd_ut, swe_id)
    return lon, spd


def get_true_obliquity(jd_ut: float) -> float:
    base_flag = _init_swisseph()
    try:
        xx, _ = swe.calc_ut(jd_ut, swe.ECL_NUT, base_flag)
        return float(xx[0])
    except Exception:
        return 23.4392911


def ecliptic_to_equatorial(lon: float, lat_ecl: float, eps: float) -> Tuple[float, float]:
    res = swe.cotrans((lon, lat_ecl, 1.0), -abs(eps))
    return norm_deg(res[0]), float(res[1])


def oblique_ascension(lon: float, lat_ecl: float, geo_lat: float, eps: float) -> float:
    ra, decl = ecliptic_to_equatorial(lon, lat_ecl, eps)
    safe_phi = max(-66.0, min(66.0, geo_lat))
    tan_prod = math.tan(math.radians(safe_phi)) * math.tan(math.radians(decl))
    tan_prod = max(-0.9999, min(0.9999, tan_prod))
    ad = math.degrees(math.asin(tan_prod))
    return norm_deg(ra - ad)


def oa_to_ecliptic_lon(target_oa: float, geo_lat: float, eps: float) -> float:
    target = norm_deg(target_oa)
    best_lon = target
    best_err = 360.0
    for deg in range(0, 360, 1):
        err = angular_dist(oblique_ascension(float(deg), 0.0, geo_lat, eps), target)
        if err < best_err:
            best_err = err
            best_lon = float(deg)
    step = 0.5
    cur = best_lon
    for _ in range(20):
        candidates = [norm_deg(cur - step), norm_deg(cur), norm_deg(cur + step)]
        errs = [angular_dist(oblique_ascension(c, 0.0, geo_lat, eps), target) for c in candidates]
        min_i = errs.index(min(errs))
        cur = candidates[min_i]
        step *= 0.5
    return norm_deg(cur)


def compute_sun_altitude(jd_ut: float, geo_lon: float, geo_lat: float, sun_lon: float, sun_lat: float) -> float:
    try:
        xin = (sun_lon, sun_lat, 1.0)
        xaz = swe.azalt(jd_ut, swe.ECL2HOR, (geo_lon, geo_lat, 0.0), 1013.25, 15.0, xin)
        return float(xaz[1])
    except Exception:
        return 0.0


def find_prenatal_syzygy(jd_ut: float) -> Dict:
    s_lon, _ = _calc_planet_lon(jd_ut, swe.SUN)
    m_lon, _ = _calc_planet_lon(jd_ut, swe.MOON)
    elong = norm_deg(m_lon - s_lon)
    if elong < 180.0:
        kind = "اجتماع (اقتران نيرين)"
        target = 0.0
        est_days = elong / 12.190749
    else:
        kind = "استقبال (بدر مقابل)"
        target = 180.0
        est_days = (elong - 180.0) / 12.190749

    jd_guess = jd_ut - est_days
    for _ in range(10):
        sl, ss = _calc_planet_lon(jd_guess, swe.SUN)
        ml, ms = _calc_planet_lon(jd_guess, swe.MOON)
        diff = signed_angular_diff(ml - sl, target)
        rel_spd = max(8.0, ms - ss)
        jd_guess -= diff / rel_spd
        if abs(diff) < 1e-5:
            break

    syn_lon, _ = _calc_planet_lon(jd_guess, swe.MOON if target == 180.0 else swe.SUN)
    return {
        "kind": kind,
        "jd_ut": jd_guess,
        "lon": norm_deg(syn_lon),
        "formatted": format_deg_min(syn_lon),
    }


# ==============================================================================
# 5. حساب وقت الميلاد / التأسيس بالخيارات الثلاثة (الساعات والدقائق والثواني)
# ==============================================================================
def _find_jd_for_ascendant(
    birth_date: datetime.date,
    lat: float,
    lon: float,
    utc_offset: float,
    target_asc: float,
) -> float:
    local_midnight_utc = datetime.datetime(birth_date.year, birth_date.month, birth_date.day) - datetime.timedelta(
        hours=utc_offset
    )
    jd0 = swe.julday(
        local_midnight_utc.year,
        local_midnight_utc.month,
        local_midnight_utc.day,
        local_midnight_utc.hour + local_midnight_utc.minute / 60.0 + local_midnight_utc.second / 3600.0,
        swe.GREG_CAL,
    )
    best_jd = jd0 + 0.5
    best_diff = 360.0
    step = 4.0 / (24.0 * 60.0)
    for i in range(361):
        jd = jd0 + i * step
        _, ascmc = swe.houses(jd, lat, lon, b"W")
        diff = angular_dist(ascmc[0], target_asc)
        if diff < best_diff:
            best_diff = diff
            best_jd = jd

    span = 4.0 / (24.0 * 60.0)
    center = best_jd
    for _ in range(14):
        sub_step = span / 4.0
        best_c = center
        best_d = 360.0
        for k in range(-4, 5):
            jd_try = center + k * sub_step
            _, ascmc = swe.houses(jd_try, lat, lon, b"W")
            d = angular_dist(ascmc[0], target_asc)
            if d < best_d:
                best_d = d
                best_c = jd_try
        center = best_c
        span = sub_step
    return center


def resolve_birth_jd_ut(
    birth_date: datetime.date,
    lat: float,
    lon: float,
    utc_offset: float,
    time_mode: str,
    asc_sign_idx: int,
    asc_deg: int,
    asc_min: int,
    asc_sec: int,
    exact_time: datetime.time,
    approx_period: str,
) -> Tuple[float, str, Optional[float]]:
    if time_mode in ("الوقت الدقيق (ساعة : دقيقة : ثانية)", "ساعة ودقيقة ميلاد"):
        local_dt = datetime.datetime.combine(birth_date, exact_time)
        utc_dt = local_dt - datetime.timedelta(hours=utc_offset)
        ut_hour = utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0
        jd_ut = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, ut_hour, swe.GREG_CAL)
        return jd_ut, f"{exact_time.strftime('%H:%M:%S')} (وقت دقيق بالساعة والدقيقة والثانية)", None

    if time_mode == "اختيار الطالع مباشرة":
        deg_clamped = max(0, min(29, int(asc_deg)))
        min_clamped = max(0, min(59, int(asc_min)))
        sec_clamped = max(0, min(59, int(asc_sec)))
        target_asc = norm_deg((asc_sign_idx % 12) * 30.0 + deg_clamped + min_clamped / 60.0 + sec_clamped / 3600.0)
        jd_ut = _find_jd_for_ascendant(birth_date, lat, lon, utc_offset, target_asc)
        _, _, _, ut_h = swe.revjul(jd_ut, swe.GREG_CAL)
        local_h = (ut_h + utc_offset) % 24.0
        hh = int(local_h)
        rem_m = (local_h - hh) * 60.0
        mm = int(rem_m)
        ss = int(round((rem_m - mm) * 60.0))
        if ss == 60:
            mm += 1
            ss = 0
        if mm == 60:
            hh = (hh + 1) % 24
            mm = 0
        return (
            jd_ut,
            f"طالع مختار: {deg_clamped:02d}° {min_clamped:02d}' {sec_clamped:02d}\" {ZODIAC_SIGNS[asc_sign_idx][0]} (الوقت الموافق ≈ {hh:02d}:{mm:02d}:{ss:02d})",
            target_asc,
        )

    local_midnight_utc = datetime.datetime(birth_date.year, birth_date.month, birth_date.day) - datetime.timedelta(
        hours=utc_offset
    )
    jd_start = swe.julday(
        local_midnight_utc.year,
        local_midnight_utc.month,
        local_midnight_utc.day,
        local_midnight_utc.hour + local_midnight_utc.minute / 60.0,
        swe.GREG_CAL,
    )
    geopos = (lon, lat, 0.0)
    ephe_flag = _init_swisseph()

    def _calc_event(flag: int, jd_ref: float, fallback_offset_h: float) -> float:
        for eflag in (ephe_flag, swe.FLG_MOSEPH):
            for call_args in (
                (jd_ref, swe.SUN, flag, geopos, 1013.25, 15.0, eflag),
                (jd_ref, swe.SUN, "", eflag, flag, geopos, 1013.25, 15.0),
            ):
                try:
                    res_flag, tret = swe.rise_trans(*call_args)
                    if res_flag >= 0 and tret and float(tret[0]) > jd_ref - 0.1:
                        return float(tret[0])
                except Exception:
                    continue
        return jd_ref + fallback_offset_h / 24.0

    mtransit_flag = getattr(swe, "CALC_MTRANSIT", getattr(swe, "CALC_MTRANS", 4))
    jd_sunrise = _calc_event(swe.CALC_RISE, jd_start, 6.0)
    jd_noon = _calc_event(mtransit_flag, jd_sunrise, 6.0)
    jd_sunset = _calc_event(swe.CALC_SET, jd_noon, 6.0)
    jd_next_sunrise = _calc_event(swe.CALC_RISE, jd_sunset, 12.0)

    if approx_period in ("مولود من بعد شروق الشمس للظهيرة", "تأسيس صباحي (من شروق الشمس للظهيرة)"):
        jd_mid = (jd_sunrise + jd_noon) / 2.0
    elif approx_period in ("مولود من بعد الظهيرة لغروب الشمس", "تأسيس مسائي مبكر (من الظهيرة لغروب الشمس)"):
        jd_mid = (jd_noon + jd_sunset) / 2.0
    else:
        jd_mid = (jd_sunset + jd_next_sunrise) / 2.0

    _, _, _, ut_h = swe.revjul(jd_mid, swe.GREG_CAL)
    local_h = (ut_h + utc_offset) % 24.0
    hh = int(local_h)
    rem_m = (local_h - hh) * 60.0
    mm = int(rem_m)
    ss = int(round((rem_m - mm) * 60.0))
    if ss == 60:
        mm += 1
        ss = 0
    if mm == 60:
        hh = (hh + 1) % 24
        mm = 0
    return jd_mid, f"{approx_period} (الوسط الفلكي ≈ {hh:02d}:{mm:02d}:{ss:02d})", None


# ==============================================================================
# 6. حساب الخارطة الميلادية / التأسيسية ورسمة دائرة البروج SVG (المظهر الداكن + الورقي)
# ==============================================================================
def compute_natal_chart(
    name: str,
    gender: str,
    city_name: str,
    country_name: str,
    birth_date: datetime.date,
    lat: float,
    lon: float,
    utc_offset: float,
    time_mode: str,
    asc_sign_idx: int,
    asc_deg: int,
    asc_min: int,
    asc_sec: int,
    exact_time: datetime.time,
    approx_period: str,
    tasyir_rate: float = NAIBOD_RATE,
) -> Dict:
    ephe_flag = _init_swisseph()
    safe_lat = max(-89.0, min(89.0, float(lat)))
    safe_lon = float(lon)
    jd_ut, time_display, forced_asc = resolve_birth_jd_ut(
        birth_date, safe_lat, safe_lon, utc_offset,
        time_mode, asc_sign_idx, asc_deg, asc_min, asc_sec, exact_time, approx_period,
    )

    _w_cusps, ascmc = swe.houses(jd_ut, safe_lat, safe_lon, b"W")
    alc_cusps_raw, alc_ascmc = swe.houses(jd_ut, safe_lat, safe_lon, b"B")
    alcabitius_cusps = tuple(norm_deg(c) for c in alc_cusps_raw[:12])

    asc = forced_asc if forced_asc is not None else norm_deg(alc_ascmc[0])
    mc = norm_deg(alc_ascmc[1])
    dsc = norm_deg(asc + 180.0)
    ic = norm_deg(mc + 180.0)
    eps = get_true_obliquity(jd_ut)

    raw_lons: Dict[str, float] = {}
    raw_lats: Dict[str, float] = {}
    raw_speeds: Dict[str, float] = {}
    for pid, (swe_id, *_rest) in PLANETS_SWE.items():
        p_lon, p_lat, _dist, spd = _calc_planet_full(jd_ut, swe_id)
        raw_lons[pid] = p_lon
        raw_lats[pid] = p_lat
        raw_speeds[pid] = spd

    sun_alt = compute_sun_altitude(jd_ut, safe_lon, safe_lat, raw_lons["Sun"], raw_lats["Sun"])
    is_diurnal = sun_alt >= 0.0
    sun_whole_house = whole_sign_house(raw_lons["Sun"], asc)

    planets = {}
    sun_lon_val = raw_lons["Sun"]
    for pid, (_swe_id, name_ar, sym, is_ben, is_mal, *_yrs) in PLANETS_SWE.items():
        p_lon = raw_lons[pid]
        p_lat = raw_lats[pid]
        speed = raw_speeds[pid]
        dig_score, dig_labels = essential_dignity(pid, p_lon, is_diurnal)
        sol_cond, sol_mod = solar_condition(pid, p_lon, sun_lon_val)
        ra, decl = ecliptic_to_equatorial(p_lon, p_lat, eps)
        oa = oblique_ascension(p_lon, p_lat, safe_lat, eps)
        planets[pid] = {
            "id": pid,
            "name_ar": name_ar,
            "symbol": sym,
            "lon": p_lon,
            "lat_ecl": p_lat,
            "ra": ra,
            "decl": decl,
            "oa": oa,
            "formatted": format_deg_min_sec(p_lon),
            "formatted_dm": format_deg_min(p_lon),
            "house": whole_sign_house(p_lon, asc),
            "quad_house": quadrant_house(p_lon, alcabitius_cusps),
            "speed": speed,
            "retro": speed < 0,
            "is_ben": is_ben,
            "is_mal": is_mal,
            "dig_score": dig_score,
            "dig_labels": dig_labels,
            "solar_cond": sol_cond,
            "solar_mod": sol_mod,
        }

    outer_planets = {}
    for pid, (swe_id, name_ar, sym, role) in OUTER_PLANETS_SWE.items():
        p_lon, p_lat, _dist, spd = _calc_planet_full(jd_ut, swe_id)
        ra, decl = ecliptic_to_equatorial(p_lon, p_lat, eps)
        oa = oblique_ascension(p_lon, p_lat, safe_lat, eps)
        outer_planets[pid] = {
            "id": pid,
            "name_ar": name_ar,
            "symbol": sym,
            "lon": p_lon,
            "lat_ecl": p_lat,
            "ra": ra,
            "decl": decl,
            "oa": oa,
            "formatted": format_deg_min_sec(p_lon),
            "formatted_dm": format_deg_min(p_lon),
            "house": whole_sign_house(p_lon, asc),
            "quad_house": quadrant_house(p_lon, alcabitius_cusps),
            "speed": spd,
            "retro": spd < 0,
            "is_ben": False,
            "is_mal": True,
            "is_cutter": True,
            "role": role,
        }

    nn_lon, _nn_lat, _nn_d, nn_spd = _calc_planet_full(jd_ut, swe.MEAN_NODE)
    sn_lon = norm_deg(nn_lon + 180.0)
    nodes = {
        "NorthNode": {
            "id": "NorthNode",
            "name_ar": NODES_LABELS["NorthNode"][0],
            "symbol": NODES_LABELS["NorthNode"][1],
            "lon": nn_lon,
            "formatted": format_deg_min_sec(nn_lon),
            "house": whole_sign_house(nn_lon, asc),
            "quad_house": quadrant_house(nn_lon, alcabitius_cusps),
            "speed": nn_spd,
            "role": NODES_LABELS["NorthNode"][2],
        },
        "SouthNode": {
            "id": "SouthNode",
            "name_ar": NODES_LABELS["SouthNode"][0],
            "symbol": NODES_LABELS["SouthNode"][1],
            "lon": sn_lon,
            "formatted": format_deg_min_sec(sn_lon),
            "house": whole_sign_house(sn_lon, asc),
            "quad_house": quadrant_house(sn_lon, alcabitius_cusps),
            "speed": nn_spd,
            "role": NODES_LABELS["SouthNode"][2],
        },
    }

    sun_lon = planets["Sun"]["lon"]
    moon_lon = planets["Moon"]["lon"]
    merc_lon = planets["Mercury"]["lon"]
    sat_lon = planets["Saturn"]["lon"]
    jup_lon = planets["Jupiter"]["lon"]
    fortune_lon = norm_deg(asc + moon_lon - sun_lon) if is_diurnal else norm_deg(asc + sun_lon - moon_lon)
    spirit_lon = norm_deg(asc + sun_lon - moon_lon) if is_diurnal else norm_deg(asc + moon_lon - sun_lon)
    syzygy = find_prenatal_syzygy(jd_ut)

    lots = {
        "سهم السعادة": {"lon": fortune_lon, "house": whole_sign_house(fortune_lon, asc), "formatted": format_deg_min_sec(fortune_lon), "formula": "الطالع + القمر - الشمس" if is_diurnal else "الطالع + الشمس - القمر"},
        "سهم الغيب (الروح)": {"lon": spirit_lon, "house": whole_sign_house(spirit_lon, asc), "formatted": format_deg_min_sec(spirit_lon), "formula": "الطالع + الشمس - القمر" if is_diurnal else "الطالع + القمر - الشمس"},
        "سهم الطالع": {"lon": asc, "house": 1, "formatted": format_deg_min_sec(asc), "formula": "درجة الطالع الأصلية"},
        "سهم العاشر": {"lon": mc, "house": whole_sign_house(mc, asc), "formatted": format_deg_min_sec(mc), "formula": "درجة وسط السماء (العاشر)"},
        "سهم السابع": {"lon": dsc, "house": 7, "formatted": format_deg_min_sec(dsc), "formula": "درجة الطالع + 180°"},
        "سهم الرابع": {"lon": ic, "house": whole_sign_house(ic, asc), "formatted": format_deg_min_sec(ic), "formula": "درجة وسط السماء + 180°"},
        f"الاجتماع/الاستقبال السابق ({syzygy['kind']})": {"lon": syzygy["lon"], "house": whole_sign_house(syzygy["lon"], asc), "formatted": format_deg_min_sec(syzygy["lon"]), "formula": "درجة النيرين السابقة للتأسيس/الولادة (SAN)"},
    }

    if gender == "شركة":
        corp_trade_lon = norm_deg(asc + fortune_lon - merc_lon)
        corp_gov_lon = norm_deg(asc + sun_lon - sat_lon) if is_diurnal else norm_deg(asc + sat_lon - sun_lon)
        corp_profit_lon = norm_deg(alcabitius_cusps[10] + jup_lon - sun_lon) if is_diurnal else norm_deg(alcabitius_cusps[10] + sun_lon - jup_lon)
        corp_debt_lon = norm_deg(alcabitius_cusps[7] + sat_lon - merc_lon) if is_diurnal else norm_deg(alcabitius_cusps[7] + merc_lon - sat_lon)
        lots.update({
            "سهم التجارة والربحية (للشركات)": {"lon": corp_trade_lon, "house": whole_sign_house(corp_trade_lon, asc), "formatted": format_deg_min_sec(corp_trade_lon), "formula": "الطالع + سهم السعادة - عطارد"},
            "سهم الهيكلة والقيادة التنفيذية": {"lon": corp_gov_lon, "house": whole_sign_house(corp_gov_lon, asc), "formatted": format_deg_min_sec(corp_gov_lon), "formula": "الطالع + الشمس - زحل (نهاراً)"},
            "سهم أرباح المساهمين والعوائد الصافية": {"lon": corp_profit_lon, "house": whole_sign_house(corp_profit_lon, asc), "formatted": format_deg_min_sec(corp_profit_lon), "formula": "رأس الحادي عشر + المشتري - الشمس"},
            "سهم الائتمان والديون والتمويل": {"lon": corp_debt_lon, "house": whole_sign_house(corp_debt_lon, asc), "formatted": format_deg_min_sec(corp_debt_lon), "formula": "رأس الثامن + زحل - عطارد"},
        })

    return {
        "name": name,
        "gender": gender,
        "city_name": city_name,
        "country_name": country_name,
        "lat": safe_lat,
        "lon": safe_lon,
        "birth_date": birth_date,
        "jd_ut": jd_ut,
        "ephe_backend": "Swiss Ephemeris (SWIEPH)" if ephe_flag == swe.FLG_SWIEPH else "Swiss Ephemeris Moshier (MOSEPH)",
        "eps": eps,
        "tasyir_rate": float(tasyir_rate),
        "time_display": time_display,
        "sun_alt": round(sun_alt, 3),
        "sun_whole_house": sun_whole_house,
        "is_diurnal": is_diurnal,
        "asc": asc,
        "asc_oa": oblique_ascension(asc, 0.0, safe_lat, eps),
        "mc": mc,
        "dsc": dsc,
        "ic": ic,
        "alcabitius_cusps": alcabitius_cusps,
        "planets": planets,
        "outer_planets": outer_planets,
        "nodes": nodes,
        "syzygy": syzygy,
        "lots": lots,
    }


def render_zodiac_wheel_svg(
    chart: Dict,
    hyleg: Optional[Dict] = None,
    directed_age: Optional[int] = None,
    dark_theme: bool = True,
) -> str:
    cx, cy = 270.0, 270.0
    r_outer, r_sign, r_house, r_center = 246.0, 202.0, 166.0, 72.0
    asc_sign_idx = int(norm_deg(chart["asc"]) // 30) % 12
    asc_start = asc_sign_idx * 30.0

    def _xy(r: float, ang_deg: float) -> Tuple[float, float]:
        rad = math.radians(ang_deg)
        return cx + r * math.cos(rad), cy - r * math.sin(rad)

    if dark_theme:
        c_bg_outer = "#090F1D"
        c_bg_sign = "#0C1426"
        c_bg_house = "#060B16"
        c_bg_center = "#101A30"
        c_stroke_main = "#E5B869"
        c_stroke_sub = "#334155"
        c_stroke_house = "#1E293B"
        c_line_axis = "#E5B869"
        c_line_minor = "#27354D"
        c_text_main = "#FFFFFF"
        c_text_house = "#FFFFFF"
        c_text_sub = "#FFFFFF"
        c_line_ptr = "#475569"
        c_ben = "#FFFFFF"
        c_mal = "#F87171"
        c_outer = "#C084FC"
        c_outer_line = "#7E22CE"
        c_nn = "#34D399"
        c_sn = "#F87171"
        c_fort = "#34D399"
        c_hyleg = "#FBBF24"
    else:
        c_bg_outer = "#FBF9F5"
        c_bg_sign = "#FFFFFF"
        c_bg_house = "#FFFFFF"
        c_bg_center = "#F3EFE6"
        c_stroke_main = "#1E3A5F"
        c_stroke_sub = "#B8B0A0"
        c_stroke_house = "#E5DFD3"
        c_line_axis = "#1E3A5F"
        c_line_minor = "#DFD8C8"
        c_text_main = "#1C1917"
        c_text_house = "#57534E"
        c_text_sub = "#44403C"
        c_line_ptr = "#D6CEBE"
        c_ben = "#1E3A5F"
        c_mal = "#9A3412"
        c_outer = "#6B21A8"
        c_outer_line = "#E9D5FF"
        c_nn = "#0F766E"
        c_sn = "#B91C1C"
        c_fort = "#14532D"
        c_hyleg = "#B45309"

    parts = [
        '<svg viewBox="0 0 540 540" xmlns="http://www.w3.org/2000/svg" style="max-width:460px;width:100%;height:auto;display:block;margin:auto;font-family:Tahoma,Arial,sans-serif;">',
        f'<circle cx="{cx}" cy="{cy}" r="{r_outer}" fill="{c_bg_outer}" stroke="{c_stroke_main}" stroke-width="1.6"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{r_sign}" fill="{c_bg_sign}" stroke="{c_stroke_sub}" stroke-width="1"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{r_house}" fill="{c_bg_house}" stroke="{c_stroke_house}" stroke-width="1"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{r_center}" fill="{c_bg_center}" stroke="{c_stroke_main}" stroke-width="1.2"/>',
    ]

    for h_off in range(12):
        s_idx = (asc_sign_idx + h_off) % 12
        s_name, s_sym = ZODIAC_SIGNS[s_idx][0], ZODIAC_SIGNS[s_idx][1]
        scr = 180.0 + h_off * 30.0
        mid = scr + 15.0
        x1, y1 = _xy(r_outer, scr)
        x2, y2 = _xy(r_center, scr)
        lx, ly = _xy((r_outer + r_sign) / 2.0, mid)
        hx, hy = _xy((r_sign + r_house) / 2.0, mid)
        stroke = c_line_axis if h_off % 3 == 0 else c_line_minor
        sw = "1.4" if h_off % 3 == 0 else "0.8"
        parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{sw}"/>')
        parts.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" dominant-baseline="central" font-size="11" font-weight="bold" fill="{c_text_main}">{s_sym} {s_name}</text>')
        parts.append(f'<text x="{hx:.1f}" y="{hy:.1f}" text-anchor="middle" dominant-baseline="central" font-size="10.5" fill="{c_text_house}">{h_off + 1}</text>')

    sorted_pids = sorted(chart["planets"].keys(), key=lambda pid: chart["planets"][pid]["lon"])
    placed_angs: List[float] = []
    for pid in sorted_pids:
        p = chart["planets"][pid]
        scr_ang = 180.0 + norm_deg(p["lon"] - asc_start)
        tier = 0
        for prev in placed_angs:
            diff = abs(scr_ang - prev) % 360.0
            if diff > 180.0:
                diff = 360.0 - diff
            if diff < 16.0:
                tier = (tier + 1) % 3
        placed_angs.append(scr_ang)
        dx, dy = _xy(r_sign - 4.0, scr_ang)
        tx, ty = _xy(r_center + 28.0 + tier * 18.0, scr_ang)
        col = c_mal if p["is_mal"] else c_ben
        parts.append(f'<line x1="{dx:.1f}" y1="{dy:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" stroke="{c_line_ptr}" stroke-width="0.9"/>')
        parts.append(f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="3.4" fill="{col}"/>')
        parts.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="middle" dominant-baseline="central" font-size="10" font-weight="bold" fill="{col}">{p["symbol"]} {p["name_ar"]}</text>')

    outer_map = chart.get("outer_planets", {})
    outer_placed: List[float] = []
    for pid in ("Uranus", "Neptune", "Pluto"):
        op = outer_map.get(pid)
        if not op:
            continue
        scr_ang = 180.0 + norm_deg(op["lon"] - asc_start)
        tier = 0
        for prev in outer_placed:
            diff = abs(scr_ang - prev) % 360.0
            if diff > 180.0:
                diff = 360.0 - diff
            if diff < 18.0:
                tier = (tier + 1) % 2
        outer_placed.append(scr_ang)
        dx, dy = _xy(r_house - 3.0, scr_ang)
        tx, ty = _xy(r_house - 18.0 - tier * 15.0, scr_ang)
        parts.append(f'<line x1="{dx:.1f}" y1="{dy:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" stroke="{c_outer_line}" stroke-width="0.9" stroke-dasharray="2 2"/>')
        parts.append(f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="3.6" fill="{c_outer}"/>')
        parts.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="middle" dominant-baseline="central" font-size="9.5" font-weight="bold" fill="{c_outer}">{op["symbol"]} {op["name_ar"]}</text>')

    for nid, n_col in (("NorthNode", c_nn), ("SouthNode", c_sn)):
        nd = chart.get("nodes", {}).get(nid)
        if nd:
            n_ang = 180.0 + norm_deg(nd["lon"] - asc_start)
            nx, ny = _xy(r_house - 6.0, n_ang)
            parts.append(f'<text x="{nx:.1f}" y="{ny:.1f}" text-anchor="middle" dominant-baseline="central" font-size="10.5" font-weight="bold" fill="{n_col}">{nd["symbol"]}</text>')

    fort_ang = 180.0 + norm_deg(chart["lots"]["سهم السعادة"]["lon"] - asc_start)
    fx, fy = _xy(r_house - 34.0, fort_ang)
    parts.append(f'<text x="{fx:.1f}" y="{fy:.1f}" text-anchor="middle" dominant-baseline="central" font-size="9.5" font-weight="bold" fill="{c_fort}">⊗ السعادة</text>')

    if hyleg:
        hy_ang = 180.0 + norm_deg(hyleg["hyleg_lon"] - asc_start)
        hx1, hy1 = _xy(r_sign + 3.0, hy_ang)
        parts.append(f'<circle cx="{hx1:.1f}" cy="{hy1:.1f}" r="4.2" fill="none" stroke="{c_hyleg}" stroke-width="1.8"/>')

    if directed_age is not None and directed_age > 0:
        dir_asc_lon = oa_to_ecliptic_lon(
            chart["asc_oa"] + directed_age * chart.get("tasyir_rate", NAIBOD_RATE),
            chart["lat"],
            chart["eps"],
        )
        d_ang = 180.0 + norm_deg(dir_asc_lon - asc_start)
        px1, py1 = _xy(r_outer + 2.0, d_ang)
        px2, py2 = _xy(r_center, d_ang)
        parts.append(f'<line x1="{px1:.1f}" y1="{py1:.1f}" x2="{px2:.1f}" y2="{py2:.1f}" stroke="{c_hyleg}" stroke-width="1.8" stroke-dasharray="4 3"/>')
        parts.append(f'<circle cx="{px1:.1f}" cy="{py1:.1f}" r="4.5" fill="{c_hyleg}"/>')

    sect_lbl = "خارطة نهارية (شمس فوق الأفق)" if chart["is_diurnal"] else "خارطة ليلية (شمس تحت الأفق)"
    parts.append(f'<text x="{cx}" y="{cy - 14}" text-anchor="middle" font-size="10.5" font-weight="bold" fill="{c_text_main}">{sect_lbl}</text>')
    parts.append(f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" font-size="10.5" fill="{c_text_sub}">{chart["birth_date"]}</text>')
    parts.append(f'<text x="{cx}" y="{cy + 21}" text-anchor="middle" font-size="9.5" fill="{c_text_sub}">{html.escape(chart["city_name"])}</text>')
    parts.append("</svg>")
    return "".join(parts)


# ==============================================================================
# 7. استخراج الهيلاج والكدخداه وقواطع الدرجة (المنهج الكلاسيكي المدقق)
# ==============================================================================
def extract_hyleg_and_alcocoden(chart: Dict) -> Dict:
    hyleg_houses = {1, 7, 9, 10, 11}
    planets = chart["planets"]
    outer_planets = chart.get("outer_planets", {})
    nodes = chart.get("nodes", {})
    asc = chart["asc"]
    fortune = chart["lots"]["سهم السعادة"]
    syzygy = chart["syzygy"]
    syzygy_house = whole_sign_house(syzygy["lon"], asc)
    is_diurnal = chart["is_diurnal"]
    gender = chart.get("gender", "ذكر")

    def _find_alcocoden_for_candidate(cand_type: str, cand_lon: float) -> Optional[Tuple[str, Dict[str, Tuple[int, List[str]]]]]:
        bd = dignity_breakdown_at_lon(cand_lon, is_diurnal)
        ordered = sorted(
            [pid for pid, (sc, _lbls) in bd.items() if sc > 0],
            key=lambda pid: (bd[pid][0], essential_dignity(pid, planets[pid]["lon"], is_diurnal)[0]),
            reverse=True,
        )
        for cand_pid in ordered:
            max_orb = PLANETS_SWE[cand_pid][8]
            if cand_pid == cand_type or detect_aspect(planets[cand_pid]["lon"], cand_lon, max_orb):
                return cand_pid, bd
        return None

    if is_diurnal:
        candidates_order = [
            ("الشمس", "Sun", planets["Sun"]["lon"], planets["Sun"]["house"]),
            ("القمر", "Moon", planets["Moon"]["lon"], planets["Moon"]["house"]),
            ("سهم السعادة", "Fortune", fortune["lon"], fortune["house"]),
            ("الطالع", "Ascendant", asc, 1),
            (f"درجة {syzygy['kind']}", "Syzygy", syzygy["lon"], syzygy_house),
        ]
    else:
        candidates_order = [
            ("القمر", "Moon", planets["Moon"]["lon"], planets["Moon"]["house"]),
            ("الشمس", "Sun", planets["Sun"]["lon"], planets["Sun"]["house"]),
            ("سهم السعادة", "Fortune", fortune["lon"], fortune["house"]),
            ("الطالع", "Ascendant", asc, 1),
            (f"درجة {syzygy['kind']}", "Syzygy", syzygy["lon"], syzygy_house),
        ]

    h_name, h_type, h_lon, h_house = "الطالع", "Ascendant", asc, 1
    alcocoden: Optional[str] = None
    breakdown = dignity_breakdown_at_lon(asc, is_diurnal)
    selection_note = ""

    for cname, ctype, clon, chouse in candidates_order:
        if ctype in ("Sun", "Moon", "Fortune") and chouse not in hyleg_houses:
            continue
        found = _find_alcocoden_for_candidate(ctype, clon)
        if found is not None:
            h_name, h_type, h_lon, h_house = cname, ctype, clon, chouse
            alcocoden, breakdown = found
            selection_note = "مستوفٍ للموضع الهيلاجي ونظر الكدخداه"
            break

    if alcocoden is None:
        h_name, h_type, h_lon, h_house = "الطالع", "Ascendant", asc, 1
        breakdown = dignity_breakdown_at_lon(h_lon, is_diurnal)
        sign_idx = int(norm_deg(h_lon) // 30) % 12
        alcocoden = ZODIAC_SIGNS[sign_idx][2]
        selection_note = "اعتماد الطالع ورب البرج لعدم نظر أصحاب الحظوظ للمرشحين الأوّلين"

    alc = planets[alcocoden]
    alc_score, alc_labels = essential_dignity(alcocoden, alc["lon"], is_diurnal)

    if alc["house"] in {1, 4, 7, 10} and alc_score >= 3 and not alc["retro"] and alc["solar_mod"] >= 0:
        years_kind = "موضع وتد قوي التمكن"
    elif (alc["house"] in {1, 4, 7, 10} and alc_score >= -1) or (alc["house"] in {2, 5, 8, 11} and alc_score >= 0):
        years_kind = "موضع متوسط القوة والاتصال"
    else:
        years_kind = "موضع ساقط أو منتحس الحال"

    observations = [f"الكدخداه ({alc['name_ar']} في البيت {alc['house']}): {years_kind}"]
    if gender == "شركة":
        observations.append(f"الدلالة المؤسسية: {h_name} يضبط استدامة الكيان التجاري، و{alc['name_ar']} يحكم متانة رأس المال والقرار")

    for other_id in ("Jupiter", "Venus", "Saturn", "Mars"):
        if other_id == alcocoden:
            continue
        orb_limit = min(8.0, (PLANET_MOIETIES[alcocoden] + PLANET_MOIETIES[other_id]))
        asp = detect_aspect(alc["lon"], planets[other_id]["lon"], orb_limit)
        if not asp:
            continue
        applying = is_aspect_applying(alc["lon"], alc["speed"], planets[other_id]["lon"], planets[other_id]["speed"])
        app_tag = "مقبل" if applying else "منصرف"
        other_name = planets[other_id]["name_ar"]

        if other_id in ("Jupiter", "Venus") and (asp[0] == "اقتران" or asp[3]):
            observations.append(f"رفد سعيد من {other_name} ({asp[0]} {app_tag})")
        elif other_id in ("Saturn", "Mars") and (asp[0] == "اقتران" or asp[2]):
            observations.append(f"تثبيط نحس من {other_name} ({asp[0]} {app_tag})")

    if alc["retro"]:
        observations.append("الكدخداه راجع في سيره")

    if alc["solar_mod"] != 0:
        observations.append(f"الحال الشمسي للكدخداه: {alc['solar_cond']}")

    for nid, nd in nodes.items():
        asp_n = detect_aspect(nd["lon"], h_lon, 3.0)
        if asp_n and asp_n[0] == "اقتران":
            if nid == "NorthNode":
                observations.append(f"اقتران الرأس بالهيلاج (جرم {asp_n[1]:.2f}°)")
            else:
                observations.append(f"اقتران الذنب القاطع بالهيلاج (جرم {asp_n[1]:.2f}°)")

    hyleg_cutters: List[Dict] = []
    for op_id in ("Uranus", "Neptune", "Pluto"):
        op = outer_planets.get(op_id)
        if not op:
            continue
        asp_h = detect_aspect(op["lon"], h_lon, 3.0)
        if asp_h and (asp_h[0] == "اقتران" or asp_h[2]):
            impact_lbl = "قاطع جيلي مشدد" if asp_h[1] <= 1.2 else "قاطع جيلي مباشر"
            msg = f"قاطع هيلاج جيلي ({op['name_ar']} في {asp_h[0]} مع {h_name} بفارق {asp_h[1]:.2f}°)"
            observations.append(msg)
            hyleg_cutters.append({
                "planet_id": op_id,
                "planet_name": f"{op['symbol']} {op['name_ar']}",
                "target": f"الهيلاج ({h_name})",
                "aspect": asp_h[0],
                "orb": round(asp_h[1], 2),
                "impact_label": impact_lbl,
                "summary": f"{op['name_ar']} يقطع {h_name} بـ{asp_h[0]} (جرم {asp_h[1]:.2f}°)",
            })

        asp_a = detect_aspect(op["lon"], alc["lon"], 2.5)
        if asp_a and (asp_a[0] == "اقتران" or asp_a[2]):
            impact_lbl = "قاطع مؤثر على الكدخداه" if alc_score >= 4 else "قاطع شديد على الكدخداه"
            msg = f"قاطع كدخداه جيلي ({op['name_ar']} في {asp_a[0]} مع {alc['name_ar']} بفارق {asp_a[1]:.2f}°)"
            observations.append(msg)
            hyleg_cutters.append({
                "planet_id": op_id,
                "planet_name": f"{op['symbol']} {op['name_ar']}",
                "target": f"الكدخداه ({alc['name_ar']})",
                "aspect": asp_a[0],
                "orb": round(asp_a[1], 2),
                "impact_label": impact_lbl,
                "summary": f"{op['name_ar']} يقطع الكدخداه ({alc['name_ar']}) بـ{asp_a[0]} (جرم {asp_a[1]:.2f}°)",
            })

    max_tasyir = 120
    hyleg_pts, hyleg_pt_labels = breakdown[alcocoden]
    hyleg_pt_str = "، ".join(hyleg_pt_labels) if hyleg_pt_labels else "رب البرج"
    alc_labels_str = "، ".join(alc_labels)
    cutter_note = f" · قواطع جيلية: {len(hyleg_cutters)}" if hyleg_cutters else " · لا قواطع جيلية نحيسة"
    mechanism_ar = (
        f"{selection_note} · مفاضلة الحظوظ ({hyleg_pts} نقاط في درجة الهيلاج: {hyleg_pt_str}) "
        f"· {years_kind} · {alc_labels_str} ({alc['solar_cond']}){cutter_note}"
    )

    return {
        "hyleg_name": h_name,
        "hyleg_type": h_type,
        "hyleg_lon": h_lon,
        "hyleg_oa": oblique_ascension(h_lon, 0.0, chart["lat"], chart["eps"]),
        "hyleg_formatted": format_deg_min_sec(h_lon),
        "hyleg_house": h_house,
        "alcocoden_id": alcocoden,
        "alcocoden_name": alc["name_ar"],
        "alcocoden_house": alc["house"],
        "years_kind": years_kind,
        "max_tasyir": max_tasyir,
        "alc_labels": alc_labels_str,
        "hyleg_pts": hyleg_pts,
        "hyleg_pt_str": hyleg_pt_str,
        "hyleg_cutters": hyleg_cutters,
        "mechanism_ar": mechanism_ar,
        "observations": observations,
    }


# ==============================================================================
# 8. استخراج الأدلة الـ 100 الكاملة (للأفراد والدول + منظومة الشركات الكاملة)
# ==============================================================================
def _house_ruler(asc_lon: float, h_num: int) -> str:
    asc_sign = int(norm_deg(asc_lon) // 30) % 12
    return ZODIAC_SIGNS[(asc_sign + h_num - 1) % 12][2]


def _house_cusp_lon(chart: Dict, h_num: int) -> float:
    cusps = chart.get("alcabitius_cusps")
    if cusps and len(cusps) >= 12:
        return norm_deg(cusps[h_num - 1])
    asc_sign = int(norm_deg(chart["asc"]) // 30) % 12
    return norm_deg(((asc_sign + h_num - 1) % 12) * 30.0 + (chart["asc"] % 30.0))


def _lot_diff(asc: float, a: float, b: float, is_diurnal: bool) -> float:
    return norm_deg(asc + a - b) if is_diurnal else norm_deg(asc + b - a)


def extract_all_100_significators(chart: Dict, hyleg: Dict) -> List[Dict]:
    asc = chart["asc"]
    mc = chart["mc"]
    dsc = chart["dsc"]
    pl = chart["planets"]
    diurnal = chart["is_diurnal"]
    fort = chart["lots"]["سهم السعادة"]["lon"]
    spirit = chart["lots"]["سهم الغيب (الروح)"]["lon"]
    gender = chart["gender"]

    def p_lon(pid: str) -> float:
        return pl[pid]["lon"]

    def h_cusp(h: int) -> float:
        return _house_cusp_lon(chart, h)

    def r_lon(h: int) -> float:
        return p_lon(_house_ruler(asc, h))

    if gender == "شركة":
        specs = [
            # البيت 1 للشركات (7 أدلة): الهيكلة التأسيسية والهوية والعلامة التجارية
            ("دليل بقاء الشركة وعمرها المؤسسي (الهيلاج والكدخداه)", "البيت 1 · الهيكلة التأسيسية والهوية", 1, "موضع الهيلاج المؤسسي", "درجة الهيلاج المستخرج", hyleg["hyleg_lon"], hyleg["alcocoden_id"]),
            ("دليل الهوية المؤسسية والكيان القانوني والعلامة الأم", "البيت 1 · الهيكلة التأسيسية والهوية", 1, "سهم الطالع المؤسسي", "درجة الطالع الأصلية", asc, None),
            ("دليل الرؤية الاستراتيجية ورسالة الشركة وثقافتها", "البيت 1 · الهيكلة التأسيسية والهوية", 1, "سهم الغيب المؤسسي", "الطالع + الشمس - القمر (نهاراً)", spirit, "Sun" if diurnal else "Mercury"),
            ("دليل البنية التأسيسية والقدرة التنفيذية الأولية", "البيت 1 · الهيكلة التأسيسية والهوية", 1, "سهم البنية التأسيسية", "الطالع + القمر - المريخ", _lot_diff(asc, p_lon("Moon"), p_lon("Mars"), diurnal), "Moon"),
            ("دليل الذكاء التجاري والتقني وسرعة اتخاذ القرار", "البيت 1 · الهيكلة التأسيسية والهوية", 1, "سهم العقل التجاري", "الطالع + عطارد - المريخ", _lot_diff(asc, p_lon("Mercury"), p_lon("Mars"), diurnal), "Mercury"),
            ("دليل السمات التنظيمية وانضباط بيئة العمل", "البيت 1 · الهيكلة التأسيسية والهوية", 1, "سهم الثقافة التنظيمية", "الطالع + القمر - عطارد", _lot_diff(asc, p_lon("Moon"), p_lon("Mercury"), diurnal), None),
            ("دليل الحظ التجاري العام والقبول الابتدائي في السوق", "البيت 1 · الهيكلة التأسيسية والهوية", 1, "سهم السعادة المؤسسي", "الطالع + القمر - الشمس (نهاراً)", fort, "Jupiter"),

            # البيت 2 للشركات (8 أدلة): السيولة النقدية ورأس المال والإيرادات
            ("دليل السيولة النقدية ورأس المال العامل والإيرادات العامة", "البيت 2 · السيولة ورأس المال", 2, "سهم المال والسيولة", "الطالع + رأس الثاني - رب الثاني", norm_deg(asc + h_cusp(2) - r_lon(2)), "Jupiter"),
            ("دليل التدفقات النقدية التشغيلية من النشاط الأساسي", "البيت 2 · السيولة ورأس المال", 2, "سهم التدفق النقدي", "رأس الثاني + القمر - الشمس", _lot_diff(h_cusp(2), p_lon("Moon"), p_lon("Sun"), diurnal), None),
            ("دليل المبيعات والتجارة وسرعة دوران رأس المال", "البيت 2 · السيولة ورأس المال", 2, "سهم التجارة والمبيعات", "الطالع + سهم السعادة - عطارد", norm_deg(asc + fort - p_lon("Mercury")), "Mercury"),
            ("دليل الاحتياطيات النقدية والادخار المؤسسي والمخصصات", "البيت 2 · السيولة ورأس المال", 2, "سهم الاحتياطي المالي", "الطالع + زحل - المشتري", _lot_diff(asc, p_lon("Saturn"), p_lon("Jupiter"), diurnal), "Saturn"),
            ("دليل الأصول المنقولة والمخزون السلعي والمعدات المتداولة", "البيت 2 · السيولة ورأس المال", 2, "سهم المخزون والأصول المنقولة", "الطالع + الزهرة - الشمس", _lot_diff(asc, p_lon("Venus"), p_lon("Sun"), diurnal), "Venus"),
            ("دليل تحصيل الذمم المدينة والمستحقات المالية المتأخرة", "البيت 2 · السيولة ورأس المال", 2, "سهم تحصيل الذمم", "الطالع + المشتري - عطارد", _lot_diff(asc, p_lon("Jupiter"), p_lon("Mercury"), diurnal), None),
            ("دليل المصروفات التشغيلية والتكاليف الثابتة والإنفاق العام", "البيت 2 · السيولة ورأس المال", 2, "سهم النفقات التشغيلية", "الطالع + المريخ - القمر", _lot_diff(asc, p_lon("Mars"), p_lon("Moon"), diurnal), None),
            ("دليل النمو المالي والوفرة والبركة في العوائد", "البيت 2 · السيولة ورأس المال", 2, "سهم النعمة المالية", "الطالع + المشتري - الشمس", _lot_diff(asc, p_lon("Jupiter"), p_lon("Sun"), diurnal), "Jupiter"),

            # البيت 3 للشركات (8 أدلة): التسويق والمبيعات والفروع واللوجستيات
            ("دليل الفروع المحلية والشبكات التوزيعية القريبة", "البيت 3 · التسويق والفروع واللوجستيات", 3, "سهم الفروع المحلية", "الطالع + المشتري - زحل", _lot_diff(asc, p_lon("Jupiter"), p_lon("Saturn"), diurnal), "Mars"),
            ("دليل الحملات التسويقية والعلاقات العامة والترويج", "البيت 3 · التسويق والفروع واللوجستيات", 3, "سهم التسويق والإعلان", "الطالع + الزهرة - القمر", _lot_diff(asc, p_lon("Venus"), p_lon("Moon"), diurnal), "Venus"),
            ("دليل الشركات الشقيقة والتابعة محلياً", "البيت 3 · التسويق والفروع واللوجستيات", 3, "سهم الشركات الشقيقة", "الطالع + عطارد - زحل", _lot_diff(asc, p_lon("Mercury"), p_lon("Saturn"), diurnal), "Mercury"),
            ("دليل وكلاء البيع والموزعين المعتمدين", "البيت 3 · التسويق والفروع واللوجستيات", 3, "سهم الوكلاء والموزعين", "رأس الثالث + المشتري - عطارد", _lot_diff(h_cusp(3), p_lon("Jupiter"), p_lon("Mercury"), diurnal), None),
            ("دليل العقود المحلية القصيرة ومذكرات التفاهم", "البيت 3 · التسويق والفروع واللوجستيات", 3, "سهم العقود المحلية", "رأس الثالث + الشمس - زحل", _lot_diff(h_cusp(3), p_lon("Sun"), p_lon("Saturn"), diurnal), None),
            ("دليل خدمات العملاء والاتصال المؤسسي والإعلام", "البيت 3 · التسويق والفروع واللوجستيات", 3, "سهم الاتصال وخدمة العملاء", "رأس الثالث + القمر - الزهرة", _lot_diff(h_cusp(3), p_lon("Moon"), p_lon("Venus"), diurnal), None),
            ("دليل النقل واللوجستيات وسلاسل التوريد الداخلية", "البيت 3 · التسويق والفروع واللوجستيات", 3, "سهم اللوجستيات والنقل", "الطالع + القمر - عطارد", _lot_diff(asc, p_lon("Moon"), p_lon("Mercury"), diurnal), "Moon"),
            ("دليل البنية الرقمية الداخلية والمراسلات والأنظمة الإدارية", "البيت 3 · التسويق والفروع واللوجستيات", 3, "سهم الأنظمة والمراسلات", "الطالع + عطارد - الشمس", _lot_diff(asc, p_lon("Mercury"), p_lon("Sun"), diurnal), "Mercury"),

            # البيت 4 للشركات (10 أدلة): المقر الرئيسي والأصول الثابتة ومجلس المؤسسين
            ("دليل المؤسس الأكبر ورئيس مجلس التأسيس", "البيت 4 · المقرات والأصول الثابتة والمؤسسون", 4, "سهم المؤسس الأكبر", "الطالع + زحل - الشمس (نهاراً)", _lot_diff(asc, p_lon("Saturn"), p_lon("Sun"), diurnal), "Sun" if diurnal else "Saturn"),
            ("دليل مجلس المؤسسين وجذور الشركة واستقرارها الأساسي", "البيت 4 · المقرات والأصول الثابتة والمؤسسون", 4, "سهم مجلس المؤسسين", "الطالع + رأس الرابع - القمر", norm_deg(asc + h_cusp(4) - p_lon("Moon")), None),
            ("دليل الشركات القابضة والأصول التاريخية الموروثة", "البيت 4 · المقرات والأصول الثابتة والمؤسسون", 4, "سهم الشركة القابضة", "رأس الرابع + زحل - المشتري", _lot_diff(h_cusp(4), p_lon("Saturn"), p_lon("Jupiter"), diurnal), "Saturn"),
            ("دليل الضمانات العقارية والأوقاف والأراضي التأسيسية", "البيت 4 · المقرات والأصول الثابتة والمؤسسون", 4, "سهم الضمانات العقارية", "رأس الرابع + القمر - زحل", _lot_diff(h_cusp(4), p_lon("Moon"), p_lon("Saturn"), diurnal), "Moon"),
            ("دليل الشركاء المؤسسين المساندين والمجلس الاستشاري الأول", "البيت 4 · المقرات والأصول الثابتة والمؤسسون", 4, "سهم الشركاء المؤسسين", "رأس الرابع + الزهرة - المشتري", _lot_diff(h_cusp(4), p_lon("Venus"), p_lon("Jupiter"), diurnal), None),
            ("دليل الموارد الأساسية والمواد الخام ومصادر الإنتاج", "البيت 4 · المقرات والأصول الثابتة والمؤسسون", 4, "سهم المواد الخام", "رأس الرابع + المريخ - الشمس", _lot_diff(h_cusp(4), p_lon("Mars"), p_lon("Sun"), diurnal), "Jupiter"),
            ("دليل الملكية الفكرية وبراءات الاختراع والأرشيف المؤسسي", "البيت 4 · المقرات والأصول الثابتة والمؤسسون", 4, "سهم الملكية الفكرية", "رأس الرابع + الزهرة - عطارد", _lot_diff(h_cusp(4), p_lon("Venus"), p_lon("Mercury"), diurnal), "Venus"),
            ("دليل التوسعات التاريخية والفروع الجذرية القديمة", "البيت 4 · المقرات والأصول الثابتة والمؤسسون", 4, "سهم الأصول الجذرية", "الطالع + زحل - رأس الرابع", norm_deg(asc + p_lon("Saturn") - h_cusp(4)), None),
            ("دليل المقرات الرئيسية والعقارات والمصانع والمستودعات الثابتة", "البيت 4 · المقرات والأصول الثابتة والمؤسسون", 4, "سهم المقرات والمصانع", "الطالع + زحل - القمر", _lot_diff(asc, p_lon("Saturn"), p_lon("Moon"), diurnal), "Saturn"),
            ("دليل عاقبة الشركة واستدامتها المؤسسية على المدى البعيد", "البيت 4 · المقرات والأصول الثابتة والمؤسسون", 4, "سهم الاستدامة والعاقبة", "الطالع + سهم الرابع - رب الرابع", norm_deg(asc + chart["ic"] - r_lon(4)), None),

            # البيت 5 للشركات (10 أدلة): المنتجات والابتكار R&D والامتيازات
            ("دليل المنتجات والخدمات الجديدة وإطلاقات السوق", "البيت 5 · المنتجات والابتكار والامتيازات", 5, "سهم المنتجات الجديدة", "الطالع + زحل - المشتري (نهاراً)", _lot_diff(asc, p_lon("Saturn"), p_lon("Jupiter"), diurnal), "Jupiter"),
            ("دليل المشاريع الريادية وخطوط الإنتاج المبتكرة", "البيت 5 · المنتجات والابتكار والامتيازات", 5, "سهم خطوط الإنتاج", "الطالع + المشتري - المريخ", _lot_diff(asc, p_lon("Jupiter"), p_lon("Mars"), diurnal), "Sun"),
            ("دليل العلامات التجارية الفرعية وحقوق الامتياز (Franchise)", "البيت 5 · المنتجات والابتكار والامتيازات", 5, "سهم حقوق الامتياز", "الطالع + الزهرة - القمر", _lot_diff(asc, p_lon("Venus"), p_lon("Moon"), diurnal), "Venus"),
            ("دليل المنتج الرائد الأول والخدمة المحورية في السوق", "البيت 5 · المنتجات والابتكار والامتيازات", 5, "سهم المنتج الرائد", "رأس الخامس + المشتري - الشمس", _lot_diff(h_cusp(5), p_lon("Jupiter"), p_lon("Sun"), diurnal), None),
            ("دليل الشركات المنبثقة والمشاريع الناشئة التابعة (Spin-offs)", "البيت 5 · المنتجات والابتكار والامتيازات", 5, "سهم الشركات المنبثقة", "رأس التاسع + المشتري - القمر", _lot_diff(h_cusp(9), p_lon("Jupiter"), p_lon("Moon"), diurnal), None),
            ("دليل جاذبية العلامة التجارية وولاء العملاء العاطفي", "البيت 5 · المنتجات والابتكار والامتيازات", 5, "سهم ولاء العملاء", "الطالع + الزهرة - سهم الغيب", norm_deg(asc + p_lon("Venus") - spirit), "Venus"),
            ("دليل الحملات الإعلانية الإبداعية وإبرام عقود الرعاية", "البيت 5 · المنتجات والابتكار والامتيازات", 5, "سهم الرعايات الإعلانية", "رأس الخامس + الزهرة - الشمس", _lot_diff(h_cusp(5), p_lon("Venus"), p_lon("Sun"), diurnal), "Venus"),
            ("دليل التجربة العملائية والرضا عن جودة المنتج", "البيت 5 · المنتجات والابتكار والامتيازات", 5, "سهم جودة التجربة", "الطالع + القمر - الزهرة", _lot_diff(asc, p_lon("Moon"), p_lon("Venus"), diurnal), None),
            ("دليل البحث والتطوير (R&D) والتصميم والابتكار التقني", "البيت 5 · المنتجات والابتكار والامتيازات", 5, "سهم البحث والتطوير", "الطالع + الزهرة - المشتري", _lot_diff(asc, p_lon("Venus"), p_lon("Jupiter"), diurnal), "Mercury"),
            ("دليل العوائد الموسمية والمناسبات التسويقية والمضاربات النشطة", "البيت 5 · المنتجات والابتكار والامتيازات", 5, "سهم العوائد الموسمية", "رأس الخامس + سهم السعادة - الزهرة", norm_deg(h_cusp(5) + fort - p_lon("Venus")), None),

            # البيت 6 للشركات (7 أدلة): الكوادر والموظفون والتشغيل اليومي
            ("دليل الكفاءة التشغيلية والقدرة الإنتاجية اليومية", "البيت 6 · الكوادر والتشغيل اليومي", 6, "سهم الكفاءة التشغيلية", "الطالع + المشتري - المريخ", _lot_diff(asc, p_lon("Jupiter"), p_lon("Mars"), diurnal), "Sun"),
            ("دليل الأعطال الهيكلية المزمنة والاختناقات التنظيمية", "البيت 6 · الكوادر والتشغيل اليومي", 6, "سهم الاختناقات الهيكلية", "الطالع + المريخ - زحل (نهاراً)", _lot_diff(asc, p_lon("Mars"), p_lon("Saturn"), diurnal), "Saturn"),
            ("دليل الأزمات التشغيلية المفاجئة وأعطال الأنظمة والمصانع", "البيت 6 · الكوادر والتشغيل اليومي", 6, "سهم الأعطال الطارئة", "رأس السادس + المريخ - الشمس", _lot_diff(h_cusp(6), p_lon("Mars"), p_lon("Sun"), diurnal), "Mars"),
            ("دليل إرهاق الكوادر والضغط النفسي والاحتراق الوظيفي", "البيت 6 · الكوادر والتشغيل اليومي", 6, "سهم ضغط الكوادر", "الطالع + عطارد - زحل", _lot_diff(asc, p_lon("Mercury"), p_lon("Saturn"), diurnal), "Mercury"),
            ("دليل الإصلاح الإداري وإعادة التأهيل التشغيلي والجودة", "البيت 6 · الكوادر والتشغيل اليومي", 6, "سهم الجودة والإصلاح", "الطالع + القمر - المشتري", _lot_diff(asc, p_lon("Moon"), p_lon("Jupiter"), diurnal), "Jupiter"),
            ("دليل الموظفين التنفيذيين والعمالة اليومية والانضباط الوظيفي", "البيت 6 · الكوادر والتشغيل اليومي", 6, "سهم الكوادر التنفيذية", "رأس السادس + زحل - عطارد", _lot_diff(h_cusp(6), p_lon("Saturn"), p_lon("Mercury"), diurnal), None),
            ("دليل المقاولين الفرعيين ومزودي الخدمات التشغيلية المساندة", "البيت 6 · الكوادر والتشغيل اليومي", 6, "سهم المزودين والمساندة", "الطالع + القمر - رأس السادس", norm_deg(asc + p_lon("Moon") - h_cusp(6)), None),

            # البيت 7 للشركات (7 أدلة): الشركاء والاندماجات والمنافسون الظاهرون
            ("دليل الشركاء الاستراتيجيين والتحالفات التجارية الكبرى", "البيت 7 · الشراكات والاندماجات والمنافسون", 7, "سهم الشراكة الاستراتيجية", "الطالع + الشمس - الزهرة", norm_deg(asc + p_lon("Sun") - p_lon("Venus")), "Sun"),
            ("دليل توقيت إبرام العقود والصفقات والاندماجات (M&A)", "البيت 7 · الشراكات والاندماجات والمنافسون", 7, "سهم الصفقات والاندماج", "رأس السابع + الزهرة - القمر", _lot_diff(h_cusp(7), p_lon("Venus"), p_lon("Moon"), diurnal), None),
            ("دليل استقرار الشراكات التجارية أو فض النزاعات والانفصال", "البيت 7 · الشراكات والاندماجات والمنافسون", 7, "سهم السابع (الغارب التجاري)", "درجة الطالع + 180°", dsc, None),
            ("دليل العملاء الرئيسيين (Key Accounts) وعقود التوريد", "البيت 7 · الشراكات والاندماجات والمنافسون", 7, "سهم كبار العملاء", "رأس السابع + عطارد - المشتري", _lot_diff(h_cusp(7), p_lon("Mercury"), p_lon("Jupiter"), diurnal), "Mercury"),
            ("دليل المنافسين الظاهرين والقضايا التجارية والمحاكمات", "البيت 7 · الشراكات والاندماجات والمنافسون", 7, "سهم المنافسة والقضايا", "رأس السابع + المريخ - زحل", _lot_diff(h_cusp(7), p_lon("Mars"), p_lon("Saturn"), diurnal), "Mars"),
            ("دليل الجهات المتعاقدة مع الشركاء وسلاسل الحلفاء", "البيت 7 · الشراكات والاندماجات والمنافسون", 7, "سهم شبكة الحلفاء", "رأس العاشر + الزهرة - زحل", _lot_diff(h_cusp(10), p_lon("Venus"), p_lon("Saturn"), diurnal), None),
            ("دليل السمعة التعاقدية والمصداقية المباشرة في السوق", "البيت 7 · الشراكات والاندماجات والمنافسون", 7, "سهم القبول السوقي", "رأس السابع + القمر - الشمس", _lot_diff(h_cusp(7), p_lon("Moon"), p_lon("Sun"), diurnal), None),

            # البيت 8 للشركات (9 أدلة): الديون والتمويل والاستحواذ والضرائب
            ("دليل الاستحواذات المالية والأصول المنقولة بالدمج والتركات التجارية", "البيت 8 · التمويل والديون والضرائب", 8, "سهم الاستحواذ المالي", "رأس الثامن + زحل - القمر", norm_deg(h_cusp(8) + p_lon("Saturn") - p_lon("Moon")), "Saturn"),
            ("دليل القروض البنكية والديون والتمويل الائتماني والضرائب", "البيت 8 · التمويل والديون والضرائب", 8, "سهم الائتمان والديون", "رأس الثامن + زحل - عطارد", _lot_diff(h_cusp(8), p_lon("Saturn"), p_lon("Mercury"), diurnal), "Saturn"),
            ("دليل الخسائر الرأسمالية وتآكل الأصول أو الفقد المالي", "البيت 8 · التمويل والديون والضرائب", 8, "سهم الخسارة الرأسمالية", "الطالع + المريخ - سهم السعادة", norm_deg(asc + p_lon("Mars") - fort), "Mars"),
            ("دليل أموال الشركاء والمساهمين وحصص التمويل المشترك", "البيت 8 · التمويل والديون والضرائب", 8, "سهم التمويل المشترك", "رأس الثامن + المشتري - الزهرة", _lot_diff(h_cusp(8), p_lon("Jupiter"), p_lon("Venus"), diurnal), "Jupiter"),
            ("دليل صفقات المخاطرة العالية والمضاربات الجريئة", "البيت 8 · التمويل والديون والضرائب", 8, "سهم المخاطرة الاستثمارية", "الطالع + الزهرة - المريخ", _lot_diff(asc, p_lon("Venus"), p_lon("Mars"), diurnal), "Mars"),
            ("دليل إعادة الهيكلة المالية أو التعثر والانكماش القسري", "البيت 8 · التمويل والديون والضرائب", 8, "سهم إعادة الهيكلة", "الطالع + زحل - المريخ", _lot_diff(asc, p_lon("Saturn"), p_lon("Mars"), diurnal), None),
            ("دليل تصفية الوحدات الخاسرة والعمليات الجراحية الإدارية", "البيت 8 · التمويل والديون والضرائب", 8, "سهم التصفية الإدارية", "رأس الثامن + المريخ - القمر", _lot_diff(h_cusp(8), p_lon("Mars"), p_lon("Moon"), diurnal), "Mars"),
            ("دليل الودائع البنكية والتأمين التجاري والاعتمادات المستندية", "البيت 8 · التمويل والديون والضرائب", 8, "سهم التأمين والاعتمادات", "رأس الثامن + عطارد - القمر", _lot_diff(h_cusp(8), p_lon("Mercury"), p_lon("Moon"), diurnal), None),
            ("دليل الحسابات الحساسة والأسرار المالية والتدقيق الباطني", "البيت 8 · التمويل والديون والضرائب", 8, "سهم التدقيق المالي", "الطالع + سهم الغيب - زحل", norm_deg(asc + spirit - p_lon("Saturn")), None),

            # البيت 9 للشركات (9 أدلة): التوسع الدولي والقانون والتراخيص
            ("دليل التوسع الدولي وفتح الأسواق الإقليمية والعالمية", "البيت 9 · التوسع الدولي والقانون والتراخيص", 9, "سهم التوسع الدولي", "الطالع + رأس التاسع - رب التاسع", norm_deg(asc + h_cusp(9) - r_lon(9)), "Jupiter"),
            ("دليل نقل المقر أو التوسع العابر للحدود والتصدير الخارجي", "البيت 9 · التوسع الدولي والقانون والتراخيص", 9, "سهم التصدير والعبور", "رأس التاسع + القمر - زحل", norm_deg(h_cusp(9) + p_lon("Moon") - p_lon("Saturn")), "Moon"),
            ("دليل التطوير المعرفي والتدريب المؤسسي والأبحاث العليا", "البيت 9 · التوسع الدولي والقانون والتراخيص", 9, "سهم التدريب والأبحاث", "الطالع + المشتري - عطارد", _lot_diff(asc, p_lon("Jupiter"), p_lon("Mercury"), diurnal), "Jupiter"),
            ("دليل الاعتمادات المهنية وشهادات الجودة والمعايير (ISO)", "البيت 9 · التوسع الدولي والقانون والتراخيص", 9, "سهم الجودة والاعتماد", "رأس التاسع + عطارد - الشمس", _lot_diff(h_cusp(9), p_lon("Mercury"), p_lon("Sun"), diurnal), "Mercury"),
            ("دليل الحوكمة الأخلاقية والالتزام بالمبادئ والشفافية", "البيت 9 · التوسع الدولي والقانون والتراخيص", 9, "سهم الحوكمة الأخلاقية", "الطالع + المشتري - القمر", _lot_diff(asc, p_lon("Jupiter"), p_lon("Moon"), diurnal), "Jupiter"),
            ("دليل الشحن البحري والجوي وسلاسل الإمداد الدولية", "البيت 9 · التوسع الدولي والقانون والتراخيص", 9, "سهم الشحن الدولي", "رأس التاسع + زحل - القمر", norm_deg(h_cusp(9) + p_lon("Saturn") - p_lon("Moon")), None),
            ("دليل القضاء التجاري والتشريعات القانونية والتراخيص الرسمية", "البيت 9 · التوسع الدولي والقانون والتراخيص", 9, "سهم القضاء والتراخيص", "رأس التاسع + المشتري - زحل", _lot_diff(h_cusp(9), p_lon("Jupiter"), p_lon("Saturn"), diurnal), None),
            ("دليل الرؤية الاستشرافية والحدس القيادي في قراءة السوق", "البيت 9 · التوسع الدولي والقانون والتراخيص", 9, "سهم الاستشراف السوقي", "رأس التاسع + القمر - الشمس", _lot_diff(h_cusp(9), p_lon("Moon"), p_lon("Sun"), diurnal), "Moon"),
            ("دليل النشر المؤسسي والمعارض العالمية والعلاقات الدولية", "البيت 9 · التوسع الدولي والقانون والتراخيص", 9, "سهم الحضور العالمي", "الطالع + الشمس - عطارد", _lot_diff(asc, p_lon("Sun"), p_lon("Mercury"), diurnal), None),

            # البيت 10 للشركات (9 أدلة): الإدارة العليا والحوكمة والسمعة
            ("دليل النشاط الرئيسي والعمليات القيادية والأداء العام", "البيت 10 · الإدارة العليا والحوكمة والسمعة", 10, "سهم النشاط القيادي (وسط السماء)", "درجة وسط السماء (العاشر)", mc, None),
            ("دليل الإدارة العليا (CEO) ومجلس الإدارة والسلطان التنظيمي", "البيت 10 · الإدارة العليا والحوكمة والسمعة", 10, "سهم الإدارة العليا والسلطان", "الطالع + الشمس - زحل", _lot_diff(asc, p_lon("Sun"), p_lon("Saturn"), diurnal), "Sun"),
            ("دليل الكيان الحاضن أو الشركة الأم والمرجعية التنظيمية", "البيت 10 · الإدارة العليا والحوكمة والسمعة", 10, "سهم الشركة الأم", "الطالع + القمر - الزهرة (نهاراً)", _lot_diff(asc, p_lon("Moon"), p_lon("Venus"), diurnal), "Venus" if diurnal else "Moon"),
            ("دليل العوائد التشغيلية المباشرة من العقود والأنشطة الأساسية", "البيت 10 · الإدارة العليا والحوكمة والسمعة", 10, "سهم العائد التشغيلي", "وسط السماء + المشتري - عطارد", _lot_diff(mc, p_lon("Jupiter"), p_lon("Mercury"), diurnal), "Jupiter"),
            ("دليل المشاريع التوسعية الجديدة وريادة المبادرات القطاعية", "البيت 10 · الإدارة العليا والحوكمة والسمعة", 10, "سهم المبادرات الكبرى", "وسط السماء + المريخ - عطارد", _lot_diff(mc, p_lon("Mars"), p_lon("Mercury"), diurnal), "Mars"),
            ("دليل الصيت التجاري وقوة العلامة والهيبة في السوق", "البيت 10 · الإدارة العليا والحوكمة والسمعة", 10, "سهم السمعة والهيبة", "الطالع + الشمس - المشتري", _lot_diff(asc, p_lon("Sun"), p_lon("Jupiter"), diurnal), "Sun"),
            ("دليل القبول لدى الجهات الرقابية والوزارات وصناع القرار", "البيت 10 · الإدارة العليا والحوكمة والسمعة", 10, "سهم الجهات الرقابية", "وسط السماء + الشمس - المشتري", _lot_diff(mc, p_lon("Sun"), p_lon("Jupiter"), diurnal), None),
            ("دليل تحقيق المستهدفات السنوية ومؤشرات الأداء (KPIs)", "البيت 10 · الإدارة العليا والحوكمة والسمعة", 10, "سهم الإنجاز المؤسسي", "الطالع + سهم السعادة - سهم الغيب", norm_deg(asc + fort - spirit), None),
            ("دليل الاستقرار القيادي أو تغييرات الإدارة التنفيذية العليا", "البيت 10 · الإدارة العليا والحوكمة والسمعة", 10, "سهم الثبات القيادي", "وسط السماء + زحل - القمر", _lot_diff(mc, p_lon("Saturn"), p_lon("Moon"), diurnal), None),

            # البيت 11 للشركات (8 أدلة): صافي الأرباح والمساهمون والمستثمرون
            ("دليل الحلفاء الداعمين في مجتمع الأعمال والشركاء غير التنافسيين", "البيت 11 · صافي الأرباح والمساهمون", 11, "سهم حلفاء الأعمال", "رأس الحادي عشر + القمر - عطارد", _lot_diff(h_cusp(11), p_lon("Moon"), p_lon("Mercury"), diurnal), "Jupiter"),
            ("دليل العلاقات المؤسسية والغرف التجارية والتجمعات الصناعية", "البيت 11 · صافي الأرباح والمساهمون", 11, "سهم الغرف والاتحادات", "رأس الحادي عشر + الزهرة - عطارد", _lot_diff(h_cusp(11), p_lon("Venus"), p_lon("Mercury"), diurnal), "Venus"),
            ("دليل صافي الأرباح التشغيلية والعوائد المحققة (أرباح العاشر)", "البيت 11 · صافي الأرباح والمساهمون", 11, "سهم صافي الأرباح", "رأس الحادي عشر + المشتري - الشمس", _lot_diff(h_cusp(11), p_lon("Jupiter"), p_lon("Sun"), diurnal), "Jupiter"),
            ("دليل أرباح المشاريع الاستثمارية وتوزيعات المساهمين", "البيت 11 · صافي الأرباح والمساهمون", 11, "سهم توزيعات المساهمين", "رأس الحادي عشر + السعادة - رب 11", norm_deg(h_cusp(11) + fort - r_lon(11)), None),
            ("دليل المستثمرين الداعمين ورأس المال الجريء والشفاعات النافعة", "البيت 11 · صافي الأرباح والمساهمون", 11, "سهم المستثمرين الداعمين", "الطالع + المشتري - القمر", _lot_diff(asc, p_lon("Jupiter"), p_lon("Moon"), diurnal), None),
            ("دليل الخطط المستقبلية وتحقيق الأهداف الاستراتيجية الكبرى", "البيت 11 · صافي الأرباح والمساهمون", 11, "سهم المستهدفات الكبرى", "رأس الحادي عشر + الشمس - القمر", _lot_diff(h_cusp(11), p_lon("Sun"), p_lon("Moon"), diurnal), None),
            ("دليل ثقة المساهمين والمستثمرين أو تراجع الثقة في مجلس الإدارة", "البيت 11 · صافي الأرباح والمساهمون", 11, "سهم ثقة المساهمين", "رأس الحادي عشر + عطارد - زحل", _lot_diff(h_cusp(11), p_lon("Mercury"), p_lon("Saturn"), diurnal), None),
            ("دليل اللجان التوجيهية والاتحادات المهنية والعمل التشاركي", "البيت 11 · صافي الأرباح والمساهمون", 11, "سهم اللجان الاستشارية", "رأس الحادي عشر + الزهرة - المشتري", _lot_diff(h_cusp(11), p_lon("Venus"), p_lon("Jupiter"), diurnal), None),

            # البيت 12 للشركات (8 أدلة): المخاطر الخفية والأمن السيبراني والفساد
            ("دليل المنافسين السريين والجهات المتربصة في الخفاء", "البيت 12 · المخاطر الخفية والأمن السيبراني", 12, "سهم المنافس الخفي", "الطالع + زحل - رب الثاني عشر", norm_deg(asc + p_lon("Saturn") - r_lon(12)), "Saturn"),
            ("دليل الاختراقات السيبرانية وتسريب البيانات والاحتيال الخفي", "البيت 12 · المخاطر الخفية والأمن السيبراني", 12, "سهم الخفاء والاختراق السيبراني", "رأس الثاني عشر + القمر - زحل", _lot_diff(h_cusp(12), p_lon("Moon"), p_lon("Saturn"), diurnal), "Saturn"),
            ("دليل المؤامرات الإدارية والفساد الداخلي والوشايات السرية", "البيت 12 · المخاطر الخفية والأمن السيبراني", 12, "سهم الفساد والمكائد الإدارية", "رأس الثاني عشر + عطارد - المريخ", _lot_diff(h_cusp(12), p_lon("Mercury"), p_lon("Mars"), diurnal), "Mars"),
            ("دليل الحسد التجاري وحملات التشويه غير المباشرة", "البيت 12 · المخاطر الخفية والأمن السيبراني", 12, "سهم التشويه الخفي", "رأس الثاني عشر + الزهرة - زحل", _lot_diff(h_cusp(12), p_lon("Venus"), p_lon("Saturn"), diurnal), None),
            ("دليل التجميد الإداري أو العقوبات السرية أو الإغلاق المؤقت", "البيت 12 · المخاطر الخفية والأمن السيبراني", 12, "سهم الحصر والتجميد", "رأس الثاني عشر + زحل - الشمس", _lot_diff(h_cusp(12), p_lon("Saturn"), p_lon("Sun"), diurnal), "Saturn"),
            ("دليل العزلة السوقية والانقطاع عن التحالفات والأسواق", "البيت 12 · المخاطر الخفية والأمن السيبراني", 12, "سهم العزلة السوقية", "رأس الثاني عشر + القمر - الشمس", _lot_diff(h_cusp(12), p_lon("Moon"), p_lon("Sun"), diurnal), None),
            ("دليل الحصانة المؤسسية وإدارة الأزمات والنجاة من الإفلاس", "البيت 12 · المخاطر الخفية والأمن السيبراني", 12, "سهم الحصانة وإدارة الأزمات", "رأس الثاني عشر + المشتري - زحل", _lot_diff(h_cusp(12), p_lon("Jupiter"), p_lon("Saturn"), diurnal), "Jupiter"),
            ("دليل الهدر المالي الخفي والديون المعدومة والتكاليف غير المرئية", "البيت 12 · المخاطر الخفية والأمن السيبراني", 12, "سهم الهدر والديون المعدومة", "رأس الثاني عشر + المريخ - المشتري", _lot_diff(h_cusp(12), p_lon("Mars"), p_lon("Jupiter"), diurnal), None),
        ]
    else:
        specs = [
            # البيت 1 (7 أدلة)
            ("دليل العمر والحياة (الهيلاج والكدخداه)", "البيت 1 · النفس والعمر", 1, "موضع الهيلاج", "درجة الهيلاج المستخرج", hyleg["hyleg_lon"], hyleg["alcocoden_id"]),
            ("دليل النفس والشخصية والهيئة الظاهرة", "البيت 1 · النفس والعمر", 1, "سهم الطالع", "درجة الطالع الأصلية", asc, None),
            ("دليل الروح والعقل والهمة", "البيت 1 · النفس والعمر", 1, "سهم الغيب", "الطالع + الشمس - القمر (نهاراً)", spirit, "Sun" if diurnal else "Mercury"),
            ("دليل البدن والبنية الجسدية", "البيت 1 · النفس والعمر", 1, "سهم البدن", "الطالع + القمر - المريخ", _lot_diff(asc, p_lon("Moon"), p_lon("Mars"), diurnal), "Moon"),
            ("دليل الذكاء وسرعة البديهة والنطق", "البيت 1 · النفس والعمر", 1, "سهم العقل والفهم", "الطالع + عطارد - المريخ", _lot_diff(asc, p_lon("Mercury"), p_lon("Mars"), diurnal), "Mercury"),
            ("دليل المزاج والطباع النفسية", "البيت 1 · النفس والعمر", 1, "سهم الأخلاق", "الطالع + القمر - عطارد", _lot_diff(asc, p_lon("Moon"), p_lon("Mercury"), diurnal), None),
            ("دليل السعادة العامة والإقبال في الدنيا", "البيت 1 · النفس والعمر", 1, "سهم السعادة", "الطالع + القمر - الشمس (نهاراً)", fort, "Jupiter"),

            # البيت 2 (8 أدلة)
            ("دليل المال العام والثروة والرزق", "البيت 2 · المال والرزق", 2, "سهم المال", "الطالع + رأس الثاني - رب الثاني", norm_deg(asc + h_cusp(2) - r_lon(2)), "Jupiter"),
            ("دليل الكسب من الجهد الشخصي", "البيت 2 · المال والرزق", 2, "سهم السعادة في الثاني", "رأس الثاني + القمر - الشمس", _lot_diff(h_cusp(2), p_lon("Moon"), p_lon("Sun"), diurnal), None),
            ("دليل التجارة والربح السريع", "البيت 2 · المال والرزق", 2, "سهم التجارة", "الطالع + سهم السعادة - عطارد", norm_deg(asc + fort - p_lon("Mercury")), "Mercury"),
            ("دليل الادخار وحفظ المال", "البيت 2 · المال والرزق", 2, "سهم الادخار", "الطالع + زحل - المشتري", _lot_diff(asc, p_lon("Saturn"), p_lon("Jupiter"), diurnal), "Saturn"),
            ("دليل الممتلكات المنقولة والذهب والمقتنيات", "البيت 2 · المال والرزق", 2, "سهم المعادن والمقتنيات", "الطالع + الزهرة - الشمس", _lot_diff(asc, p_lon("Venus"), p_lon("Sun"), diurnal), "Venus"),
            ("دليل استرداد الحقوق والمستحقات المالية", "البيت 2 · المال والرزق", 2, "سهم الاسترداد", "الطالع + المشتري - عطارد", _lot_diff(asc, p_lon("Jupiter"), p_lon("Mercury"), diurnal), None),
            ("دليل الإنفاق والالتزامات المعيشية", "البيت 2 · المال والرزق", 2, "سهم الكفاف", "الطالع + المريخ - القمر", _lot_diff(asc, p_lon("Mars"), p_lon("Moon"), diurnal), None),
            ("دليل البركة المالية وتيسير الأرزاق", "البيت 2 · المال والرزق", 2, "سهم النعمة", "الطالع + المشتري - الشمس", _lot_diff(asc, p_lon("Jupiter"), p_lon("Sun"), diurnal), "Jupiter"),

            # البيت 3 (8 أدلة)
            ("دليل الإخوة الذكور الأشقاء (قرابة الدرجة الثانية)", "البيت 3 · الإخوة والأقارب", 3, "سهم الإخوة", "الطالع + المشتري - زحل", _lot_diff(asc, p_lon("Jupiter"), p_lon("Saturn"), diurnal), "Mars"),
            ("دليل الأخوات الإناث (قرابة الدرجة الثانية)", "البيت 3 · الإخوة والأقارب", 3, "سهم الأخوات", "الطالع + الزهرة - القمر", _lot_diff(asc, p_lon("Venus"), p_lon("Moon"), diurnal), "Venus"),
            ("دليل الإخوة غير الأشقاء (من الأب أو الأم)", "البيت 3 · الإخوة والأقارب", 3, "سهم الإخوة غير الأشقاء", "الطالع + عطارد - زحل", _lot_diff(asc, p_lon("Mercury"), p_lon("Saturn"), diurnal), "Mercury"),
            ("دليل أبناء الإخوة والأخوات (قرابة الدرجة الثالثة)", "البيت 3 · الإخوة والأقارب", 3, "سهم أبناء الإخوة", "رأس الثالث + المشتري - عطارد", _lot_diff(h_cusp(3), p_lon("Jupiter"), p_lon("Mercury"), diurnal), None),
            ("دليل أبناء الأعمام والعمات (قرابة الدرجة الرابعة)", "البيت 3 · الإخوة والأقارب", 3, "سهم أبناء العمومة", "رأس الثالث + الشمس - زحل", _lot_diff(h_cusp(3), p_lon("Sun"), p_lon("Saturn"), diurnal), None),
            ("دليل أبناء الأخوال والخالات (قرابة الدرجة الرابعة)", "البيت 3 · الإخوة والأقارب", 3, "سهم أبناء الخؤولة", "رأس الثالث + القمر - الزهرة", _lot_diff(h_cusp(3), p_lon("Moon"), p_lon("Venus"), diurnal), None),
            ("دليل الجيران والمحيط القريب والتنقلات القصيرة", "البيت 3 · الإخوة والأقارب", 3, "سهم التنقلات القريبة", "الطالع + القمر - عطارد", _lot_diff(asc, p_lon("Moon"), p_lon("Mercury"), diurnal), "Moon"),
            ("دليل التعليم الأساسي والكتابة والمراسلات", "البيت 3 · الإخوة والأقارب", 3, "سهم العلم الابتدائي", "الطالع + عطارد - الشمس", _lot_diff(asc, p_lon("Mercury"), p_lon("Sun"), diurnal), "Mercury"),

            # البيت 4 (10 أدلة)
            ("دليل الأب (قرابة دم من الدرجة الأولى)", "البيت 4 · الأب والأهل والعقار", 4, "سهم الأب", "الطالع + زحل - الشمس (نهاراً)", _lot_diff(asc, p_lon("Saturn"), p_lon("Sun"), diurnal), "Sun" if diurnal else "Saturn"),
            ("دليل الأهل وعصبة النسب وصلة الدم العامة", "البيت 4 · الأب والأهل والعقار", 4, "سهم العشيرة والنسب", "الطالع + رأس الرابع - القمر", norm_deg(asc + h_cusp(4) - p_lon("Moon")), None),
            ("دليل الجد من جهة الأب (قرابة الدرجة الثانية)", "البيت 4 · الأب والأهل والعقار", 4, "سهم الجد للأب", "رأس الرابع + زحل - المشتري", _lot_diff(h_cusp(4), p_lon("Saturn"), p_lon("Jupiter"), diurnal), "Saturn"),
            ("دليل الجدة من جهة الأب (قرابة الدرجة الثانية)", "البيت 4 · الأب والأهل والعقار", 4, "سهم الجدة للأب", "رأس الرابع + القمر - زحل", _lot_diff(h_cusp(4), p_lon("Moon"), p_lon("Saturn"), diurnal), "Moon"),
            ("دليل الجد والجدة من جهة الأم (قرابة الدرجة الثانية)", "البيت 4 · الأب والأهل والعقار", 4, "سهم أجداد الأم", "رأس الرابع + الزهرة - المشتري", _lot_diff(h_cusp(4), p_lon("Venus"), p_lon("Jupiter"), diurnal), None),
            ("دليل الأعمام والعمات (قرابة دم الدرجة الثالثة)", "البيت 4 · الأب والأهل والعقار", 4, "سهم الأعمام والعمات", "رأس الرابع + المريخ - الشمس", _lot_diff(h_cusp(4), p_lon("Mars"), p_lon("Sun"), diurnal), "Jupiter"),
            ("دليل الأخوال والخالات (قرابة دم الدرجة الثالثة)", "البيت 4 · الأب والأهل والعقار", 4, "سهم الأخوال والخالات", "رأس الرابع + الزهرة - عطارد", _lot_diff(h_cusp(4), p_lon("Venus"), p_lon("Mercury"), diurnal), "Venus"),
            ("دليل الأجداد الأعلين وفروع قرابة الدرجة الرابعة بالدم", "البيت 4 · الأب والأهل والعقار", 4, "سهم الأصول البعيدة", "الطالع + زحل - رأس الرابع", norm_deg(asc + p_lon("Saturn") - h_cusp(4)), None),
            ("دليل العقارات والأراضي والبيوت والملك الثابت", "البيت 4 · الأب والأهل والعقار", 4, "سهم العقار والضياع", "الطالع + زحل - القمر", _lot_diff(asc, p_lon("Saturn"), p_lon("Moon"), diurnal), "Saturn"),
            ("دليل الوطن الأم وعاقبة الأمور وخاتمة العمر", "البيت 4 · الأب والأهل والعقار", 4, "سهم العاقبة", "الطالع + سهم الرابع - رب الرابع", norm_deg(asc + chart["ic"] - r_lon(4)), None),

            # البيت 5 (10 أدلة)
            ("دليل الأولاد العام والذرية والإنجاب", "البيت 5 · الأولاد والعشيق", 5, "سهم الأولاد", "الطالع + زحل - المشتري (نهاراً)", _lot_diff(asc, p_lon("Saturn"), p_lon("Jupiter"), diurnal), "Jupiter"),
            ("دليل الأولاد الذكور (الأبناء)", "البيت 5 · الأولاد والعشيق", 5, "سهم الأبناء الذكور", "الطالع + المشتري - المريخ", _lot_diff(asc, p_lon("Jupiter"), p_lon("Mars"), diurnal), "Sun"),
            ("دليل الأولاد الإناث (البنات)", "البيت 5 · الأولاد والعشيق", 5, "سهم البنات الإناث", "الطالع + الزهرة - القمر", _lot_diff(asc, p_lon("Venus"), p_lon("Moon"), diurnal), "Venus"),
            ("دليل الولد البكر وأحواله", "البيت 5 · الأولاد والعشيق", 5, "سهم الولد الأول", "رأس الخامس + المشتري - الشمس", _lot_diff(h_cusp(5), p_lon("Jupiter"), p_lon("Sun"), diurnal), None),
            ("دليل الأحفاد وذرية الأبناء (قرابة الدرجة الثانية)", "البيت 5 · الأولاد والعشيق", 5, "سهم الأحفاد", "رأس التاسع + المشتري - القمر", _lot_diff(h_cusp(9), p_lon("Jupiter"), p_lon("Moon"), diurnal), None),
            ("دليل العشيق / الحبيب والعلاقات العاطفية", "البيت 5 · الأولاد والعشيق", 5, "سهم الحب والعشق", "الطالع + الزهرة - سهم الغيب", norm_deg(asc + p_lon("Venus") - spirit), "Venus"),
            ("دليل الخطوبة وبدايات الارتباط العاطفي", "البيت 5 · الأولاد والعشيق", 5, "سهم المودة والخطوبة", "رأس الخامس + الزهرة - الشمس", _lot_diff(h_cusp(5), p_lon("Venus"), p_lon("Sun"), diurnal), "Venus"),
            ("دليل الوفاق العاطفي والإخلاص في العشق", "البيت 5 · الأولاد والعشيق", 5, "سهم الألفة", "الطالع + القمر - الزهرة", _lot_diff(asc, p_lon("Moon"), p_lon("Venus"), diurnal), None),
            ("دليل الهوايات والإبداع والفنون والمسرات", "البيت 5 · الأولاد والعشيق", 5, "سهم السرور", "الطالع + الزهرة - المشتري", _lot_diff(asc, p_lon("Venus"), p_lon("Jupiter"), diurnal), None),
            ("دليل الولائم والمناسبات السعيدة والهدايا", "البيت 5 · الأولاد والعشيق", 5, "سهم الأفراح", "رأس الخامس + سهم السعادة - الزهرة", norm_deg(h_cusp(5) + fort - p_lon("Venus")), None),

            # البيت 6 (7 أدلة)
            ("دليل الصحة العامة ومقاومة البدن", "البيت 6 · الصحة والمرض", 6, "سهم الصحة والسلامة", "الطالع + المشتري - المريخ", _lot_diff(asc, p_lon("Jupiter"), p_lon("Mars"), diurnal), "Sun"),
            ("دليل الأمراض المزمنة والعلل الباطنية", "البيت 6 · الصحة والمرض", 6, "سهم المرض المزمن", "الطالع + المريخ - زحل (نهاراً)", _lot_diff(asc, p_lon("Mars"), p_lon("Saturn"), diurnal), "Saturn"),
            ("دليل الأمراض الحادة والحميات والجروح", "البيت 6 · الصحة والمرض", 6, "سهم العلل الحادة", "رأس السادس + المريخ - الشمس", _lot_diff(h_cusp(6), p_lon("Mars"), p_lon("Sun"), diurnal), "Mars"),
            ("دليل الصحة النفسية والقلق والأعصاب", "البيت 6 · الصحة والمرض", 6, "سهم النفس والوسواس", "الطالع + عطارد - زحل", _lot_diff(asc, p_lon("Mercury"), p_lon("Saturn"), diurnal), "Mercury"),
            ("دليل الشفاء والاستجابة للعلاج والدواء", "البيت 6 · الصحة والمرض", 6, "سهم الدواء والشفاء", "الطالع + القمر - المشتري", _lot_diff(asc, p_lon("Moon"), p_lon("Jupiter"), diurnal), "Jupiter"),
            ("دليل العمل الروتيني اليومي والالتزام المهني", "البيت 6 · الصحة والمرض", 6, "سهم الكدح والخدمة", "رأس السادس + زحل - عطارد", _lot_diff(h_cusp(6), p_lon("Saturn"), p_lon("Mercury"), diurnal), None),
            ("دليل المرؤوسين والعمال والموظفين التابعين", "البيت 6 · الصحة والمرض", 6, "سهم الخدم والأتباع", "الطالع + القمر - رأس السادس", norm_deg(asc + p_lon("Moon") - h_cusp(6)), None),

            # البيت 7 (7 أدلة)
            ("دليل الزوج / الزوجة (القرين الأساسي أو المعاهدات الدولية)", "البيت 7 · الزواج والشراكات", 7, "سهم الزواج والشراكة", "الطالع + الزهرة - زحل (أو الشمس للأنثى والدولة)", norm_deg(asc + p_lon("Venus") - p_lon("Saturn")) if gender == "ذكر" else norm_deg(asc + p_lon("Sun") - p_lon("Venus")), "Venus" if gender == "ذكر" else "Sun"),
            ("دليل توقيت الزواج وعقد القران", "البيت 7 · الزواج والشراكات", 7, "سهم عقد النكاح", "رأس السابع + الزهرة - القمر", _lot_diff(h_cusp(7), p_lon("Venus"), p_lon("Moon"), diurnal), None),
            ("دليل استقرار الحياة الزوجية أو الخلاف والطلاق", "البيت 7 · الزواج والشراكات", 7, "سهم السابع (الغارب)", "درجة الطالع + 180°", dsc, None),
            ("دليل الشراكات التجارية والعقود والصفقات", "البيت 7 · الزواج والشراكات", 7, "سهم الشراكة", "رأس السابع + عطارد - المشتري", _lot_diff(h_cusp(7), p_lon("Mercury"), p_lon("Jupiter"), diurnal), "Mercury"),
            ("دليل الخصوم الظاهرين والمحاكمات والدعاوى", "البيت 7 · الزواج والشراكات", 7, "سهم الخصومة الظاهرة", "رأس السابع + المريخ - زحل", _lot_diff(h_cusp(7), p_lon("Mars"), p_lon("Saturn"), diurnal), "Mars"),
            ("دليل أهل الزوج / الزوجة والأصهار", "البيت 7 · الزواج والشراكات", 7, "سهم الأصهار", "رأس العاشر + الزهرة - زحل", _lot_diff(h_cusp(10), p_lon("Venus"), p_lon("Saturn"), diurnal), None),
            ("دليل السمعة لدى العامة والقبول عند الناس", "البيت 7 · الزواج والشراكات", 7, "سهم القبول العام", "رأس السابع + القمر - الشمس", _lot_diff(h_cusp(7), p_lon("Moon"), p_lon("Sun"), diurnal), None),

            # البيت 8 (9 أدلة)
            ("دليل الميراث والتركات والوصايا", "البيت 8 · الميراث والديون والجنس", 8, "سهم الميراث", "رأس الثامن + زحل - القمر", norm_deg(h_cusp(8) + p_lon("Saturn") - p_lon("Moon")), "Saturn"),
            ("دليل الديون والقروض والالتزامات المالية", "البيت 8 · الميراث والديون والجنس", 8, "سهم الدين والالتزام", "رأس الثامن + زحل - عطارد", _lot_diff(h_cusp(8), p_lon("Saturn"), p_lon("Mercury"), diurnal), "Saturn"),
            ("دليل الفقد والخسارة المادية أو المعنوية", "البيت 8 · الميراث والديون والجنس", 8, "سهم الفقد والضياع", "الطالع + المريخ - سهم السعادة", norm_deg(asc + p_lon("Mars") - fort), "Mars"),
            ("دليل أموال الزوج / الزوجة والشريك", "البيت 8 · الميراث والديون والجنس", 8, "سهم مال الشريك", "رأس الثامن + المشتري - الزهرة", _lot_diff(h_cusp(8), p_lon("Jupiter"), p_lon("Venus"), diurnal), "Jupiter"),
            ("دليل الجنس والعلاقة الحميمة والشهوة", "البيت 8 · الميراث والديون والجنس", 8, "سهم الشهوة واللقاء الحميم", "الطالع + الزهرة - المريخ", _lot_diff(asc, p_lon("Venus"), p_lon("Mars"), diurnal), "Mars"),
            ("دليل الأزمات الكبرى والشدائد والنجاة منها", "البيت 8 · الميراث والديون والجنس", 8, "سهم الشدة والقطع", "الطالع + زحل - المريخ", _lot_diff(asc, p_lon("Saturn"), p_lon("Mars"), diurnal), None),
            ("دليل الجراحة والعمليات الطبية الخطرة", "البيت 8 · الميراث والديون والجنس", 8, "سهم المبضع والجراحة", "رأس الثامن + المريخ - القمر", _lot_diff(h_cusp(8), p_lon("Mars"), p_lon("Moon"), diurnal), "Mars"),
            ("دليل الودائع والتأمين والأموال المشتركة", "البيت 8 · الميراث والديون والجنس", 8, "سهم الأمانات والودائع", "رأس الثامن + عطارد - القمر", _lot_diff(h_cusp(8), p_lon("Mercury"), p_lon("Moon"), diurnal), None),
            ("دليل الأسرار العميقة والعلوم الباطنية", "البيت 8 · الميراث والديون والجنس", 8, "سهم الخفايا والباطن", "الطالع + سهم الغيب - زحل", norm_deg(asc + spirit - p_lon("Saturn")), None),

            # البيت 9 (9 أدلة)
            ("دليل السفر البعيد والأسفار الخارجية", "البيت 9 · السفر والهجرة والجامعة", 9, "سهم السفر البعيد", "الطالع + رأس التاسع - رب التاسع", norm_deg(asc + h_cusp(9) - r_lon(9)), "Jupiter"),
            ("دليل الهجرة والاستقرار في بلاد الغربة", "البيت 9 · السفر والهجرة والجامعة", 9, "سهم الهجرة والانتقال", "رأس التاسع + القمر - زحل", norm_deg(h_cusp(9) + p_lon("Moon") - p_lon("Saturn")), "Moon"),
            ("دليل التعليم الجامعي والدراسات العليا", "البيت 9 · السفر والهجرة والجامعة", 9, "سهم العلم العالي والجامعة", "الطالع + المشتري - عطارد", _lot_diff(asc, p_lon("Jupiter"), p_lon("Mercury"), diurnal), "Jupiter"),
            ("دليل الشهادات الأكاديمية والتخصص الدقيق", "البيت 9 · السفر والهجرة والجامعة", 9, "سهم الحكمة والمعرفة", "رأس التاسع + عطارد - الشمس", _lot_diff(h_cusp(9), p_lon("Mercury"), p_lon("Sun"), diurnal), "Mercury"),
            ("دليل الدين والتقوى والروحانية والفقه", "البيت 9 · السفر والهجرة والجامعة", 9, "سهم الدين والعبادة", "الطالع + المشتري - القمر", _lot_diff(asc, p_lon("Jupiter"), p_lon("Moon"), diurnal), "Jupiter"),
            ("دليل السفر البحري والجوي والرحلات العابرة", "البيت 9 · السفر والهجرة والجامعة", 9, "سهم الأسفار البحرية", "رأس التاسع + زحل - القمر", norm_deg(h_cusp(9) + p_lon("Saturn") - p_lon("Moon")), None),
            ("دليل القضاء والقوانين والتوثيق الرسمي", "البيت 9 · السفر والهجرة والجامعة", 9, "سهم العدل والقضاء", "رأس التاسع + المشتري - زحل", _lot_diff(h_cusp(9), p_lon("Jupiter"), p_lon("Saturn"), diurnal), None),
            ("دليل الرؤيا الصادقة والحدس والإلهام", "البيت 9 · السفر والهجرة والجامعة", 9, "سهم الرؤيا والإلهام", "رأس التاسع + القمر - الشمس", _lot_diff(h_cusp(9), p_lon("Moon"), p_lon("Sun"), diurnal), "Moon"),
            ("دليل التأليف والنشر والبعثات الخارجية", "البيت 9 · السفر والهجرة والجامعة", 9, "سهم الذكر البعيد والنشر", "الطالع + الشمس - عطارد", _lot_diff(asc, p_lon("Sun"), p_lon("Mercury"), diurnal), None),

            # البيت 10 (9 أدلة)
            ("دليل العمل والمهنة والمسار الوظيفي", "البيت 10 · العمل والأم والسلطان", 10, "سهم العمل والصناعة", "درجة وسط السماء (العاشر)", mc, None),
            ("دليل المنصب والسلطان والترقية والقيادة", "البيت 10 · العمل والأم والسلطان", 10, "سهم السلطان والجاه", "الطالع + الشمس - زحل", _lot_diff(asc, p_lon("Sun"), p_lon("Saturn"), diurnal), "Sun"),
            ("دليل الأم (قرابة دم من الدرجة الأولى)", "البيت 10 · العمل والأم والسلطان", 10, "سهم الأم", "الطالع + القمر - الزهرة (نهاراً)", _lot_diff(asc, p_lon("Moon"), p_lon("Venus"), diurnal), "Venus" if diurnal else "Moon"),
            ("دليل مال الوظيفة والراتب والدخل المهني", "البيت 10 · العمل والأم والسلطان", 10, "سهم رزق الوظيفة", "وسط السماء + المشتري - عطارد", _lot_diff(mc, p_lon("Jupiter"), p_lon("Mercury"), diurnal), "Jupiter"),
            ("دليل المشاريع الخاصة وريادة الأعمال", "البيت 10 · العمل والأم والسلطان", 10, "سهم المشاريع والتجارة الحرة", "وسط السماء + المريخ - عطارد", _lot_diff(mc, p_lon("Mars"), p_lon("Mercury"), diurnal), "Mars"),
            ("دليل السمعة المهنية والصيت والشهرة", "البيت 10 · العمل والأم والسلطان", 10, "سهم الصيت والشرف", "الطالع + الشمس - المشتري", _lot_diff(asc, p_lon("Sun"), p_lon("Jupiter"), diurnal), "Sun"),
            ("دليل القبول عند الحكام والمدراء وأصحاب النفوذ", "البيت 10 · العمل والأم والسلطان", 10, "سهم الرؤساء", "وسط السماء + الشمس - المشتري", _lot_diff(mc, p_lon("Sun"), p_lon("Jupiter"), diurnal), None),
            ("دليل التوفيق في المهام والمسؤوليات العليا", "البيت 10 · العمل والأم والسلطان", 10, "سهم النجاح", "الطالع + سهم السعادة - سهم الغيب", norm_deg(asc + fort - spirit), None),
            ("دليل الاستمرارية الوظيفية أو التغيير المهني", "البيت 10 · العمل والأم والسلطان", 10, "سهم الثبات المهني", "وسط السماء + زحل - القمر", _lot_diff(mc, p_lon("Saturn"), p_lon("Moon"), diurnal), None),

            # البيت 11 (8 أدلة)
            ("دليل الأصدقاء المخلصين والرفقة الطيبة", "البيت 11 · الأصدقاء والمجتمع وأرباح المشاريع", 11, "سهم الأصدقاء", "رأس الحادي عشر + القمر - عطارد", _lot_diff(h_cusp(11), p_lon("Moon"), p_lon("Mercury"), diurnal), "Jupiter"),
            ("دليل العلاقات الاجتماعية والشبكات العامة", "البيت 11 · الأصدقاء والمجتمع وأرباح المشاريع", 11, "سهم المعاشرة والمجتمع", "رأس الحادي عشر + الزهرة - عطارد", _lot_diff(h_cusp(11), p_lon("Venus"), p_lon("Mercury"), diurnal), "Venus"),
            ("دليل أرباح الوظيفة والمكافآت والعوائد", "البيت 11 · الأصدقاء والمجتمع وأرباح المشاريع", 11, "سهم عوائد العمل", "رأس الحادي عشر + المشتري - الشمس", _lot_diff(h_cusp(11), p_lon("Jupiter"), p_lon("Sun"), diurnal), "Jupiter"),
            ("دليل أرباح المشاريع الخاصة والاستثمارات", "البيت 11 · الأصدقاء والمجتمع وأرباح المشاريع", 11, "سهم ربح المشاريع", "رأس الحادي عشر + السعادة - رب 11", norm_deg(h_cusp(11) + fort - r_lon(11)), None),
            ("دليل الداعمين والأولياء والشفاعات النافعة", "البيت 11 · الأصدقاء والمجتمع وأرباح المشاريع", 11, "سهم الشفاعة والدعم", "الطالع + المشتري - القمر", _lot_diff(asc, p_lon("Jupiter"), p_lon("Moon"), diurnal), None),
            ("دليل الآمال والطموحات وتحقق الأمنيات", "البيت 11 · الأصدقاء والمجتمع وأرباح المشاريع", 11, "سهم الرجاء والأمنيات", "رأس الحادي عشر + الشمس - القمر", _lot_diff(h_cusp(11), p_lon("Sun"), p_lon("Moon"), diurnal), None),
            ("دليل الوفاء في الصداقات أو الغدر من المعارف", "البيت 11 · الأصدقاء والمجتمع وأرباح المشاريع", 11, "سهم الثقة", "رأس الحادي عشر + عطارد - زحل", _lot_diff(h_cusp(11), p_lon("Mercury"), p_lon("Saturn"), diurnal), None),
            ("دليل النوادي والجمعيات والعمل الجماعي", "البيت 11 · الأصدقاء والمجتمع وأرباح المشاريع", 11, "سهم الجماعة", "رأس الحادي عشر + الزهرة - المشتري", _lot_diff(h_cusp(11), p_lon("Venus"), p_lon("Jupiter"), diurnal), None),

            # البيت 12 (8 أدلة)
            ("دليل الأعداء السريين والمتربصين بالخفاء", "البيت 12 · الأعداء السريون والسحرة والمؤامرات", 12, "سهم الأعداء الخفيين", "الطالع + زحل - رب الثاني عشر", norm_deg(asc + p_lon("Saturn") - r_lon(12)), "Saturn"),
            ("دليل السحرة والروحانيين المؤذين بالخفاء", "البيت 12 · الأعداء السريون والسحرة والمؤامرات", 12, "سهم الخفاء والسحر والأذى الباطني", "رأس الثاني عشر + القمر - زحل", _lot_diff(h_cusp(12), p_lon("Moon"), p_lon("Saturn"), diurnal), "Saturn"),
            ("دليل المؤامرات والمكائد والوشاية السرية", "البيت 12 · الأعداء السريون والسحرة والمؤامرات", 12, "سهم المكائد والدسائس", "رأس الثاني عشر + عطارد - المريخ", _lot_diff(h_cusp(12), p_lon("Mercury"), p_lon("Mars"), diurnal), "Mars"),
            ("دليل الحسد والعين والضغائن الخفية", "البيت 12 · الأعداء السريون والسحرة والمؤامرات", 12, "سهم الحسد", "رأس الثاني عشر + الزهرة - زحل", _lot_diff(h_cusp(12), p_lon("Venus"), p_lon("Saturn"), diurnal), None),
            ("دليل العزلة والخلوة والمستشفيات والسجون", "البيت 12 · الأعداء السريون والسحرة والمؤامرات", 12, "سهم الحصر والعزلة", "رأس الثاني عشر + زحل - الشمس", _lot_diff(h_cusp(12), p_lon("Saturn"), p_lon("Sun"), diurnal), "Saturn"),
            ("دليل الغربة الطويلة والانقطاع عن الأهل", "البيت 12 · الأعداء السريون والسحرة والمؤامرات", 12, "سهم الاغتراب", "رأس الثاني عشر + القمر - الشمس", _lot_diff(h_cusp(12), p_lon("Moon"), p_lon("Sun"), diurnal), None),
            ("دليل النجاة من الشدائد والستر الإلهي من كيد الأعداء", "البيت 12 · الأعداء السريون والسحرة والمؤامرات", 12, "سهم الحصن والوقاية", "رأس الثاني عشر + المشتري - زحل", _lot_diff(h_cusp(12), p_lon("Jupiter"), p_lon("Saturn"), diurnal), "Jupiter"),
            ("دليل الخسائر الخفية والتبذير غير المرئي", "البيت 12 · الأعداء السريون والسحرة والمؤامرات", 12, "سهم النقص الخفي", "رأس الثاني عشر + المريخ - المشتري", _lot_diff(h_cusp(12), p_lon("Mars"), p_lon("Jupiter"), diurnal), None),
        ]

    result: List[Dict] = []
    for idx, (title, category, h_num, lot_name, lot_formula, lot_lon, forced_pid) in enumerate(specs, start=1):
        ruler_id = _house_ruler(asc, h_num)
        inside = [pid for pid, p in pl.items() if p["house"] == h_num]
        inside.sort(key=lambda pid: pl[pid]["dig_score"], reverse=True)
        primary_id = forced_pid or (inside[0] if inside else ruler_id)
        p_obj = pl[primary_id]
        sc, lbls = essential_dignity(primary_id, p_obj["lon"], diurnal)
        if sc >= 4 and not p_obj["retro"] and p_obj["solar_mod"] >= 0:
            verdict = "دليل قوي وسعيد في موضعه"
        elif sc >= 1 and not p_obj["retro"]:
            verdict = "دليل معتدل ومستقر"
        elif p_obj["solar_mod"] <= -4:
            verdict = "دليل محترق بالشمس يحتاج إلى وقاية"
        elif sc >= 0 and p_obj["retro"]:
            verdict = "دليل متقلب بسبب التراجع"
        elif sc <= -4:
            verdict = "دليل منتكس يحتاج إلى حذر وتدبير"
        else:
            verdict = "دليل ضعيف أو غريب الحظوظ"

        result.append(
            {
                "index": idx,
                "title": title,
                "category": category,
                "house": h_num,
                "primary_id": primary_id,
                "primary_name": p_obj["name_ar"],
                "primary_house": p_obj["house"],
                "primary_lon": p_obj["lon"],
                "primary_oa": p_obj["oa"],
                "primary_formatted": p_obj["formatted"],
                "ruler_name": pl[ruler_id]["name_ar"],
                "lot_name": lot_name,
                "lot_formula": lot_formula,
                "lot_lon": lot_lon,
                "lot_oa": oblique_ascension(lot_lon, 0.0, chart["lat"], chart["eps"]),
                "lot_formatted": format_deg_min(lot_lon),
                "lot_house": whole_sign_house(lot_lon, asc),
                "dig_score": sc,
                "dig_labels": "، ".join(lbls),
                "verdict": verdict,
            }
        )
    return result


# ==============================================================================
# 9. محرك التسيير بمطالع البلد + العبور الفلكي الحقيقي (للأفراد والدول والشركات)
# ==============================================================================
DOMAIN_TEMPLATES = [
    ("health_acute", "negative", 1, 120, 43, "وعكة صحية حادة أو إرهاق جسدي أو عارض طارئ", "الصحة والبدن", "مؤشر على حرارة أو إصابة عابرة أو ضعف مناعة يستدعي عناية طبية ووقاية."),
    ("health_chronic", "negative", 1, 120, 42, "تراجع في الحيوية أو عارض صحي باطني يحتاج متابعة", "الصحة والبدن", "ثقل في البدن أو تعب مزمن يظهر أثره عند اقتران زحل أو القواطع الجيلية بدليل الصحة."),
    ("father_concern", "negative", 1, 75, 24, "ظرف دقيق يمس الأب أو تراجع في أحواله الصحية أو المهنية", "الأهل (الدرجة الأولى)", "ضغط فلكي على دليل الأب يوجب الانتباه لصحته وأحواله المعيشية."),
    ("mother_concern", "negative", 1, 80, 78, "متاعب أو وعكة تخص الأم أو انشغال بالأسرة", "الأهل (الدرجة الأولى)", "اتصال نحيس بدليل الأم أو سهمها يثير قلقاً أسرياً أو حاجة لرعايتها."),
    ("siblings_friction", "negative", 1, 120, 16, "خلاف أو قطيعة أو ظرف صعب يخص أحد الإخوة أو الأخوات", "الإخوة والأقارب", "توتر في بيت الإخوة قد ينتج عن سوء تفاهم أو أزمة يمر بها أحدهم."),
    ("relatives_blood", "negative", 1, 120, 25, "أزمة عائلية أو فقد أو خلاف بين الأقارب بصلة الدم (الدرجة 1-4)", "الأهل والأقارب", "تأثر دليل العشيرة والنسب والأجداد والأعمام والأخوال بعبور ثقيل وتسيير ضاغط."),
    ("school_travel_short", "negative", 1, 25, 23, "تعثر دراسي أو صعوبة في التكيف التعليمي أو الانتقال المدرسي", "التعليم والمحيط القريب", "ضغط على دليل عطارد والبيت الثالث يسبب تشتتاً أو تغييراً مفاجئاً في الدراسة."),
    ("family_home_change", "negative", 1, 120, 32, "اضطراب في السكن أو انتقال عائلي قسري أو متاعب عقارية", "السكن والعقار", "اهتزاز استقرار البيت الرابع يدل على تغيير مسكن بغير رغبة أو أعطال ومصاريف سكنية."),
    ("secret_envy_occult", "negative", 1, 120, 94, "تعرّض لأذى خفي أو حسد شديد أو مكيدة من أعداء سريين", "الأعداء السريون والخفاء", "انكشاف تسيير الثاني عشر نحو النحوس والقواطع الجيلية يشير لعداوات مستترة أو أذى باطني."),
    ("conspiracy_betrayal", "negative", 1, 120, 95, "وشاية أو مؤامرة خفية أو خذلان من شخص موثوق", "الأعداء السريون والخفاء", "حذر واجب من الثقة المفرطة أو إفشاء الأسرار، إذ تنشط المكائد الخفية في هذه الفترة."),
    ("wealth_loss", "negative", 1, 120, 8, "ضائقة مالية أو خسارة مقتنيات أو تراجع في الموارد المعيشية", "المال والرزق", "تراجع السيولة أو نفقات طارئة ترهق الميزانية الشخصية أو العائلية."),
    ("psychological_stress", "negative", 1, 120, 44, "ضغط نفسي وعصبي أو عزلة وقلق داخلي حاد", "الصحة النفسية", "عبور زحل أو تسيير عطارد نحو القواطع يثير القلق والأرق والحاجة إلى السكينة."),
    ("marriage_crisis", "negative", 16, 120, 50, "خلافات زوجية حادة أو تهديد بالانفصال أو فتور في الشراكة", "الزواج والشراكة", "نحوسة تسيير السابع أو سهم الزواج مع عبور المريخ/زحل/أورانوس توجب الحكمة لتفادي القطيعة."),
    ("lover_heartbreak", "negative", 16, 55, 39, "خيبة عاطفية أو فراق حبيب أو توتر في علاقة ارتباط", "العاطفة والعشق", "انقباض دليل العاطفة والزهرة يشير إلى خذلان عاطفي أو تباعد القلوب."),
    ("career_crisis", "negative", 18, 90, 76, "أزمة مهنية أو فقدان وظيفة أو صراع مع الرؤساء في العمل", "العمل والمنصب", "تسيير وسط السماء والعاشر نحو النحوس ينذر بضغوط وظيفية أو اضطرار لترك عمل."),
    ("debt_loss_eighth", "negative", 18, 120, 56, "تراكم ديون أو التزامات مالية ثقيلة أو نزاع على ميراث", "الديون والمواريث", "انفعال البيت الثامن ينذر بديون ضاغطة أو بطء في تحصيل حق موروث أو مشترك."),
    ("children_worry", "negative", 20, 120, 34, "قلق يخص الأولاد (ذكوراً أو إناثاً) في صحتهم أو مسارهم", "الأولاد والذرية", "تأثر دليل الأبناء يتطلب مضاعفة الرعاية الصحية والتربوية للأبناء في هذه السنة."),
    ("higher_ed_travel_delay", "negative", 16, 120, 65, "عرقلة في سفر بعيد أو معاملة هجرة أو تعثر في دراسة جامعية", "السفر والهجرة والجامعة", "تراجع أو تربيع لدليل البيت التاسع يبطئ إجراءات السفر أو الامتحانات العليا."),
    ("friends_betrayal", "negative", 16, 120, 91, "فتور في العلاقات الاجتماعية أو خصومة مع صديق أو شريك مشروع", "الأصدقاء والمجتمع", "توتر الحادي عشر يحذر من الكفالات المالية للأصدقاء أو الاعتماد على وعود غير موثقة."),
    ("surgery_crisis", "negative", 16, 120, 61, "تداخل جراحي أو أزمة مفاجئة أو خسارة مالية غير متوقعة", "الأزمات والفقد", "اقتران المريخ أو القواطع الجيلية بالثامن يستدعي الحذر في القيادة والالتزام بالفحوصات الوقائية."),
    ("pos_child_growth", "positive", 1, 15, 7, "نمو بدني سليم وإقبال سعيد وبشارة خير في المحيط الأسري", "النشأة والسعادة", "سعادة سهم السعادة والطالع تبشر بعام مريح للطفل وانفراج لرزق أسرته."),
    ("pos_early_learning", "positive", 1, 15, 23, "تفتح ذهني وتفوق مبكر في النطق والتعلم الأساسي", "التعليم المبكر", "اتصال السعود بعطارد والبيت الثالث يدعم النباهة وسرعة الاستيعاب والتميّز المدرسي."),
    ("pos_family_harmony", "positive", 1, 15, 25, "رعاية أسرية وافرة وتقارب دافئ مع الوالدين والإخوة", "الأسرة والرعاية", "دعم السعود لدليل الأهل والبيت الرابع يعزز الاستقرار المنزلي والحماية العائلية."),
    ("pos_child_protection", "positive", 1, 15, 45, "تحسّن صحي ملحوظ وتعافٍ وحفظ من العوارض البدنية", "الصحة والحفظ", "سعادة دليل الشفاء وسهم الصحة تمنح مناعة جيدة وعافية في سنوات النشأة."),
    ("pos_marriage", "positive", 17, 120, 49, "زواج مبارك أو عقد قران واستقرار عاطفي وأسري", "الزواج والارتباط", "اتصال المشتري أو الزهرة بسهم الزواج ودليل السابع يفتح باب الارتباط الرسمي والوفاق."),
    ("pos_romance", "positive", 16, 65, 40, "خطوبة سعيدة أو بداية قصة حب صادقة وانسجام وجداني", "العاطفة والخطوبة", "سعادة دليل الحب والعشيق تمنح قبولاً عاطفياً ولحظات مودة ومصاهرة طيبة."),
    ("pos_career_rise", "positive", 19, 95, 77, "ترقية وظيفية رفيعة أو نيل منصب قيادي وعلو في المكانة", "العمل والمنصب", "بلوغ تسيير العاشر لمقارنات السعود وعبور المشتري الداعم يرفع الشأن والسلطان المهني."),
    ("pos_job_project_income", "positive", 18, 120, 79, "زيادة في الدخل من الوظيفة أو انطلاق مشروع تجاري رابح", "مال الوظيفة والمشاريع", "تظافر حظوظ العاشر والحادي عشر يثمر عن علاوات ومكاسب مالية من العمل أو المشاريع."),
    ("pos_wealth_fortune", "positive", 18, 120, 8, "انفراجة مالية كبرى وتحسن ملموس في الثروة والرزق", "المال والرزق", "سعادة سهم السعادة والبيت الثاني تجلب تدفقاً مالياً وسداداً للالتزامات ووفرة."),
    ("pos_real_estate", "positive", 21, 120, 32, "تملك منزل أو عقار جديد أو تأسيس استقرار سكني مريح", "العقار والسكن", "اتصال السعود بسهم العقار والبيت الرابع ييسر شراء بيت أو أرض أو ترميم السكن."),
    ("pos_university_degree", "positive", 16, 60, 66, "تفوق أكاديمي أو قبول جامعي مرموق أو نيل شهادة عليا", "التعليم الجامعي", "دعم المشتري وعطارد للبيت التاسع يفتح آفاق التخرج والتفوق والبعثات العلمية."),
    ("pos_migration_travel", "positive", 18, 120, 65, "سفر ميمون أو نجاح إجراءات هجرة واستقرار في وجهة جديدة", "السفر والهجرة", "انفتاح دلالات التاسع والقمر والمشتري يسهل الحصول على تأشيرة أو انتقال مثمر للخارج."),
    ("pos_children_birth", "positive", 20, 120, 34, "بشارة إنجاب مولود أو نجاح باهر ومفرح للأبناء والأحفاد", "الأولاد والذرية", "سعادة دليل الخامس وسهم الأولاد تبشر بقدوم ذرية مباركة أو تفوق يفرح القلب."),
    ("pos_inheritance_partner_wealth", "positive", 22, 120, 58, "حصول على مال غير متوقع عبر ميراث أو شراكة أو تحسن مال الزوج", "أموال الشريك والمواريث", "سعادة دليل الثامن بعبور المشتري تمنح دعماً مالياً من الشريك أو استلام مستحقات وميراث."),
    ("pos_social_allies", "positive", 16, 120, 85, "دعم قوي من أصدقاء نافذين وتوسع مثمر في العلاقات الاجتماعية", "الأصدقاء والمجتمع", "نشاط البيت الحادي عشر يجمع حولك أوفياء وشفاعات تفتح أبواب الفرص والنجاح."),
    ("pos_victory_protection", "positive", 16, 120, 99, "انتصار على الخصوم وانكشاف المكائد وشفاء وتحصين روحي وصحي", "الحصانة والشفاء", "اتصال المشتري بدليل النجاة والصحة يبدد الأذى الخفي ويعيد العافية والسكينة."),
]

MUNDANE_TEMPLATES = [
    ("m_neg_people_unrest", "negative", 1, 120, 2, "احتقان شعبي وتراجع في الرضى العام وضغوط اجتماعية داخلية", "الشعب والرأي العام", "نحوسة تسيير الطالع والقمر (دليل العامة) تنذر باضطرابات اجتماعية أو مطالب معيشية متصاعدة لدى الشعب."),
    ("m_neg_people_health", "negative", 1, 120, 42, "أزمات صحية عامة أو إجهاد مجتمعي وهجرة كفاءات للخارج", "الشعب والصحة العامة", "ضغط فلكي على دليل السادس والقمر يثير متاعب صحية عامة أو نزوحاً سكانياً وقلقاً في أوساط المواطنين."),
    ("m_neg_security_border", "negative", 1, 120, 52, "توترات أمنية خارجية أو تهديدات حدودية واستنزاف دفاعي", "الأمن والسيادة", "تسيير السابع والمريخ وزحل نحو القواطع الجيلية يشير إلى احتكاكات حدودية أو أزمات أمنية وعسكرية خارجية."),
    ("m_neg_security_internal", "negative", 1, 120, 95, "نشاط مكائد خفية واختراقات استخباراتية أو اضطراب أمني داخلي", "الأمن الداخلي والاستقرار", "اقتران النحوس بدليل الثاني عشر والسادس يكشف مؤامرات مستترة أو محاولات لزعزعة السلم والأمن الداخلي."),
    ("m_neg_economy_recession", "negative", 1, 120, 8, "انكماش اقتصادي وتراجع في الإيرادات العامة أو ضغط على العملة", "الاقتصاد والمالية", "توتر البيت الثاني وسهم المال بعبور زحل/بلوتو ينذر بتباطؤ اقتصادي وتراجع في التدفقات الاستثمارية والاحتياطي."),
    ("m_neg_economy_debt", "negative", 1, 120, 56, "تضخم المديونية السيادية وأعباء الفوائد أو عجز في الموازنة", "الاقتصاد والديون", "انفعال البيت الثامن (بيت الديون والمصارف) يحذر من أزمات تمويلية أو شروط ائتمانية صعبة تضغط على الخزانة."),
    ("m_neg_living_cost", "negative", 1, 120, 14, "غلاء حاد في الأسعار وارتفاع كلفة المعيشة وتآكل القدرة الشرائية", "المعيشة والأسعار", "اقتران المريخ أو القواطع بدليل الكفاف والإنفاق العام يرفع أسعار الغذاء والوقود ويثقل كاهل الأسر."),
    ("m_neg_living_housing", "negative", 1, 120, 32, "أزمة سكن وخدمات عامة أو تقلبات مناخية تضر بالزراعة والأرض", "المعيشة والأراضي والخدمات", "ضغط فلكي على البيت الرابع (أرض الدولة ومساكنها) يسبب أعطالاً في البنية التحتية أو شحاً في الموارد المعيشية."),

    ("m_pos_people_unity", "positive", 1, 120, 7, "تلاحم شعبي وارتفاع الروح المعنوية الوطنية وتحسن الثقة العامة", "الشعب والرأي العام", "سعادة الطالع وسهم السعادة والقمر تبشر باستقرار اجتماعي ورضا شعبي وتكاتف مجتمعي مثمر."),
    ("m_pos_people_welfare", "positive", 1, 120, 84, "ازدهار برامج الرعاية الاجتماعية والتعليمية ونهضة ثقافية للشعب", "الشعب والتنمية", "دعم المشتري والزهرة للبيت الحادي عشر والتاسع يرفع مستوى التعليم والصحة ويكرم الكفاءات الوطنية."),
    ("m_pos_security_peace", "positive", 1, 120, 99, "استتباب الأمن الداخلي وردع الأخطار وكشف المؤامرات قبل وقوعها", "الأمن والاستقرار", "تحصّن دليل الحادي عشر والثاني عشر بعبور السعود يفرض هيبة أمنية هادئة ويصون الاستقرار العام للدولة."),
    ("m_pos_security_alliances", "positive", 1, 120, 77, "اتفاقيات سلام ومعاهدات دفاعية وتوازن استراتيجي يصون الحدود", "الأمن والدبلوماسية", "اتصال الشمس والمشتري بوسط السماء والسابع يعزز مكانة الدولة دولياً ويثمر تحالفات تحفظ السيادة والأمان."),
    ("m_pos_economy_boom", "positive", 1, 120, 15, "نمو اقتصادي قوي وتدفق استثمارات كبرى وازدهار الأسواق", "الاقتصاد والمالية", "اتصال السعود بسهم النعمة والمال والبيت الثاني يفتح دورة رواج تجاري وتحسن مؤشرات الناتج المحلي والعملة."),
    ("m_pos_economy_revenue", "positive", 1, 120, 86, "فائض مالي وتوسع في المشاريع الإنتاجية والصناعية الوطنية", "الاقتصاد والإنتاج", "سعادة دليل العاشر والحادي عشر تبشر بنهضة صناعية وتصديرية وعوائد مجزية ترفد الخزينة العامة."),
    ("m_pos_living_prosperity", "positive", 1, 120, 32, "وفرة في الغذاء والسلع وتحسن في جودة السكن والخدمات العامة", "المعيشة والرفاهية", "اتصال المشتري والزهرة بالبيت الرابع والقمر يجلب خصباً زراعياً وتطويراً في الإسكان والمرافق الحيوية."),
    ("m_pos_living_income", "positive", 1, 120, 79, "تحسن ملموس في مستوى معيشة الأسر وزيادة الأجور وتوفر الوظائف", "المعيشة والدخل", "تظافر دلالات العاشر والثاني يدعم القوة الشرائية للمواطنين ويوسع فرص العمل الكريم والاستقرار المعيشي."),
]

# قوالب تنجيم الشركات والمؤسسات التجارية (1–120 سنة من تأسيس الشركة)
CORPORATE_TEMPLATES = [
    # الأحداث السلبية للشركات
    ("c_neg_cashflow_crunch", "negative", 1, 120, 8, "أزمة سيولة نقدية وتراجع في التدفقات والمبيعات التشغيلية", "المالية والسيولة", "ضغط تسيير البيت الثاني وسهم السيولة مع عبور زحل/القواطع يستدعي ضبط النفقات وتأمين احتياطي نقدي."),
    ("c_neg_opex_burden", "negative", 1, 120, 14, "تضخم التكاليف التشغيلية والنفقات الثابتة وتآكل الهوامش", "المالية والتكاليف", "اتصال المريخ أو النحوس بدليل المصروفات يرفع كلفة التشغيل واللوجستيات ويضغط على التدفق اليومي."),
    ("c_neg_debt_credit", "negative", 1, 120, 59, "ضغط القروض البنكية والالتزامات الائتمانية والأعباء الضريبية", "الديون والتمويل", "انفعال البيت الثامن وسهم الائتمان يحذر من التوسع بالاقتراض أو تشدد شروط البنوك والممولين."),
    ("c_neg_restructuring", "negative", 1, 120, 63, "إعادة هيكلة مالية قسرية أو تعثر في جولة تمويل وتصفية وحدات", "الهيكلة والتمويل", "عبور بلوتو أو زحل بالثامن والعاشر يفرض تقليصاً هيكلياً أو بيع أصول غير منتجة لإعادة التوازن."),
    ("c_neg_board_conflict", "negative", 1, 120, 77, "صراع قيادي في مجلس الإدارة أو اهتزاز في الهيكلة الإدارية العليا", "الهيكلة والإدارة العليا", "نحوسة تسيير وسط السماء ودليل الإدارة العليا تنذر بخلافات في الحوكمة أو تغييرات قيادية مفاجئة."),
    ("c_neg_leadership_turnover", "negative", 1, 120, 84, "استقالات في القيادات التنفيذية أو تعثّر في تحقيق مؤشرات الأداء", "الهيكلة والحوكمة", "تراجع أو اقتران ضاغط على سهم الثبات القيادي يوجب تعزيز خطط التعاقب الوظيفي."),
    ("c_neg_competitor_litigation", "negative", 1, 120, 55, "حرب أسعار مع المنافسين أو دعاوى قضائية ونزاعات تعاقدية", "المنافسون والقضايا", "انفعال البيت السابع بالمريخ أو أورانوس يثير نزاعات قانونية مع شركاء أو هجوماً تنافسياً شرساً."),
    ("c_neg_partner_split", "negative", 1, 120, 53, "تصدع تحالف استراتيجي أو فسخ عقد محوري مع عميل رئيسي", "الشراكات والعقود", "تضرر الغارب التجاري (السابع) يحذر من هشاشة البنود التعاقدية وضرورة تنويع قاعدة العملاء."),
    ("c_neg_hr_operations", "negative", 1, 120, 49, "تسرب كفاءات بشرية أو إضرابات عمالية واضطراب في التشغيل اليومي", "الكوادر والتشغيل", "توتر البيت السادس يضعف الانضباط الوظيفي ويرفع معدل دوران الموظفين أو أخطاء التنفيذ."),
    ("c_neg_system_bottleneck", "negative", 1, 120, 45, "اختناقات تنظيمية وأعطال تقنية أو تعثر في سلاسل التوريد", "الكوادر والجودة", "تأثر دليل الاختناقات الهيكلية يتطلب تحديث الأنظمة ومراجعة إجراءات الرقابة والجودة."),
    ("c_neg_cyber_leak", "negative", 1, 120, 94, "تهديدات سيبرانية أو تسريب بيانات حساسة واحتيال رقمي خفي", "المخاطر الخفية والسيبرانية", "اقتران نبتون أو القواطع بالثاني عشر يرفع احتمالية الاختراقات التقنية أو التضليل المعلوماتي."),
    ("c_neg_internal_fraud", "negative", 1, 120, 95, "فساد إداري داخلي أو اختلاس مالي ومكائد مستترة داخل المؤسسة", "المخاطر الخفية والرقابة", "انكشاف تسيير الثاني عشر نحو النحوس يوجب تشديد التدقيق الداخلي وحماية الصلاحيات المالية."),
    ("c_neg_hidden_waste", "negative", 1, 120, 100, "هدر مالي غير مرئي وتراكم ديون معدومة أو غرامات صامتة", "المخاطر المالية الخفية", "نحوسة دليل الهدر الخفي تكشف تسرباً في الموارد دون عائد حقيقي وتستدعي مراجعة التكاليف."),
    ("c_neg_regulatory_delay", "negative", 1, 120, 73, "عوائق تشريعية وتأخر في التراخيص أو تعثر خطط التوسع الدولي", "القانون والتوسع الدولي", "تراجع أو تربيع لدليل البيت التاسع يعرقل الاعتمادات النظامية أو إجراءات فتح فروع خارجية."),
    ("c_neg_shareholder_distrust", "negative", 1, 120, 91, "تراجع ثقة المساهمين وانخفاض التقييم السوقي وتأجيل التوزيعات", "المساهمون والأرباح", "توتر البيت الحادي عشر يضغط على عوائد المستثمرين ويستلزم شفافية عالية في الإفصاح المالي."),
    ("c_neg_assets_hq", "negative", 1, 120, 32, "أعطال في المصانع والمقرات الرئيسية أو أعباء صيانة الأصول الثابتة", "المقرات والأصول الثابتة", "اهتزاز البيت الرابع ينذر بانتقال مقر غير مرغوب أو توقف جزئي في خطوط الإنتاج الثابتة."),
    ("c_neg_product_rd", "negative", 1, 120, 42, "تعثر إطلاق منتج جديد أو خسائر في الحملات التسويقية والمضاربات", "المنتجات والابتكار", "تثبيط دليل الخامس والبحث والتطوير يؤخر نضوج المنتج أو يضعف العائد على الإنفاق التسويقي."),

    # الأحداث الإيجابية للشركات
    ("c_pos_liquidity_surge", "positive", 1, 120, 8, "طفرة في السيولة النقدية وارتفاع التدفقات والإيرادات التشغيلية", "المالية والسيولة", "سعادة البيت الثاني وسهم المال بعبور المشتري ترفع السيولة النقدية وتعزز الملاءة المالية للشركة."),
    ("c_pos_sales_velocity", "positive", 1, 120, 10, "قفزة في المبيعات وتسارع دوران رأس المال وتوسع الحصة السوقية", "المالية والمبيعات", "تظافر عطارد والمشتري مع سهم التجارة يضاعف حجم الصفقات التجارية والربحية السريعة."),
    ("c_pos_net_profit_boom", "positive", 1, 120, 87, "نمو قياسي في صافي الأرباح وارتفاع قيمة السهم وثقة المستثمرين", "صافي الأرباح والمساهمون", "سعادة الحادي عشر وعوائد العاشر تثمر عن أرباح صافية مرتفعة وتوزيعات مجزية للمساهمين."),
    ("c_pos_shareholder_value", "positive", 1, 120, 88, "توزيعات أرباح سخية وتدفق استثمارات مؤسسية داعمة للتوسع", "صافي الأرباح والمستثمرون", "اتصال السعود بسهم توزيعات المساهمين يفتح شهية الصناديق والمستثمرين لرفع رأس المال."),
    ("c_pos_governance_prestige", "positive", 1, 120, 77, "ترسخ الهيكلة القيادية وعلو السمعة السوقية والفوز بعقود كبرى", "الهيكلة والإدارة العليا", "بلوغ تسيير العاشر لمقارنات السعود يرسخ مكانة مجلس الإدارة ويمنح ريادة قطاعية لافتة."),
    ("c_pos_brand_kpis", "positive", 1, 120, 81, "تفوق العلامة التجارية وتحقيق مستهدفات الأداء السنوية (KPIs)", "الهيكلة والسمعة", "دعم الشمس والمشتري لدليل الصيت والهيبة يرفع القيمة المعنوية والسوقية للعلامة التجارية."),
    ("c_pos_strategic_ma", "positive", 1, 120, 52, "إبرام تحالفات استراتيجية ناجحة أو صفقات استحواذ واندماج مربحة", "الشراكات والصفقات (M&A)", "سعادة دليل السابع وعقد الصفقات تتيح دمجاً ناجحاً أو شراكة مع كيان عالمي يوسع النفوذ."),
    ("c_pos_funding_round", "positive", 1, 120, 61, "إغلاق جولة تمويل استثماري ناجحة أو إعادة جدولة ائتمانية ميسرة", "التمويل والائتمان", "سعادة الثامن بعبور المشتري والزهرة تجلب تمويلاً استثمارياً أو شروطاً بنكية مفضلة."),
    ("c_pos_global_expansion", "positive", 1, 120, 67, "توسع دولي ناجح وفتح أسواق تصديرية واعتماد تراخيص قانونية كبرى", "التوسع الدولي والقانون", "انفتاح البيت التاسع والمشتري يسهل دخول أسواق إقليمية وعالمية وتوقيع عقود تصدير."),
    ("c_pos_iso_compliance", "positive", 1, 120, 70, "حصول الشركة على اعتمادات دولية وشهادات جودة وتفوق قانوني", "الحوكمة والجودة", "دعم عطارد والمشتري للتاسع يعزز الامتثال والحوكمة ويحمي الملكية الفكرية وبراءات الاختراع."),
    ("c_pos_product_launch", "positive", 1, 120, 34, "إطلاق ناجح لمنتجات مبتكرة وارتفاع ولاء العملاء وحقوق الامتياز", "المنتجات والابتكار (R&D)", "سعادة البيت الخامس وسهم المنتجات تدفع بنجاح منتج رائد أو توسع بنظام الامتياز (Franchise)."),
    ("c_pos_rd_breakthrough", "positive", 1, 120, 42, "اختراق تقني في البحث والتطوير وبناء ميزة تنافسية مستدامة", "الابتكار والتطوير", "اتصال الزهرة وعطارد والمشتري يدعم الابتكار التقني ويحول المشاريع التجريبية إلى أصول رابحة."),
    ("c_pos_assets_hq", "positive", 1, 120, 32, "تملك مقرات ومصانع جديدة وتطوير البنية التحتية والأصول الثابتة", "المقرات والأصول الثابتة", "دعم السعود للبيت الرابع يرسخ الأصول العقارية والمصانع ويزيد القيمة الدفترية للشركة."),
    ("c_pos_hr_efficiency", "positive", 1, 120, 44, "كفاءة تشغيلية عالية واستقطاب كفاءات قيادية واستقرار الموظفين", "الكوادر والتشغيل", "سعادة دليل السادس تعزز الإنتاجية وتقلل الهدر التشغيلي وترفع ولاء فرق العمل."),
    ("c_pos_crisis_immunity", "positive", 1, 120, 99, "حصانة مؤسسية وكشف مبكر للمخاطر وتحصين ضد المنافسين والأزمات", "الحصانة وإدارة المخاطر", "اتصال المشتري بدليل الحصانة في الثاني عشر يحمي الأنظمة ويحبط محاولات الاختراق أو الإضرار."),
    ("c_pos_investor_allies", "positive", 1, 120, 89, "دعم استراتيجي من مستثمرين نافذين والغرف التجارية وشبكات الأعمال", "المستثمرون والتحالفات", "نشاط الحادي عشر يجمع حول الشركة داعمين ومستثمرين يفتحون أبواب المشاريع الحكومية والخاصة."),
]


def find_solar_return_jd(natal_jd: float, natal_sun_lon: float, age: int) -> float:
    jd_guess = natal_jd + age * 365.24219878
    for _ in range(7):
        s_lon, s_spd = _calc_planet_lon(jd_guess, swe.SUN)
        diff = signed_angular_diff(s_lon, natal_sun_lon)
        jd_guess -= diff / max(0.9, s_spd)
        if abs(diff) < 1e-5:
            break
    return jd_guess


def _jd_to_date_str(jd_ut: float) -> str:
    y, m, d, _h = swe.revjul(jd_ut, swe.GREG_CAL)
    return f"{y:04d}-{m:02d}-{d:02d}"


def _compute_annual_transits(chart: Dict, max_age: int) -> List[Dict]:
    natal_jd = chart["jd_ut"]
    natal_sun_lon = chart["planets"]["Sun"]["lon"]
    base_year = chart["birth_date"].year
    annuals = []
    sr_prev = find_solar_return_jd(natal_jd, natal_sun_lon, 1)
    samples_per_year = 36

    for age in range(1, max_age + 1):
        sr_next = find_solar_return_jd(natal_jd, natal_sun_lon, age + 1)
        span = max(360.0, sr_next - sr_prev)
        step = span / samples_per_year
        samples = []
        for k in range(samples_per_year):
            jd_s = sr_prev + k * step
            sat, _ = _calc_planet_lon(jd_s, swe.SATURN)
            jup, _ = _calc_planet_lon(jd_s, swe.JUPITER)
            mar, _ = _calc_planet_lon(jd_s, swe.MARS)
            ura, _ = _calc_planet_lon(jd_s, swe.URANUS)
            nep, _ = _calc_planet_lon(jd_s, swe.NEPTUNE)
            plu, _ = _calc_planet_lon(jd_s, swe.PLUTO)
            samples.append({
                "jd": jd_s,
                "date_str": _jd_to_date_str(jd_s),
                "Saturn": sat,
                "Jupiter": jup,
                "Mars": mar,
                "Uranus": ura,
                "Neptune": nep,
                "Pluto": plu,
            })
        annuals.append({
            "age": age,
            "year": base_year + age,
            "sr_jd": sr_prev,
            "sr_date": _jd_to_date_str(sr_prev),
            "samples": samples,
        })
        sr_prev = sr_next
    return annuals


def _evaluate_candidate(chart: Dict, sig: Dict, tpl: Tuple, annual: Dict, hyleg: Optional[Dict] = None) -> Dict:
    tpl_id, polarity, _min_a, _max_a, _sig_idx, title, category, desc = tpl
    age = annual["age"]
    rate = chart.get("tasyir_rate", NAIBOD_RATE)
    lat = chart["lat"]
    eps = chart["eps"]

    dir_lot = oa_to_ecliptic_lon(sig["lot_oa"] + age * rate, lat, eps)
    dir_pl = oa_to_ecliptic_lon(sig["primary_oa"] + age * rate, lat, eps)
    dir_asc = oa_to_ecliptic_lon(chart["asc_oa"] + age * rate, lat, eps)
    hyleg_lon = hyleg["hyleg_lon"] if hyleg else chart["asc"]
    hyleg_oa = hyleg["hyleg_oa"] if hyleg else chart["asc_oa"]
    hyleg_name = hyleg["hyleg_name"] if hyleg else "الطالع"
    dir_hyleg = oa_to_ecliptic_lon(hyleg_oa + age * rate, lat, eps)

    prof_house = (age % 12) + 1
    prof_ruler = _house_ruler(chart["asc"], prof_house)

    raw_score = 0.0
    tasyir_reasons: List[str] = []
    transit_reasons: List[str] = []
    hyleg_alerts: List[str] = []
    tight_bonus = 0.0
    hit_count = 0

    for pid, np in chart["planets"].items():
        asp_lot = detect_aspect(dir_lot, np["lon"], 1.8)
        if asp_lot:
            hit_count += 1
            tight_bonus += max(0.0, 1.0 - asp_lot[1] / 1.8) * 0.45
            if np["is_ben"]:
                raw_score += 3.5 if (asp_lot[0] == "اقتران" or asp_lot[3]) else 1.0
                tasyir_reasons.append(f"تسيير مطالع {sig['lot_name']} ({asp_lot[0]} {np['name_ar']} في {format_deg_min(dir_lot)})")
            elif np["is_mal"]:
                raw_score += -3.8 if (asp_lot[0] == "اقتران" or asp_lot[2]) else -1.5
                tasyir_reasons.append(f"تسيير مطالع {sig['lot_name']} ({asp_lot[0]} {np['name_ar']} النحس في {format_deg_min(dir_lot)})")
            else:
                raw_score += -1.2 if asp_lot[2] else 1.0
                tasyir_reasons.append(f"تسيير مطالع {sig['lot_name']} ({asp_lot[0]} عطارد)")

        asp_pl = detect_aspect(dir_pl, np["lon"], 1.5)
        if asp_pl:
            hit_count += 1
            tight_bonus += max(0.0, 1.0 - asp_pl[1] / 1.5) * 0.35
            if np["is_ben"]:
                raw_score += 2.5 if (asp_pl[0] == "اقتران" or asp_pl[3]) else 0.8
                tasyir_reasons.append(f"تسيير كوكب الدليل ({sig['primary_name']} {asp_pl[0]} {np['name_ar']})")
            elif np["is_mal"]:
                raw_score += -2.8 if (asp_pl[0] == "اقتران" or asp_pl[2]) else -1.0
                tasyir_reasons.append(f"تسيير كوكب الدليل ({sig['primary_name']} {asp_pl[0]} {np['name_ar']})")

    for pid in ("Saturn", "Mars", "Jupiter", "Venus"):
        np = chart["planets"][pid]
        asp_asc = detect_aspect(dir_asc, np["lon"], 1.4)
        if asp_asc:
            hit_count += 1
            if np["is_ben"]:
                raw_score += 0.5 if asp_asc[2] else 1.6
                tasyir_reasons.append(f"تسيير مطالع الطالع ({asp_asc[0]} {np['name_ar']})")
            else:
                raw_score += -0.6 if asp_asc[3] else -1.8
                tasyir_reasons.append(f"تسيير مطالع الطالع ({asp_asc[0]} {np['name_ar']})")

    outer_map = chart.get("outer_planets", {})
    outer_tasyir_w = {"Pluto": (-4.2, -3.0, 1.2), "Uranus": (-3.6, -2.6, 1.4), "Neptune": (-3.1, -2.3, 1.1)}
    for op_id in ("Uranus", "Neptune", "Pluto"):
        op = outer_map.get(op_id)
        if not op:
            continue
        lot_w, pl_w, soft_w = outer_tasyir_w[op_id]

        asp_lot_op = detect_aspect(dir_lot, op["lon"], 1.8)
        if asp_lot_op:
            hit_count += 1
            tight_bonus += max(0.0, 1.0 - asp_lot_op[1] / 1.8) * 0.5
            if asp_lot_op[0] == "اقتران" or asp_lot_op[2]:
                raw_score += lot_w
                tasyir_reasons.append(f"قاطع جيلي بتسيير المطالع: {sig['lot_name']} ({asp_lot_op[0]} {op['name_ar']} في {format_deg_min(dir_lot)})")
            else:
                raw_score += soft_w
                tasyir_reasons.append(f"تسيير مطالع {sig['lot_name']} ({asp_lot_op[0]} {op['name_ar']} الداعم)")

        asp_pl_op = detect_aspect(dir_pl, op["lon"], 1.5)
        if asp_pl_op and (asp_pl_op[0] == "اقتران" or asp_pl_op[2]):
            hit_count += 1
            raw_score += pl_w
            tasyir_reasons.append(f"قاطع جيلي على كوكب الدليل ({sig['primary_name']} {asp_pl_op[0]} {op['name_ar']})")

        asp_asc_op = detect_aspect(dir_asc, op["lon"], 1.4)
        if asp_asc_op and (asp_asc_op[0] == "اقتران" or asp_asc_op[2]):
            hit_count += 1
            raw_score -= 2.2
            tasyir_reasons.append(f"قاطع جيلي على الطالع ({asp_asc_op[0]} {op['name_ar']})")

        asp_hy_op = detect_aspect(dir_hyleg, op["lon"], 1.6)
        if asp_hy_op and (asp_hy_op[0] == "اقتران" or asp_hy_op[2]):
            hit_count += 1
            raw_score -= 3.4 if op_id in ("Pluto", "Uranus") else 2.8
            msg_hy = f"تسيير مطالع الهيلاج ({hyleg_name}) يقطع {op['name_ar']} بـ{asp_hy_op[0]} ({format_deg_min(dir_hyleg)})"
            hyleg_alerts.append(msg_hy)
            tasyir_reasons.append(msg_hy)

    for mal_id in ("Saturn", "Mars"):
        mal_p = chart["planets"][mal_id]
        asp_hy_mal = detect_aspect(dir_hyleg, mal_p["lon"], 1.6)
        if asp_hy_mal and (asp_hy_mal[0] == "اقتران" or asp_hy_mal[2]):
            hit_count += 1
            raw_score -= 3.1
            msg_hm = f"تسيير مطالع الهيلاج ({hyleg_name}) يقطع {mal_p['name_ar']} بـ{asp_hy_mal[0]}"
            hyleg_alerts.append(msg_hm)
            tasyir_reasons.append(msg_hm)

    term_ruler = get_term_ruler(dir_lot)
    term_meta = PLANETS_SWE[term_ruler]
    if term_meta[3]:
        raw_score += 0.9
    elif term_meta[4]:
        raw_score -= 0.9

    if sig["house"] == prof_house:
        raw_score += -0.85 if polarity == "negative" else 0.85
        hit_count += 1
    if sig["primary_id"] == prof_ruler:
        raw_score += -0.45 if polarity == "negative" else 0.45

    if polarity == "negative" and sig["dig_score"] < 0:
        raw_score -= 0.7
    elif polarity == "positive" and sig["dig_score"] > 0:
        raw_score += 0.7

    best_sat = best_mar = best_jup = None
    best_hy_mal = None
    best_outer = {"Uranus": None, "Neptune": None, "Pluto": None}
    best_outer_soft = {"Uranus": None, "Neptune": None, "Pluto": None}
    best_outer_hy = {"Uranus": None, "Neptune": None, "Pluto": None}

    outer_transit_meta = {
        "Pluto": ("بلوتو", -3.5, 1.2, -1.6, 2.2),
        "Uranus": ("أورانوس", -3.0, 1.4, -1.3, 2.3),
        "Neptune": ("نبتون", -2.7, 1.1, -1.1, 2.2),
    }

    for samp in annual["samples"]:
        for tr_key, lim in (("Saturn", 3.0), ("Mars", 2.8), ("Jupiter", 3.2)):
            h1 = detect_aspect(samp[tr_key], sig["primary_lon"], lim)
            h2 = detect_aspect(samp[tr_key], sig["lot_lon"], lim - 0.2)
            h3 = detect_aspect(samp[tr_key], dir_lot, lim - 0.4)
            cands = [x for x in (h1, h2, h3) if x]
            if not cands:
                continue
            hit = min(cands, key=lambda x: x[1])
            if tr_key == "Saturn" and (hit[0] == "اقتران" or hit[2]):
                if best_sat is None or hit[1] < best_sat[0][1]:
                    best_sat = (hit, samp["Saturn"], samp["date_str"])
            elif tr_key == "Mars" and (hit[0] == "اقتران" or hit[2]):
                if best_mar is None or hit[1] < best_mar[0][1]:
                    best_mar = (hit, samp["Mars"], samp["date_str"])
            elif tr_key == "Jupiter" and (hit[0] == "اقتران" or hit[3]):
                if best_jup is None or hit[1] < best_jup[0][1]:
                    best_jup = (hit, samp["Jupiter"], samp["date_str"])

        hs = detect_aspect(samp["Saturn"], hyleg_lon, 2.4) or detect_aspect(samp["Saturn"], dir_hyleg, 2.2)
        hm = detect_aspect(samp["Mars"], hyleg_lon, 2.2)
        if hs and (hs[0] == "اقتران" or hs[2]):
            if best_hy_mal is None or hs[1] < best_hy_mal[1][1]:
                best_hy_mal = ("Saturn", hs, samp["Saturn"], samp["date_str"], -1.8)
        elif hm and (hm[0] == "اقتران" or hm[2]):
            if best_hy_mal is None or hm[1] < best_hy_mal[1][1]:
                best_hy_mal = ("Mars", hm, samp["Mars"], samp["date_str"], -1.4)

        for op_id, (op_ar, hard_pen, soft_gain, hy_pen, orb_lim) in outer_transit_meta.items():
            tr_lon = samp[op_id]
            ohs = [x for x in (detect_aspect(tr_lon, sig["primary_lon"], orb_lim), detect_aspect(tr_lon, sig["lot_lon"], orb_lim), detect_aspect(tr_lon, dir_lot, orb_lim - 0.2)) if x]
            if ohs:
                ohit = min(ohs, key=lambda x: x[1])
                if ohit[0] == "اقتران" or ohit[2]:
                    if best_outer[op_id] is None or ohit[1] < best_outer[op_id][0][1]:
                        best_outer[op_id] = (ohit, tr_lon, samp["date_str"])
                elif ohit[3]:
                    if best_outer_soft[op_id] is None or ohit[1] < best_outer_soft[op_id][0][1]:
                        best_outer_soft[op_id] = (ohit, tr_lon, samp["date_str"])

            ohy = detect_aspect(tr_lon, hyleg_lon, 2.0) or detect_aspect(tr_lon, dir_hyleg, 1.8)
            if ohy and (ohy[0] == "اقتران" or ohy[2]):
                if best_outer_hy[op_id] is None or ohy[1] < best_outer_hy[op_id][0][1]:
                    best_outer_hy[op_id] = (ohy, tr_lon, samp["date_str"])

    if best_sat:
        hit, lon_v, dt_s = best_sat
        hit_count += 1
        tight_bonus += max(0.0, 1.0 - hit[1] / 3.0) * 0.45
        raw_score -= 2.6
        transit_reasons.append(f"عبور زحل ({hit[0]} في {format_deg_min(lon_v)} · {dt_s})")
    if best_mar:
        hit, lon_v, dt_s = best_mar
        hit_count += 1
        tight_bonus += max(0.0, 1.0 - hit[1] / 2.8) * 0.40
        raw_score -= 1.8
        transit_reasons.append(f"عبور المريخ ({hit[0]} في {format_deg_min(lon_v)} · {dt_s})")
    if best_jup:
        hit, lon_v, dt_s = best_jup
        hit_count += 1
        tight_bonus += max(0.0, 1.0 - hit[1] / 3.2) * 0.45
        raw_score += 2.8
        transit_reasons.append(f"عبور المشتري ({hit[0]} في {format_deg_min(lon_v)} · {dt_s})")

    if best_hy_mal:
        mkind, mhit, mlon, mdt, mpen = best_hy_mal
        hit_count += 1
        raw_score += mpen
        mname = "زحل" if mkind == "Saturn" else "المريخ"
        hyleg_alerts.append(f"عبور {mname} يقطع الهيلاج ({mhit[0]} في {format_deg_min(mlon)} · {mdt})")

    for op_id, (op_ar, hard_pen, soft_gain, hy_pen, orb_lim) in outer_transit_meta.items():
        if best_outer[op_id]:
            ohit, tr_lon, dt_s = best_outer[op_id]
            hit_count += 1
            tight_bonus += max(0.0, 1.0 - ohit[1] / orb_lim) * 0.55
            raw_score += hard_pen
            transit_reasons.append(f"عبور {op_ar} القاطع ({ohit[0]} في {format_deg_min(tr_lon)} · {dt_s})")
        elif best_outer_soft[op_id]:
            ohit, tr_lon, dt_s = best_outer_soft[op_id]
            hit_count += 1
            tight_bonus += max(0.0, 1.0 - ohit[1] / orb_lim) * 0.35
            raw_score += soft_gain
            transit_reasons.append(f"عبور {op_ar} الداعم ({ohit[0]} في {format_deg_min(tr_lon)} · {dt_s})")

        if best_outer_hy[op_id]:
            ohy, tr_lon, dt_s = best_outer_hy[op_id]
            hit_count += 1
            raw_score += hy_pen
            msg_ohy = f"عبور {op_ar} يقطع الهيلاج ({hyleg_name}) بـ{ohy[0]} في {format_deg_min(tr_lon)} · {dt_s}"
            hyleg_alerts.append(msg_ohy)
            transit_reasons.append(msg_ohy)

    dir_house = whole_sign_house(dir_lot, chart["asc"])
    prof_note = f" · الانتهاء في البيت {prof_house}" if sig["house"] == prof_house else ""
    tas_ev = tasyir_reasons[0] if tasyir_reasons else f"تسيير مطالع {sig['lot_name']} في البيت {dir_house} · حد {term_meta[1]} ({format_deg_min(dir_lot)}){prof_note}"
    if transit_reasons:
        tr_ev = transit_reasons[0]
    else:
        mid_samp = annual["samples"][len(annual["samples"]) // 2]
        tr_ev = (
            f"عبور زحل في البيت {whole_sign_house(mid_samp['Saturn'], chart['asc'])} في عام {annual['year']}"
            if polarity == "negative"
            else f"عبور المشتري في البيت {whole_sign_house(mid_samp['Jupiter'], chart['asc'])} في عام {annual['year']}"
        )

    magnitude = (-raw_score if polarity == "negative" else raw_score) + tight_bonus
    return {
        "tpl_id": tpl_id,
        "polarity": polarity,
        "title": title,
        "category": category,
        "sig_index": sig["index"],
        "sig_title": sig["title"],
        "sig_house": sig["house"],
        "age": age,
        "year": annual["year"],
        "sr_date": annual["sr_date"],
        "prof_house": prof_house,
        "score": round(magnitude, 2),
        "hit_count": hit_count,
        "tasyir_ev": tas_ev,
        "transit_ev": tr_ev,
        "hyleg_alerts": list(dict.fromkeys(hyleg_alerts)),
        "desc": desc,
    }


def _likelihood_pct(best_score: float, runner_score: Optional[float]) -> int:
    if runner_score is None:
        return min(95, max(58, int(round(62 + max(0.0, best_score) * 4.5))))
    diff = max(0.0, best_score - runner_score)
    base = 52.0 + min(26.0, diff * 7.5) + min(17.0, max(0.0, best_score) * 2.2)
    return min(96, max(51, int(round(base))))


def _stage_name_for_age(age: int, gender: str = "ذكر") -> str:
    if gender == "شركة":
        if age <= 3:
            return "التأسيس والانطلاق (1-3)"
        if age <= 10:
            return "التموضع والنمو (4-10)"
        if age <= 25:
            return "التوسع والنضج المؤسسي (11-25)"
        if age <= 50:
            return "الريادة والاستدامة (26-50)"
        return "الإرث المؤسسي العريق (51+)"
    if gender == "دولة":
        if age <= 15:
            return "عقد التأسيس الأول (1-15)"
        if age <= 31:
            return "مرحلة البناء والتمكين (16-31)"
        if age <= 47:
            return "مرحلة التوازن والسيادة (32-47)"
        if age <= 63:
            return "مرحلة الرسوخ الإقليمي (48-63)"
        return "مرحلة التاريخ والاستمرارية (64+)"
    if age <= 15:
        return "الطفولة (1-15)"
    if age <= 31:
        return "المراهقة والشباب (16-31)"
    if age <= 47:
        return "النضج (32-47)"
    if age <= 63:
        return "الكهولة (48-63)"
    return "الشيخوخة (64+)"


def _build_yearly_best_events(chart: Dict, hyleg: Dict, sigs: List[Dict], annuals: List[Dict]) -> List[Dict]:
    timeline: List[Dict] = []
    outer_names = ("أورانوس", "نبتون", "بلوتو")
    hyleg_lon = hyleg["hyleg_lon"]
    hyleg_oa = hyleg["hyleg_oa"]
    rate = chart.get("tasyir_rate", NAIBOD_RATE)
    lat = chart["lat"]
    eps = chart["eps"]
    gender = chart.get("gender", "ذكر")

    if gender == "شركة":
        templates = CORPORATE_TEMPLATES
    elif gender == "دولة":
        templates = MUNDANE_TEMPLATES
    else:
        templates = DOMAIN_TEMPLATES

    for ann in annuals:
        age = ann["age"]
        yr = ann["year"]
        prof_house = (age % 12) + 1
        dir_hyleg = oa_to_ecliptic_lon(hyleg_oa + age * rate, lat, eps)

        year_cutters: List[str] = []
        for op_id, op in chart.get("outer_planets", {}).items():
            asp_hy = detect_aspect(dir_hyleg, op["lon"], 1.8)
            if asp_hy and (asp_hy[0] == "اقتران" or asp_hy[2]):
                year_cutters.append(f"تسيير مطالع الهيلاج يقطع {op['name_ar']} ({asp_hy[0]})")
            for samp in ann["samples"]:
                tr_lon = samp[op_id]
                tr_hy = detect_aspect(tr_lon, hyleg_lon, 2.0) or detect_aspect(tr_lon, dir_hyleg, 1.8)
                if tr_hy and (tr_hy[0] == "اقتران" or tr_hy[2]):
                    year_cutters.append(f"عبور {op['name_ar']} يقطع الهيلاج ({tr_hy[0]} · {samp['date_str']})")
                    break

        for mal_id in ("Saturn", "Mars"):
            mal_p = chart["planets"][mal_id]
            asp_hy_m = detect_aspect(dir_hyleg, mal_p["lon"], 1.6)
            if asp_hy_m and (asp_hy_m[0] == "اقتران" or asp_hy_m[2]):
                year_cutters.append(f"تسيير مطالع الهيلاج يقطع {mal_p['name_ar']} ({asp_hy_m[0]})")

        pos_cands = []
        neg_cands = []
        for tpl in templates:
            if not (tpl[2] <= age <= tpl[3]):
                continue
            sig = sigs[tpl[4] - 1]
            ev = _evaluate_candidate(chart, sig, tpl, ann, hyleg)
            if tpl[1] == "positive":
                pos_cands.append(ev)
            else:
                neg_cands.append(ev)

        pos_cands.sort(key=lambda c: (c["score"], c["hit_count"], -c["sig_index"]), reverse=True)
        neg_cands.sort(key=lambda c: (c["score"], c["hit_count"], -c["sig_index"]), reverse=True)

        top_good = pos_cands[:3]
        top_bad = neg_cands[:3]
        for rank_idx, ev in enumerate(top_good):
            ref_score = top_good[rank_idx + 1]["score"] if rank_idx + 1 < len(top_good) else None
            ev["rank"] = rank_idx + 1
            ev["prob_pct"] = _likelihood_pct(ev["score"], ref_score)
        for rank_idx, ev in enumerate(top_bad):
            ref_score = top_bad[rank_idx + 1]["score"] if rank_idx + 1 < len(top_bad) else None
            ev["rank"] = rank_idx + 1
            ev["prob_pct"] = _likelihood_pct(ev["score"], ref_score)

        best_good = top_good[0]
        second_good = top_good[1] if len(top_good) > 1 else None
        good_pct = best_good["prob_pct"]

        best_bad = top_bad[0]
        second_bad = top_bad[1] if len(top_bad) > 1 else None
        bad_pct = best_bad["prob_pct"]

        for b_ev in top_bad:
            for alert in b_ev["hyleg_alerts"]:
                if alert not in year_cutters:
                    year_cutters.append(alert)

        outer_transit_hits = []
        for ev in top_bad + top_good:
            for src in (ev["tasyir_ev"], ev["transit_ev"]):
                for nm in outer_names:
                    if nm in src and nm not in outer_transit_hits:
                        outer_transit_hits.append(nm)

        good_reason = (
            f"رجّحته القوة الفلكية ({best_good['score']} نقطة / {good_pct}%) متقدماً على «{second_good['title']}» ({second_good['score']} نقطة)"
            if second_good
            else f"المرشح الإيجابي الأقوى ({best_good['score']} نقطة / {good_pct}%)"
        )
        bad_reason = (
            f"رجّحته شدة القواطع والنحوس ({best_bad['score']} نقطة / {bad_pct}%) متقدماً على «{second_bad['title']}» ({second_bad['score']} نقطة)"
            if second_bad
            else f"المرشح السلبي الأرجح ({best_bad['score']} نقطة / {bad_pct}%)"
        )

        timeline.append(
            {
                "age": age,
                "year": yr,
                "sr_date": ann["sr_date"],
                "window_years": f"{yr - 1} — {yr} — {yr + 1} م",
                "stage": _stage_name_for_age(age, gender),
                "prof_house": prof_house,
                "prof_label": f"البيت {prof_house}",
                "best_good": best_good,
                "second_good": second_good,
                "top_good": top_good,
                "good_prob_pct": good_pct,
                "good_reason": good_reason,
                "good_candidates_count": len(pos_cands),
                "best_bad": best_bad,
                "second_bad": second_bad,
                "top_bad": top_bad,
                "bad_prob_pct": bad_pct,
                "bad_reason": bad_reason,
                "bad_candidates_count": len(neg_cands),
                "year_hyleg_cutters": list(dict.fromkeys(year_cutters)),
                "outer_active": outer_transit_hits,
                "has_cutter_alert": bool(year_cutters or outer_transit_hits),
            }
        )
    return timeline


def extract_mundane_international_summary(chart: Dict, hyleg: Dict, sigs: List[Dict], yearly_timeline: List[Dict]) -> Optional[Dict]:
    if chart.get("gender") != "دولة":
        return None

    pl = chart["planets"]
    moon = pl["Moon"]
    sun = pl["Sun"]
    mars = pl["Mars"]
    saturn = pl["Saturn"]
    jupiter = pl["Jupiter"]
    venus = pl["Venus"]

    peak_neg_people = max(yearly_timeline, key=lambda y: max([e["score"] for e in y["top_bad"] if "الشعب" in e["category"]] or [0.0]))
    peak_neg_sec = max(yearly_timeline, key=lambda y: max([e["score"] for e in y["top_bad"] if "الأمن" in e["category"]] or [0.0]))
    peak_neg_econ = max(yearly_timeline, key=lambda y: max([e["score"] for e in y["top_bad"] if "الاقتصاد" in e["category"] or "المعيشة" in e["category"]] or [0.0]))

    peak_pos_people = max(yearly_timeline, key=lambda y: max([e["score"] for e in y["top_good"] if "الشعب" in e["category"]] or [0.0]))
    peak_pos_sec = max(yearly_timeline, key=lambda y: max([e["score"] for e in y["top_good"] if "الأمن" in e["category"]] or [0.0]))
    peak_pos_econ = max(yearly_timeline, key=lambda y: max([e["score"] for e in y["top_good"] if "الاقتصاد" in e["category"] or "المعيشة" in e["category"]] or [0.0]))

    neg_candidates = [
        (
            round(max(2.0, 5.5 - moon["dig_score"] * 0.4 + peak_neg_people["best_bad"]["score"] * 0.25), 2),
            "الشعب والأحوال الاجتماعية العامة",
            f"تقلبات في مزاج الرأي العام وضغط على الخدمات الأهلية وهجرة بعض الكفاءات عند انفعال القمر ({moon['formatted']}) في البيت {moon['house']}.",
            f"سنة الذروة التحذيرية: عمر الدولة {peak_neg_people['age']} ({peak_neg_people['year']} م) · دليل العامة ({hyleg['hyleg_name']})",
        ),
        (
            round(max(2.0, 5.8 - mars["dig_score"] * 0.3 - saturn["dig_score"] * 0.3 + peak_neg_sec["best_bad"]["score"] * 0.25), 2),
            "الأمن والاستقرار والحدود والمكائد الخفية",
            f"مخاطر احتكاكات حدودية أو اضطرابات أمنية ومكائد مستترة تستدعي اليقظة الدفاعية لتموضع المريخ (ب{mars['house']}) وزحل (ب{saturn['house']}).",
            f"سنة الذروة الأمنية: عمر الدولة {peak_neg_sec['age']} ({peak_neg_sec['year']} م) · {peak_neg_sec['best_bad']['transit_ev']}",
        ),
        (
            round(max(2.0, 5.4 - jupiter["dig_score"] * 0.25 + peak_neg_econ["best_bad"]["score"] * 0.25), 2),
            "الاقتصاد وغلاء المعيشة والأسعار",
            f"موجات تضخم وارتفاع تكاليف المعيشة والغذاء والديون السيادية تضغط على الطبقة الوسطى وأسواق المال (سهم المال في البيت {sigs[7]['lot_house']}).",
            f"سنة الاختبار الاقتصادي والمعيشي: عمر الدولة {peak_neg_econ['age']} ({peak_neg_econ['year']} م) · {peak_neg_econ['best_bad']['tasyir_ev']}",
        ),
    ]
    neg_candidates.sort(key=lambda x: x[0], reverse=True)

    pos_candidates = [
        (
            round(max(2.0, 5.4 + moon["dig_score"] * 0.35 + venus["dig_score"] * 0.25 + peak_pos_people["best_good"]["score"] * 0.25), 2),
            "حالة الشعب والتماسك الاجتماعي والنهضة المدنية",
            f"تنامي التلاحم الوطني وتحسن التعليم والصحة العامة ومستوى الرفاه المجتمعي بدعم القمر (ب{moon['house']}) وسهم السعادة (ب{chart['lots']['سهم السعادة']['house']}).",
            f"ذروة الازدهار الشعبي: عمر الدولة {peak_pos_people['age']} ({peak_pos_people['year']} م) · {peak_pos_people['best_good']['tasyir_ev']}",
        ),
        (
            round(max(2.0, 5.5 + sun["dig_score"] * 0.3 + jupiter["dig_score"] * 0.25 + peak_pos_sec["best_good"]["score"] * 0.25), 2),
            "الأمان والاستقرار السيادي والتحالفات الدولية",
            f"ترسّخ الأمان الداخلي وردع المخاطر وبناء معاهدات سلام وتوازن إقليمي رصين (الشمس ب{sun['house']} · الكدخداه {hyleg['alcocoden_name']}).",
            f"ذروة الاستقرار الأمني: عمر الدولة {peak_pos_sec['age']} ({peak_pos_sec['year']} م) · {peak_pos_sec['best_good']['transit_ev']}",
        ),
        (
            round(max(2.0, 5.7 + jupiter["dig_score"] * 0.35 + venus["dig_score"] * 0.25 + peak_pos_econ["best_good"]["score"] * 0.25), 2),
            "الوضع الاقتصادي والمعيشة والرخاء العام",
            f"انفراجة مالية وتوسع استثماري واستقرار في الأسعار ووفرة السلع والمساكن بدعم المشتري (ب{jupiter['house']}) والزهرة (ب{venus['house']}).",
            f"ذروة النمو الاقتصادي والمعيشي: عمر الدولة {peak_pos_econ['age']} ({peak_pos_econ['year']} م) · {peak_pos_econ['best_good']['tasyir_ev']}",
        ),
    ]
    pos_candidates.sort(key=lambda x: x[0], reverse=True)

    return {
        "neg_events": [
            {"rank": i + 1, "score": sc, "domain": dom, "detail": det, "evidence": evd}
            for i, (sc, dom, det, evd) in enumerate(neg_candidates)
        ],
        "pos_events": [
            {"rank": i + 1, "score": sc, "domain": dom, "detail": det, "evidence": evd}
            for i, (sc, dom, det, evd) in enumerate(pos_candidates)
        ],
    }


def extract_corporate_summary(chart: Dict, hyleg: Dict, sigs: List[Dict], yearly_timeline: List[Dict]) -> Optional[Dict]:
    """استخراج التحليل الاستشاري لتنجيم الشركات (الهيكلة الإدارية · السيولة والمالية · التمويل والديون · المخاطر)."""
    if chart.get("gender") != "شركة":
        return None

    pl = chart["planets"]
    sun = pl["Sun"]
    moon = pl["Moon"]
    mercury = pl["Mercury"]
    venus = pl["Venus"]
    mars = pl["Mars"]
    jupiter = pl["Jupiter"]
    saturn = pl["Saturn"]

    def _grade(score_val: float) -> str:
        if score_val >= 4.0:
            return "قوي ومحصّن"
        if score_val >= 1.0:
            return "متوازن ومستقر"
        if score_val >= -2.0:
            return "متوسط يحتاج تدعيماً"
        return "حرج يستلزم حوكمة وضبطاً"

    struct_score = round((sun["dig_score"] + saturn["dig_score"] + (3.0 if sun["house"] in {1, 4, 7, 10} else 0.5) + (2.0 if hyleg["hyleg_house"] in {1, 10} else 0.0)) / 2.2, 1)
    liq_score = round((jupiter["dig_score"] + venus["dig_score"] + moon["dig_score"] + (2.5 if chart["lots"]["سهم السعادة"]["house"] in {1, 2, 10, 11} else 0.0)) / 2.4, 1)
    credit_score = round((venus["dig_score"] + jupiter["dig_score"] - max(0, -saturn["dig_score"]) - (2.0 if mars["house"] in {2, 8} else 0.0)) / 2.0, 1)
    ops_score = round((mercury["dig_score"] + (2.0 if not mercury["retro"] else -2.5) - (2.0 if saturn["house"] in {6, 12} else 0.0)) / 1.5, 1)

    diagnostics = [
        {
            "pillar": "الهيكلة الإدارية والحوكمة",
            "status": _grade(struct_score),
            "metric": f"الشمس ب{sun['house']} · زحل ب{saturn['house']} · الكدخداه {hyleg['alcocoden_name']}",
            "summary": f"متانة القرار التنفيذي وتماسك مجلس الإدارة والقدرة التنظيمية على المدى البعيد ({hyleg['years_kind']}).",
        },
        {
            "pillar": "السيولة النقدية والربحية",
            "status": _grade(liq_score),
            "metric": f"المشتري ب{jupiter['house']} · السعادة ب{chart['lots']['سهم السعادة']['house']} · أرباح (11): {sigs[86]['primary_name']}",
            "summary": f"تدفقات الإيرادات وسرعة دوران رأس المال (سهم المال في البيت {sigs[7]['lot_house']} وسهم الصافي في البيت {sigs[86]['lot_house']}).",
        },
        {
            "pillar": "الائتمان والتمويل والديون",
            "status": _grade(credit_score),
            "metric": f"دليل الائتمان (ب8): {sigs[58]['primary_name']} · سهم الشراكة: ب{sigs[50]['lot_house']}",
            "summary": "قابلية الشركة لجذب التمويل الاستثماري (VC/PE) والتحالفات مقابل مخاطر الفوائد والضرائب والالتزامات.",
        },
        {
            "pillar": "التشغيل والكوادر والأمن الخفي",
            "status": _grade(ops_score),
            "metric": f"عطارد ب{mercury['house']} ({'راجع' if mercury['retro'] else 'مستقيم'}) · المريخ ب{mars['house']}",
            "summary": f"استقرار الموظفين وسلاسل التوريد وحصانة البيانات ضد الاختراق أو الهدر الخفي (دليل الحصانة ب{sigs[98]['primary_house']}).",
        },
    ]

    peak_pos_fin = max(yearly_timeline, key=lambda y: max([e["score"] for e in y["top_good"] if "المالية" in e["category"] or "الأرباح" in e["category"] or "التمويل" in e["category"]] or [0.0]))
    peak_pos_gov = max(yearly_timeline, key=lambda y: max([e["score"] for e in y["top_good"] if "الهيكلة" in e["category"] or "الشراكات" in e["category"] or "التوسع" in e["category"]] or [0.0]))
    peak_pos_ops = max(yearly_timeline, key=lambda y: max([e["score"] for e in y["top_good"] if "المنتجات" in e["category"] or "الابتكار" in e["category"] or "الكوادر" in e["category"] or "المقرات" in e["category"]] or [0.0]))

    peak_neg_fin = max(yearly_timeline, key=lambda y: max([e["score"] for e in y["top_bad"] if "المالية" in e["category"] or "الديون" in e["category"] or "المساهمون" in e["category"]] or [0.0]))
    peak_neg_gov = max(yearly_timeline, key=lambda y: max([e["score"] for e in y["top_bad"] if "الهيكلة" in e["category"] or "المنافسون" in e["category"] or "الشراكات" in e["category"] or "القانون" in e["category"]] or [0.0]))
    peak_neg_risk = max(yearly_timeline, key=lambda y: max([e["score"] for e in y["top_bad"] if "الخفية" in e["category"] or "الكوادر" in e["category"] or "المقرات" in e["category"]] or [0.0]))

    pos_candidates = [
        (
            round(max(2.0, 5.8 + jupiter["dig_score"] * 0.35 + venus["dig_score"] * 0.25 + peak_pos_fin["best_good"]["score"] * 0.25), 2),
            "النمو المالي وتضاعف السيولة وصافي الأرباح",
            f"طفرة في التدفقات النقدية وتوزيعات المساهمين وجذب استثمارات نوعية بدعم المشتري (ب{jupiter['house']}) وسهم السعادة (ب{chart['lots']['سهم السعادة']['house']}).",
            f"سنة الذروة المالية للشركة: سنة {peak_pos_fin['age']} ({peak_pos_fin['year']} م) · {peak_pos_fin['best_good']['tasyir_ev']}",
        ),
        (
            round(max(2.0, 5.5 + sun["dig_score"] * 0.3 + jupiter["dig_score"] * 0.25 + peak_pos_gov["best_good"]["score"] * 0.25), 2),
            "الريادة الهيكلية والاندماجات والتوسع الدولي",
            f"ترسّخ الحوكمة التنفيذية وإبرام عقود كبرى وفتح أسواق تصديرية واعتمادات جودة ترفع تقييم العلامة التجارية (الشمس ب{sun['house']} · الكدخداه {hyleg['alcocoden_name']}).",
            f"سنة الذروة التوسعية والقيادية: سنة {peak_pos_gov['age']} ({peak_pos_gov['year']} م) · {peak_pos_gov['best_good']['transit_ev']}",
        ),
        (
            round(max(2.0, 5.3 + mercury["dig_score"] * 0.3 + venus["dig_score"] * 0.25 + peak_pos_ops["best_good"]["score"] * 0.25), 2),
            "ابتكار المنتجات وكفاءة الكوادر والأصول الثابتة",
            f"إطلاق خطوط إنتاج رائدة وتملك مقرات وأصول ثابتة مع استقرار الفرق التنفيذية بدعم عطارد (ب{mercury['house']}) والزهرة (ب{venus['house']}).",
            f"سنة الذروة التشغيلية والابتكارية: سنة {peak_pos_ops['age']} ({peak_pos_ops['year']} م) · {peak_pos_ops['best_good']['tasyir_ev']}",
        ),
    ]
    pos_candidates.sort(key=lambda x: x[0], reverse=True)

    neg_candidates = [
        (
            round(max(2.0, 5.7 - jupiter["dig_score"] * 0.25 - saturn["dig_score"] * 0.25 + peak_neg_fin["best_bad"]["score"] * 0.25), 2),
            "ضغوط السيولة والديون وتكاليف التشغيل",
            f"تباطؤ في تحصيل الذمم أو ارتفاع أعباء القروض والضرائب والمصروفات الثابتة يستوجب خطط تحوّط نقدي (سهم الائتمان في البيت {sigs[58]['lot_house']}).",
            f"سنة الاختبار المالي: سنة {peak_neg_fin['age']} ({peak_neg_fin['year']} م) · {peak_neg_fin['best_bad']['tasyir_ev']}",
        ),
        (
            round(max(2.0, 5.5 - mars["dig_score"] * 0.3 - sun["dig_score"] * 0.2 + peak_neg_gov["best_bad"]["score"] * 0.25), 2),
            "صراعات الهيكلة الإدارية والمنافسة والقضايا التعاقدية",
            f"احتدام المنافسة السوقية أو خلافات في مجلس الإدارة والشراكات والعقود تستلزم تدقيقاً قانونياً محكماً (المريخ ب{mars['house']} · السابع ب{sigs[54]['lot_house']}).",
            f"سنة الاختبار القيادي والتعاقدي: سنة {peak_neg_gov['age']} ({peak_neg_gov['year']} م) · {peak_neg_gov['best_bad']['transit_ev']}",
        ),
        (
            round(max(2.0, 5.4 - mercury["dig_score"] * 0.3 - saturn["dig_score"] * 0.25 + peak_neg_risk["best_bad"]["score"] * 0.25), 2),
            "المخاطر الخفية والأمن السيبراني وتسرب الكوادر",
            f"احتمالية اختلالات تشغيلية أو هدر مالي خفي ومخاطر تسريب بيانات أو دوران عمالة يوجب تشديد الرقابة والحماية الرقمية.",
            f"سنة الحذر التشغيلي والأمني: سنة {peak_neg_risk['age']} ({peak_neg_risk['year']} م) · {peak_neg_risk['best_bad']['tasyir_ev']}",
        ),
    ]
    neg_candidates.sort(key=lambda x: x[0], reverse=True)

    return {
        "diagnostics": diagnostics,
        "pos_events": [
            {"rank": i + 1, "score": sc, "domain": dom, "detail": det, "evidence": evd}
            for i, (sc, dom, det, evd) in enumerate(pos_candidates)
        ],
        "neg_events": [
            {"rank": i + 1, "score": sc, "domain": dom, "detail": det, "evidence": evd}
            for i, (sc, dom, det, evd) in enumerate(neg_candidates)
        ],
    }


def run_forecast_analysis(chart: Dict, hyleg: Dict, sigs: List[Dict], horizon_years: Optional[int] = None) -> Dict:
    target_years = max(1, int(horizon_years or 120))
    annuals = _compute_annual_transits(chart, target_years)
    yearly_timeline = _build_yearly_best_events(chart, hyleg, sigs, annuals)
    mundane_summary = extract_mundane_international_summary(chart, hyleg, sigs, yearly_timeline)
    corporate_summary = extract_corporate_summary(chart, hyleg, sigs, yearly_timeline)
    return {
        "target_years": target_years,
        "yearly_timeline": yearly_timeline,
        "mundane_summary": mundane_summary,
        "corporate_summary": corporate_summary,
    }


# ==============================================================================
# 10. بناء التقرير القابل للطباعة HTML (شامل للأفراد والدول والشركات)
# ==============================================================================
def build_printable_html(
    chart: Dict,
    hyleg: Dict,
    sigs: List[Dict],
    forecast: Dict,
    dark_screen: bool = True,
) -> str:
    gender = chart.get("gender", "ذكر")
    house_titles = get_house_titles(gender)
    wheel_svg = render_zodiac_wheel_svg(chart, hyleg, dark_theme=dark_screen)

    planet_rows = "".join(
        f"<tr><td>{p['symbol']} {html.escape(p['name_ar'])}</td><td>{html.escape(p['formatted'])}</td>"
        f"<td>{house_titles[p['house']]} (قبيسي: ب{p['quad_house']})</td><td>{'راجع ↺' if p['retro'] else 'مستقيم →'} · {html.escape(p['solar_cond'])}</td>"
        f"<td>{html.escape('، '.join(p['dig_labels']))} ({p['dig_score']})</td></tr>"
        for p in chart["planets"].values()
    )

    outer_rows = "".join(
        f"<tr><td>{op['symbol']} {html.escape(op['name_ar'])}</td><td>{html.escape(op['formatted'])}</td>"
        f"<td>{house_titles[op['house']]}</td><td>{'راجع ↺' if op['retro'] else 'مستقيم →'}</td>"
        f"<td>{html.escape(op['role'])}</td></tr>"
        for op in chart.get("outer_planets", {}).values()
    )

    node_rows = "".join(
        f"<tr><td>{nd['symbol']} {html.escape(nd['name_ar'])}</td><td>{html.escape(nd['formatted'])}</td>"
        f"<td>{house_titles[nd['house']]}</td><td>{html.escape(nd['role'])}</td></tr>"
        for nd in chart.get("nodes", {}).values()
    )

    cutter_rows = (
        "".join(
            f"<tr><td>{html.escape(c['planet_name'])}</td><td>{html.escape(c['target'])}</td>"
            f"<td>{html.escape(c['aspect'])} ({c['orb']}°)</td><td>{html.escape(c['impact_label'])}</td></tr>"
            for c in hyleg.get("hyleg_cutters", [])
        )
        if hyleg.get("hyleg_cutters")
        else '<tr><td colspan="4">لم تُرصد قواطع جيلية نحيسة مباشرة على درجة الهيلاج أو الكدخداه في الأصل.</td></tr>'
    )

    lot_rows = "".join(
        f"<tr><td>{html.escape(k)}</td><td>{html.escape(v['formatted'])}</td><td>البيت {v['house']}</td><td>{html.escape(v['formula'])}</td></tr>"
        for k, v in chart["lots"].items()
    )

    pos_accent = "#34D399" if dark_screen else "#065F46"
    neg_accent = "#F87171" if dark_screen else "#991B1B"
    border_dash = "rgba(255,255,255,0.16)" if dark_screen else "#E5DFD3"
    muted_txt = "#FFFFFF" if dark_screen else "#57534E"

    def _fmt_top3_html(events: List[Dict], accent: str) -> str:
        items = []
        for idx_e, ev in enumerate(events[:3], start=1):
            items.append(
                f"<div style='margin-bottom:6px;padding-bottom:4px;border-bottom:1px dashed {border_dash};'>"
                f"<strong style='color:{accent};'>{idx_e}. {html.escape(ev['title'])}</strong> "
                f"<small>({ev.get('prob_pct', 75)}% · {ev['score']} ن)</small><br>"
                f"<small>تسيير: {html.escape(ev['tasyir_ev'])} | عبور: {html.escape(ev['transit_ev'])}</small>"
                f"</div>"
            )
        return "".join(items)

    yearly_rows = "".join(
        f"<tr>"
        f"<td><strong>سنة {y['age']}</strong><br>{y['year']} م (عودة الشمس: {y['sr_date']})<br><small>{html.escape(y['prof_label'])} · {html.escape(y['stage'])}</small></td>"
        f"<td>{_fmt_top3_html(y.get('top_good', [y['best_good']]), pos_accent)}</td>"
        f"<td>{_fmt_top3_html(y.get('top_bad', [y['best_bad']]), neg_accent)}</td>"
        f"<td><small>{html.escape(' | '.join(y['year_hyleg_cutters'])) if y['year_hyleg_cutters'] else ('نشاط جيلي: ' + '، '.join(y['outer_active']) if y['outer_active'] else '—')}</small></td>"
        f"</tr>"
        for y in forecast.get("yearly_timeline", [])
    )

    sig_rows = "".join(
        f"<tr><td>{s['index']}</td><td><strong>{html.escape(s['title'])}</strong><br><small>{html.escape(s['category'])}</small></td>"
        f"<td>البيت {s['house']}</td><td>{html.escape(s['primary_name'])} (ب{s['primary_house']})</td><td>{html.escape(s['ruler_name'])}</td>"
        f"<td>{html.escape(s['lot_name'])}<br><small>{html.escape(s['lot_formatted'])} · {html.escape(s['lot_formula'])}</small></td>"
        f"<td>{html.escape(s['dig_labels'])} ({s['dig_score']}) — {html.escape(s['verdict'])}</td></tr>"
        for s in sigs
    )

    mundane_block = ""
    ms = forecast.get("mundane_summary")
    if ms:
        m_pos_rows = "".join(
            f"<li><strong style='color:{pos_accent};'>{e['rank']}. {html.escape(e['domain'])} (قوة {e['score']}):</strong> "
            f"{html.escape(e['detail'])} <br><small style='color:{muted_txt};'>{html.escape(e['evidence'])}</small></li>"
            for e in ms["pos_events"]
        )
        m_neg_rows = "".join(
            f"<li><strong style='color:{neg_accent};'>{e['rank']}. {html.escape(e['domain'])} (شدة {e['score']}):</strong> "
            f"{html.escape(e['detail'])} <br><small style='color:{muted_txt};'>{html.escape(e['evidence'])}</small></li>"
            for e in ms["neg_events"]
        )
        mundane_block = f"""
        <h2>قسم تفسير التنجيم الدولي (الدولة: الشعب والأمن والاقتصاد والمعيشة)</h2>
        <table>
          <thead>
            <tr>
              <th style="width:50%;color:{pos_accent};">أهم 3 أحداث ودلالات إيجابية (حالة الشعب · الأمان · المعيشة · الاقتصاد)</th>
              <th style="width:50%;color:{neg_accent};">أهم 3 أحداث ودلالات سلبية (الشعب · الأمن · الاقتصاد · المعيشة)</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><ol style="margin:4px 16px;padding:0;line-height:1.65;">{m_pos_rows}</ol></td>
              <td><ol style="margin:4px 16px;padding:0;line-height:1.65;">{m_neg_rows}</ol></td>
            </tr>
          </tbody>
        </table>
        """

    corporate_block = ""
    cs = forecast.get("corporate_summary")
    if cs:
        diag_rows = "".join(
            f"<tr><td><strong>{html.escape(d['pillar'])}</strong></td>"
            f"<td><strong>{html.escape(d['status'])}</strong></td>"
            f"<td>{html.escape(d['metric'])}</td>"
            f"<td>{html.escape(d['summary'])}</td></tr>"
            for d in cs["diagnostics"]
        )
        c_pos_rows = "".join(
            f"<li><strong style='color:{pos_accent};'>{e['rank']}. {html.escape(e['domain'])} (قوة {e['score']}):</strong> "
            f"{html.escape(e['detail'])} <br><small style='color:{muted_txt};'>{html.escape(e['evidence'])}</small></li>"
            for e in cs["pos_events"]
        )
        c_neg_rows = "".join(
            f"<li><strong style='color:{neg_accent};'>{e['rank']}. {html.escape(e['domain'])} (شدة {e['score']}):</strong> "
            f"{html.escape(e['detail'])} <br><small style='color:{muted_txt};'>{html.escape(e['evidence'])}</small></li>"
            for e in cs["neg_events"]
        )
        corporate_block = f"""
        <h2>قسم التحليل الاستشاري لتنجيم الشركات (الهيكلة الإدارية · السيولة والمالية · التمويل والديون · المخاطر)</h2>
        <table>
          <thead>
            <tr>
              <th style="width:22%;">المحور المؤسسي</th>
              <th style="width:18%;">التقييم الفلكي</th>
              <th style="width:28%;">المؤشرات الكوكبية والبيوت</th>
              <th style="width:32%;">التفسير الاستشاري التنفيذي</th>
            </tr>
          </thead>
          <tbody>{diag_rows}</tbody>
        </table>
        <table>
          <thead>
            <tr>
              <th style="width:50%;color:{pos_accent};">أهم 3 محفزات وفرص إيجابية للشركة (السيولة والأرباح · التوسع والحوكمة · الابتكار)</th>
              <th style="width:50%;color:{neg_accent};">أهم 3 مخاطر وتحديات تحذيرية للشركة (الديون والسيولة · المنافسة والإدارة · المخاطر الخفية)</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><ol style="margin:4px 16px;padding:0;line-height:1.65;">{c_pos_rows}</ol></td>
              <td><ol style="margin:4px 16px;padding:0;line-height:1.65;">{c_neg_rows}</ol></td>
            </tr>
          </tbody>
        </table>
        """

    if gender == "شركة":
        entity_label = "الشركة / المؤسسة"
        date_label = "تاريخ التأسيس / السجل التجاري"
        loc_label = "مقر التأسيس"
        sigs_heading = "رابعاً: الأدلة المئة الكاملة لتنجيم الشركات والمؤسسات (100 دليل هيكلي ومالي وتشغيلي)"
    elif gender == "دولة":
        entity_label = "الدولة / الكيان"
        date_label = "تاريخ التأسيس / الاستقلال"
        loc_label = "العاصمة / الموقع"
        sigs_heading = "رابعاً: الأدلة الكاملة للخارطة الدولية (100 دليل)"
    else:
        entity_label = "الاسم"
        date_label = "تاريخ الميلاد"
        loc_label = "الموقع"
        sigs_heading = "رابعاً: الأدلة الكاملة للخارطة الميلادية (100 دليل)"

    if dark_screen:
        screen_css = """
        body { font-family: 'IBM Plex Sans Arabic', Tahoma, Arial, sans-serif; direction: rtl; background: #05080F; color: #FFFFFF; margin: 24px; line-height: 1.6; font-size: 12.5px; }
        h1 { color: #FFFFFF; border-bottom: 2px solid #E5B869; padding-bottom: 8px; font-size: 20px; }
        h2 { color: #FFFFFF; border-bottom: 1px solid rgba(229,184,105,0.45); padding-bottom: 5px; margin-top: 22px; font-size: 16px; }
        h3 { color: #FFFFFF; font-size: 14px; margin-top: 16px; margin-bottom: 4px; }
        p, li, small, strong { color: #FFFFFF; }
        table { width: 100%; border-collapse: collapse; margin: 10px 0 16px 0; font-size: 11.5px; background: #0A101E; }
        th, td { border: 1px solid rgba(255,255,255,0.18); padding: 7px 9px; text-align: right; vertical-align: top; color: #FFFFFF; }
        th { background: #121D34; color: #FFFFFF; }
        .wheel-wrap { max-width: 460px; margin: 14px auto; text-align: center; }
        button { background: #131D34; color: #FFFFFF; border: 1.5px solid #E5B869; padding: 9px 18px; border-radius: 8px; cursor: pointer; font-weight: bold; margin-bottom: 12px; }
        """
    else:
        screen_css = """
        body { font-family: Tahoma, Arial, sans-serif; direction: rtl; background: #FFFFFF; color: #1C1917; margin: 24px; line-height: 1.55; font-size: 12px; }
        h1 { color: #1E3A5F; border-bottom: 2px solid #1E3A5F; padding-bottom: 8px; font-size: 20px; }
        h2 { color: #1E3A5F; border-bottom: 1px solid #DFD8C8; padding-bottom: 5px; margin-top: 22px; font-size: 16px; }
        h3 { color: #1C1917; font-size: 14px; margin-top: 16px; margin-bottom: 4px; }
        table { width: 100%; border-collapse: collapse; margin: 10px 0 16px 0; font-size: 11.5px; }
        th, td { border: 1px solid #D6CEBE; padding: 6px 8px; text-align: right; vertical-align: top; }
        th { background: #F3EFE6; }
        .wheel-wrap { max-width: 460px; margin: 14px auto; text-align: center; }
        button { background: #1E3A5F; color: #fff; border: none; padding: 8px 16px; border-radius: 6px; cursor: pointer; font-weight: bold; margin-bottom: 12px; }
        """

    total_yrs = forecast.get("target_years", 120)
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<title>رادار العرّاف الدولي والشركات - تطوير استرو رادار — {html.escape(chart['name'])}</title>
<style>
{screen_css}
@media print {{
  body {{ background: #FFFFFF !important; color: #111827 !important; }}
  h1, h2, h3, p, li, small, strong, th, td {{ color: #111827 !important; border-color: #CBD5E1 !important; }}
  table {{ background: #FFFFFF !important; }}
  th {{ background: #F1F5F9 !important; }}
  button {{ display: none !important; }}
  tr {{ page-break-inside: avoid; }}
}}
</style>
</head>
<body>
<button onclick="window.print()">طباعة التقرير الفلكي الكامل (PDF / طابعة)</button>
<h1>رادار العرّاف الدولي والشركات - تطوير استرو رادار (التقرير الفلكي الكامل · Swiss Ephemeris)</h1>
<p><strong>{entity_label}:</strong> {html.escape(chart['name'])} | <strong>الفئة:</strong> {html.escape(gender)} | <strong>{date_label}:</strong> {chart['birth_date']} | <strong>{loc_label}:</strong> {html.escape(chart['country_name'])} - {html.escape(chart['city_name'])} ({chart['lat']:.4f}, {chart['lon']:.4f}) | <strong>الوقت:</strong> {html.escape(chart['time_display'])}</p>
<p><strong>الطالع:</strong> {html.escape(format_deg_min_sec(chart['asc']))} ({'نهارية' if chart['is_diurnal'] else 'ليلية'} · ارتفاع الشمس {chart['sun_alt']}°) | <strong>الهيلاج:</strong> {html.escape(hyleg['hyleg_name'])} ({html.escape(hyleg['hyleg_formatted'])}) | <strong>الكدخداه:</strong> {html.escape(hyleg['alcocoden_name'])} | <strong>مفتاح التسيير:</strong> نايبود الدقيق ({NAIBOD_RATE:.6f}°/سنة بمطالع البلد)</p>
<p><small><strong>منهجية الكدخداه:</strong> {html.escape(hyleg['mechanism_ar'])} — {html.escape(' | '.join(hyleg['observations']))}</small></p>
{corporate_block}
{mundane_block}
<h2>أولاً: دائرة البروج (كل برج بيت)</h2>
<div class="wheel-wrap">{wheel_svg}</div>
<h2>ثانياً: الكواكب السبعة والكواكب الجيلية والعقدتان والأسهم</h2>
<table><thead><tr><th>الكوكب</th><th>الدرجة والبرج</th><th>البيت</th><th>السير والحال الشمسي</th><th>الحظوظ</th></tr></thead><tbody>{planet_rows}</tbody></table>
<h3>الكواكب الجيلية (أورانوس، نبتون، بلوتو — قواطع الهيلاج والتسيير والعبور)</h3>
<table><thead><tr><th>الكوكب الجيلي</th><th>الدرجة والبرج</th><th>البيت</th><th>السير</th><th>الدلالة القطعية</th></tr></thead><tbody>{outer_rows}</tbody></table>
<h3>العقدتان القمريتان (الرأس والذنب)</h3>
<table><thead><tr><th>العقدة</th><th>الدرجة والبرج</th><th>البيت</th><th>الأثر الكلاسيكي</th></tr></thead><tbody>{node_rows}</tbody></table>
<h3>قواطع الهيلاج والكدخداه المرصودة في الأصل</h3>
<table><thead><tr><th>القاطع الجيلي</th><th>المتضرر</th><th>الاتصال والدرجة</th><th>درجة القوة والأثر</th></tr></thead><tbody>{cutter_rows}</tbody></table>
<table><thead><tr><th>السهم</th><th>الموقع</th><th>البيت</th><th>المعادلة</th></tr></thead><tbody>{lot_rows}</tbody></table>
<h2>ثالثاً: السجل السنوي الشامل لتسيير المطالع والعبور (1 – {total_yrs} سنة · أهم 3 إيجابية و3 سلبية سنوياً)</h2>
<table><thead><tr><th>السنة والعمر</th><th>أهم 3 أحداث إيجابية في السنة</th><th>أهم 3 أحداث سلبية في السنة</th><th>قواطع الهيلاج والجيلية</th></tr></thead><tbody>{yearly_rows}</tbody></table>
<h2>{sigs_heading}</h2>
<table><thead><tr><th>#</th><th>الدليل</th><th>البيت</th><th>الكوكب المختص</th><th>رب البيت</th><th>السهم المرافق</th><th>الحظوظ والحكم</th></tr></thead><tbody>{sig_rows}</tbody></table>
</body>
</html>"""


# ==============================================================================
# 11. واجهة المستخدم التفاعلية في Streamlit (خلفية غامقة وألوان أمامية بيضاء ناصعة)
# ==============================================================================
def _render_df(df: pd.DataFrame) -> None:
    try:
        st.dataframe(df, width="stretch", hide_index=True)
    except TypeError:
        st.dataframe(df, use_container_width=True, hide_index=True)


def main():
    countries_list, cities_by_country, using_geonames = load_all_world_countries_and_cities()
    default_country_idx = next((i for i, c in enumerate(countries_list) if c["code"] == "SA"), 0)

    with st.sidebar:
        st.header("معطيات الخارطة (أفراد / دول / شركات)")
        gender = st.radio(
            "الفئة / نوع الكيان",
            options=["ذكر", "أنثى", "دولة", "شركة"],
            horizontal=True,
        )
        if gender == "شركة":
            st.caption("تم تفعيل وضع تنجيم الشركات والمؤسسات: أدخل تاريخ التأسيس الرسمي أو السجل التجاري لتحليل الهيكلة الإدارية والسيولة والائتمان والمنافسين والمخاطر.")
            name_lbl = "اسم الشركة / المؤسسة"
            default_name = "شركة آفاق التقنية القابضة"
            date_lbl = "تاريخ تأسيس الشركة / السجل التجاري"
            time_lbl = "تحديد وقت التأسيس (3 خيارات)"
            country_lbl = f"دولة مقر الشركة ({len(countries_list)} دولة)"
            city_lbl_prefix = "مدينة مقر الشركة"
        elif gender == "دولة":
            st.caption("تم تفعيل وضع التنجيم الدولي للدول: أدخل تاريخ تأسيس الدولة أو إعلان استقلالها لتحليل الشعب والأمن والاقتصاد والمعيشة.")
            name_lbl = "اسم الدولة / الكيان"
            default_name = "المملكة العربية السعودية"
            date_lbl = "تاريخ تأسيس الدولة / الاستقلال"
            time_lbl = "تحديد وقت التأسيس (3 خيارات)"
            country_lbl = f"الدولة ({len(countries_list)} دولة)"
            city_lbl_prefix = "عاصمة / مدينة التأسيس"
        else:
            name_lbl = "الاسم الكامل"
            default_name = "أحمد بن عبد الله"
            date_lbl = "تاريخ الميلاد"
            time_lbl = "تحديد وقت الميلاد (3 خيارات)"
            country_lbl = f"دولة الميلاد ({len(countries_list)} دولة)"
            city_lbl_prefix = "مدينة الميلاد"

        name = st.text_input(name_lbl, value=default_name)
        birth_date = st.date_input(
            date_lbl,
            value=datetime.date(1990, 5, 15) if gender in ("ذكر", "أنثى") else datetime.date(2015, 1, 15),
            min_value=datetime.date(1900, 1, 1),
            max_value=datetime.date(2035, 12, 31),
        )

        time_mode = st.selectbox(
            time_lbl,
            options=[
                "الوقت الدقيق (ساعة : دقيقة : ثانية)",
                "اختيار الطالع مباشرة",
                "الفترة التقريبية (شروق / ظهيرة / ليل)",
            ],
        )

        asc_sign_idx = 3
        asc_deg = 15
        asc_min = 0
        asc_sec = 0
        exact_time = datetime.time(8, 30, 0)
        approx_period = "مولود من بعد شروق الشمس للظهيرة"

        if time_mode == "الوقت الدقيق (ساعة : دقيقة : ثانية)":
            st.caption("أدخل الوقت الدقيق بالساعات والدقائق والثواني (نظام 24 ساعة):")
            col_h, col_m, col_s = st.columns(3)
            with col_h:
                in_hour = int(st.number_input("الساعة", min_value=0, max_value=23, value=8, step=1))
            with col_m:
                in_min = int(st.number_input("الدقيقة", min_value=0, max_value=59, value=30, step=1))
            with col_s:
                in_sec = int(st.number_input("الثانية", min_value=0, max_value=59, value=0, step=1))
            exact_time = datetime.time(in_hour, in_min, in_sec)
            st.info(f"الوقت الدقيق المعتمد: {exact_time.strftime('%H:%M:%S')}")
        elif time_mode == "اختيار الطالع مباشرة":
            asc_sign_idx = st.selectbox(
                "برج الطالع",
                options=list(range(12)),
                index=3,
                format_func=lambda idx: f"{ZODIAC_SIGNS[idx][1]} {ZODIAC_SIGNS[idx][0]}",
            )
            col_d, col_mn, col_sc = st.columns(3)
            with col_d:
                asc_deg = int(st.number_input("الدرجة", min_value=0, max_value=29, value=15))
            with col_mn:
                asc_min = int(st.number_input("الدقيقة القوسية", min_value=0, max_value=59, value=0))
            with col_sc:
                asc_sec = int(st.number_input("الثانية القوسية", min_value=0, max_value=59, value=0))
        else:
            approx_period = st.selectbox(
                "الفترة الشمسية",
                options=[
                    "مولود من بعد شروق الشمس للظهيرة",
                    "مولود من بعد الظهيرة لغروب الشمس",
                    "مولود من بعد غروب الشمس لقبل شروق الشمس اليوم التالي",
                ],
            )

        selected_country = st.selectbox(
            country_lbl,
            options=countries_list,
            index=default_country_idx,
            format_func=lambda c: f"{c['name_ar']} ({c['name_en']})",
        )
        country_cities = cities_by_country.get(selected_country["code"], [])
        city = st.selectbox(
            f"{city_lbl_prefix} ({len(country_cities)} مدينة)",
            options=country_cities[:500],
            format_func=lambda c: (
                f"{c.get('name_ar', c['name'])} ({c['name']})"
                if c.get("name_ar", c["name"]) != c["name"]
                else f"{c['name']} ({c['lat']:.2f}, {c['lon']:.2f})"
            ),
        )
        if not using_geonames:
            st.caption("لتفعيل جميع مدن العالم (24,000+ مدينة): pip install geonamescache timezonefinder")

        final_lat = float(city["lat"])
        final_lon = float(city["lon"])
        utc_offset = float(_estimate_utc_offset(
            final_lat,
            final_lon,
            birth_date,
            city.get("tz", ""),
        ))
        st.caption(f"فرق التوقيت الافتراضي المعتمد: UTC{utc_offset:+g}")
        st.caption(f"مفتاح قوس التسيير المثبت: مفتاح نايبود الدقيق ({NAIBOD_RATE:.6f}° / سنة بمطالع البلد)")

    clean_name = name.strip() or ("الشركة قيد التحليل" if gender == "شركة" else "صاحب الخارطة")
    chart = compute_natal_chart(
        name=clean_name,
        gender=gender,
        city_name=city.get("name_ar", city["name"]),
        country_name=selected_country["name_ar"],
        birth_date=birth_date,
        lat=final_lat,
        lon=final_lon,
        utc_offset=utc_offset,
        time_mode=time_mode,
        asc_sign_idx=asc_sign_idx,
        asc_deg=asc_deg,
        asc_min=asc_min,
        asc_sec=asc_sec,
        exact_time=exact_time,
        approx_period=approx_period,
        tasyir_rate=NAIBOD_RATE,
    )
    with st.sidebar:
        st.divider()
        horizon_years = int(
            st.slider(
                "نطاق سنوات التسيير والعبور (سنة)",
                min_value=10,
                max_value=120,
                value=120,
                step=5,
            )
        )

    house_titles = get_house_titles(gender)
    hyleg = extract_hyleg_and_alcocoden(chart)
    sigs = extract_all_100_significators(chart, hyleg)
    forecast = run_forecast_analysis(chart, hyleg, sigs, horizon_years=horizon_years)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("الطالع والحيز", format_deg_min_sec(chart["asc"]), f"{'نهارية' if chart['is_diurnal'] else 'ليلية'} (ارتفاع {chart['sun_alt']}°)")
    c2.metric("الهيلاج المستخرج", hyleg["hyleg_name"], f"{hyleg['hyleg_formatted']} · ب{hyleg['hyleg_house']}")
    c3.metric("الكدخداه", hyleg["alcocoden_name"], f"البيت {hyleg['alcocoden_house']} · {hyleg['hyleg_pts']} نقاط")
    c4.metric("مفتاح التسيير المثبت", "نايبود الدقيق", f"{NAIBOD_RATE:.6f}° / سنة بمطالع البلد")
    st.caption(f"المحرك: {chart['ephe_backend']} | آلية الكدخداه: {hyleg['mechanism_ar']} | {' · '.join(hyleg['observations'])}")

    if hyleg.get("hyleg_cutters"):
        badges = "".join(
            f'<span class="cutter-badge">⚠ {html.escape(c["summary"])} ({html.escape(c["impact_label"])})</span>'
            for c in hyleg["hyleg_cutters"]
        )
        st.markdown(f'<div style="margin-bottom:10px;">{badges}</div>', unsafe_allow_html=True)

    cs = forecast.get("corporate_summary")
    if cs:
        diag_cards_html = "".join(
            f"""<div class="corporate-diag-card">
            <div style="color:#E5B869;font-weight:700;font-size:14px;">◆ {html.escape(d['pillar'])}</div>
            <div style="color:#FFFFFF;font-weight:700;font-size:13.5px;margin-top:4px;">{html.escape(d['status'])}</div>
            <div style="color:#FFFFFF;font-size:12px;margin-top:3px;">{html.escape(d['metric'])}</div>
            <div style="color:#FFFFFF;font-size:12px;margin-top:4px;">{html.escape(d['summary'])}</div>
            </div>"""
            for d in cs["diagnostics"]
        )
        c_pos_html = "".join(
            f"""<div class="corporate-item">
            <div style="color:#34D399;font-weight:700;font-size:14.5px;">✦ {e['rank']}. {html.escape(e['domain'])} (قوة {e['score']})</div>
            <div style="color:#FFFFFF;font-size:13px;margin-top:4px;">{html.escape(e['detail'])}</div>
            <div style="color:#FFFFFF;font-size:12px;margin-top:3px;">{html.escape(e['evidence'])}</div>
            </div>"""
            for e in cs["pos_events"]
        )
        c_neg_html = "".join(
            f"""<div class="corporate-item">
            <div style="color:#F87171;font-weight:700;font-size:14.5px;">⚠ {e['rank']}. {html.escape(e['domain'])} (شدة {e['score']})</div>
            <div style="color:#FFFFFF;font-size:13px;margin-top:4px;">{html.escape(e['detail'])}</div>
            <div style="color:#FFFFFF;font-size:12px;margin-top:3px;">{html.escape(e['evidence'])}</div>
            </div>"""
            for e in cs["neg_events"]
        )
        st.markdown(
            f"""<div class="corporate-box">
            <div style="font-size:18px;font-weight:700;color:#FFFFFF;margin-bottom:12px;">🏢 قسم التحليل الاستشاري لتنجيم الشركات: {html.escape(chart['name'])} (الهيكلة · السيولة · الائتمان · المخاطر)</div>
            <div class="corporate-grid-4">{diag_cards_html}</div>
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px;">
              <div><div style="color:#34D399;font-weight:700;margin-bottom:8px;">أهم 3 محفزات وفرص إيجابية للشركة</div>{c_pos_html}</div>
              <div><div style="color:#F87171;font-weight:700;margin-bottom:8px;">أهم 3 مخاطر وتحديات تحذيرية للشركة</div>{c_neg_html}</div>
            </div>
            </div>""",
            unsafe_allow_html=True,
        )

    ms = forecast.get("mundane_summary")
    if ms:
        pos_items_html = "".join(
            f"""<div class="mundane-item">
            <div style="color:#34D399;font-weight:700;font-size:14.5px;">✦ {e['rank']}. {html.escape(e['domain'])} (قوة {e['score']})</div>
            <div style="color:#FFFFFF;font-size:13px;margin-top:4px;">{html.escape(e['detail'])}</div>
            <div style="color:#FFFFFF;font-size:12px;margin-top:3px;">{html.escape(e['evidence'])}</div>
            </div>"""
            for e in ms["pos_events"]
        )
        neg_items_html = "".join(
            f"""<div class="mundane-item">
            <div style="color:#F87171;font-weight:700;font-size:14.5px;">⚠ {e['rank']}. {html.escape(e['domain'])} (شدة {e['score']})</div>
            <div style="color:#FFFFFF;font-size:13px;margin-top:4px;">{html.escape(e['detail'])}</div>
            <div style="color:#FFFFFF;font-size:12px;margin-top:3px;">{html.escape(e['evidence'])}</div>
            </div>"""
            for e in ms["neg_events"]
        )
        st.markdown(
            f"""<div class="mundane-box">
            <div style="font-size:18px;font-weight:700;color:#FFFFFF;margin-bottom:10px;">🌐 قسم تفسير التنجيم الدولي للدولة: {html.escape(chart['name'])} (حالة الشعب · الأمن · الاقتصاد · المعيشة)</div>
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px;">
              <div><div style="color:#34D399;font-weight:700;margin-bottom:8px;">أهم 3 أحداث إيجابية للدولة (الشعب + الأمان + المعيشة + الاقتصاد)</div>{pos_items_html}</div>
              <div><div style="color:#F87171;font-weight:700;margin-bottom:8px;">أهم 3 أحداث سلبية للدولة (الشعب + الأمن + الاقتصاد + المعيشة)</div>{neg_items_html}</div>
            </div>
            </div>""",
            unsafe_allow_html=True,
        )

    sigs_tab_label = "الأدلة المئة للشركات (100)" if gender == "شركة" else "الأدلة المئة (100)"
    tab1, tab2, tab3, tab4 = st.tabs(["الخارطة والهيلاج", sigs_tab_label, "تسيير 120 سنة والعبور", "التقرير القابل للطباعة"])

    with tab1:
        col_w, col_t = st.columns([5, 7])
        with col_w:
            st.subheader("دائرة البروج والبيوت الكاملة")
            age_ptr = st.slider("مؤشر تسيير الطالع بمطالع البلد (سنة)", 0, hyleg["max_tasyir"], 0)
            svg_code = render_zodiac_wheel_svg(chart, hyleg, age_ptr if age_ptr > 0 else None, dark_theme=True)
            st.components.v1.html(
                f'<!DOCTYPE html><html lang="ar" dir="rtl"><body style="margin:0;background:#04070E;display:flex;justify-content:center;">{svg_code}</body></html>',
                height=475,
                scrolling=False,
            )
        with col_t:
            st.subheader("الكواكب السبعة وحظوظها ومطالعها")
            _render_df(pd.DataFrame([
                {
                    "الكوكب": f"{p['symbol']} {p['name_ar']}",
                    "الدرجة والبرج": p["formatted"],
                    "البيت": f"{house_titles[p['house']]} (قبيسي: {p['quad_house']})",
                    "السير والحال": f"{'راجع ↺' if p['retro'] else 'مستقيم →'} · {p['solar_cond']}",
                    "الحظوظ": f"{'، '.join(p['dig_labels'])} ({p['dig_score']})",
                }
                for p in chart["planets"].values()
            ]))

            st.subheader("الكواكب الجيلية (القواطع الكبرى: أورانوس، نبتون، بلوتو)")
            _render_df(pd.DataFrame([
                {
                    "الكوكب الجيلي": f"{op['symbol']} {op['name_ar']}",
                    "الدرجة والبرج": op["formatted"],
                    "البيت": house_titles[op["house"]],
                    "السير": "راجع ↺" if op["retro"] else "مستقيم →",
                    "الدور القطعي": op["role"],
                }
                for op in chart.get("outer_planets", {}).values()
            ]))

            st.subheader("العقدتان القمريتان (الرأس والذنب)")
            _render_df(pd.DataFrame([
                {
                    "العقدة": f"{nd['symbol']} {nd['name_ar']}",
                    "الدرجة والبرج": nd["formatted"],
                    "البيت": house_titles[nd["house"]],
                    "الدلالة": nd["role"],
                }
                for nd in chart.get("nodes", {}).values()
            ]))

            st.subheader("قواطع الهيلاج والكدخداه المرصودة")
            if hyleg.get("hyleg_cutters"):
                _render_df(pd.DataFrame([
                    {
                        "الكوكب القاطع": c["planet_name"],
                        "الموضع المتأثر": c["target"],
                        "الاتصال": f"{c['aspect']} (جرم {c['orb']}°)",
                        "درجة القوة والأثر": c["impact_label"],
                    }
                    for c in hyleg["hyleg_cutters"]
                ]))
            else:
                st.info("لم تُرصد قواطع جيلية نحيسة مباشرة (اقتران/تربيع/مقابلة) على درجة الهيلاج أو الكدخداه في لحظة الأصل.")

            st.subheader("الأوتاد والأسهم الأساسية" + (" والمالية للشركات" if gender == "شركة" else ""))
            _render_df(pd.DataFrame([
                {"السهم": k, "الموقع": v["formatted"], "البيت": f"البيت {v['house']}", "المعادلة": v["formula"]}
                for k, v in chart["lots"].items()
            ]))

    with tab2:
        if gender == "شركة":
            st.subheader("الأدلة المئة الكاملة لتنجيم الشركات والمؤسسات (جميع البيوت الاثني عشر)")
            search_placeholder = "بحث في أدلة الشركات (مثلاً: السيولة، الديون، مجلس الإدارة، السيبراني، التوسع)"
        else:
            st.subheader("الأدلة المئة للخارطة الميلادية (جميع البيوت الاثني عشر)")
            search_placeholder = "بحث في الأدلة (مثلاً: السحرة، الهجرة، الميراث، القرابة)"

        col_f1, col_f2 = st.columns([1, 2])
        with col_f1:
            house_filter = st.selectbox(
                "تصفية حسب البيت",
                options=[0] + list(range(1, 13)),
                format_func=lambda h: "جميع البيوت (100)" if h == 0 else house_titles[h],
            )
        with col_f2:
            sig_q = st.text_input(search_placeholder, value="")

        filtered_sigs = [
            s for s in sigs
            if (house_filter == 0 or s["house"] == house_filter)
            and (not sig_q.strip() or sig_q.strip() in s["title"] or sig_q.strip() in s["category"] or sig_q.strip() in s["lot_name"])
        ]
        _render_df(pd.DataFrame([
            {
                "#": s["index"],
                "الدليل": s["title"],
                "الباب": s["category"],
                "البيت": s["house"],
                "الكوكب المختص": f"{s['primary_name']} (ب{s['primary_house']})",
                "رب البيت": s["ruler_name"],
                "السهم المرافق": f"{s['lot_name']} ({s['lot_formatted']})",
                "الحظوظ والحكم": f"{s['dig_labels']} ({s['dig_score']}) — {s['verdict']}",
            }
            for s in filtered_sigs
        ]))

    with tab3:
        yearly_list = forecast.get("yearly_timeline", [])
        total_yrs = forecast.get("target_years", 120)
        st.subheader(f"السجل السنوي الشامل لتسيير المطالع بمفتاح نايبود والعبور (1 – {total_yrs} سنة · 3 إيجابية + 3 سلبية/سنة)")
        st.caption(
            "يحتسب النظام في كل سنة تسيير مطالع البلد (Oblique Ascension) مع مسح العبور الفلكي بـ 36 رصداً سنوياً بين عودتي الشمس "
            "لإبراز أهم 3 أحداث إيجابية وأهم 3 أحداث سلبية في كل سنة ابتداءً من تاريخ الميلاد/التأسيس."
        )

        if yearly_list:
            cutter_years_cnt = sum(1 for y in yearly_list if y["has_cutter_alert"])
            top_good_yr = max(yearly_list, key=lambda y: (y["best_good"]["score"], y["good_prob_pct"]))
            top_bad_yr = max(yearly_list, key=lambda y: (y["best_bad"]["score"], y["bad_prob_pct"]))

            ym1, ym2, ym3, ym4 = st.columns(4)
            ym1.metric("إجمالي سنوات الرصد", f"{len(yearly_list)} سنة", f"حتى عام {yearly_list[-1]['year']} م")
            ym2.metric("سنوات قواطع الهيلاج/الجيلية", f"{cutter_years_cnt} سنة", "تأثير أورانوس/نبتون/بلوتو")
            ym3.metric("أقوى سنة إيجابية", f"سنة {top_good_yr['age']} ({top_good_yr['year']} م)", f"ترجيح {top_good_yr['good_prob_pct']}%")
            ym4.metric("أشد سنة تحذيراً", f"سنة {top_bad_yr['age']} ({top_bad_yr['year']} م)", f"ترجيح {top_bad_yr['bad_prob_pct']}%")

            fc1, fc2, fc3 = st.columns([2, 2, 2])
            with fc1:
                stages_avail = ["جميع المراحل"] + list(dict.fromkeys(y["stage"] for y in yearly_list))
                stage_pick = st.selectbox("تصفية حسب المرحلة الزمنية", options=stages_avail)
            with fc2:
                year_search = st.text_input("بحث في السجل السنوي (حدث، كوكب، سنة)", value="")
            with fc3:
                only_cutters = st.checkbox("إظهار سنوات قواطع الهيلاج والكواكب الجيلية فقط", value=False)

            filtered_years = [
                y for y in yearly_list
                if (stage_pick == "جميع المراحل" or y["stage"] == stage_pick)
                and (not only_cutters or y["has_cutter_alert"])
                and (
                    not year_search.strip()
                    or year_search.strip() in str(y["year"])
                    or year_search.strip() in str(y["age"])
                    or any(year_search.strip() in e["title"] or year_search.strip() in e["tasyir_ev"] or year_search.strip() in e["transit_ev"] for e in y["top_good"] + y["top_bad"])
                    or any(year_search.strip() in c for c in y["year_hyleg_cutters"])
                )
            ]

            if filtered_years:
                inspected = st.selectbox(
                    "فحص تفاصيل سنة محددة (أهم 3 أحداث إيجابية + أهم 3 أحداث سلبية)",
                    options=filtered_years,
                    format_func=lambda y: f"سنة {y['age']} ({y['year']} م) — جيد: {y['best_good']['title'][:30]} | سيئ: {y['best_bad']['title'][:30]}",
                )
                cg, cb = st.columns(2)
                with cg:
                    good_blocks = "".join(
                        f"""<div style="margin-bottom:10px;padding-bottom:8px;border-bottom:1px dashed rgba(255,255,255,0.18);">
                        <div style="font-size:15px;font-weight:700;color:#FFFFFF;">{idx_g}. {html.escape(ev['title'])} <span style="color:#34D399;font-size:12.5px;">({ev['prob_pct']}% · {ev['score']} ن)</span></div>
                        <div style="font-size:12.5px;color:#FFFFFF;line-height:1.65;">
                        <strong>الدلالة:</strong> {html.escape(ev['desc'])}<br>
                        <strong>التسيير والعبور:</strong> {html.escape(ev['tasyir_ev'])} · {html.escape(ev['transit_ev'])}
                        </div></div>"""
                        for idx_g, ev in enumerate(inspected["top_good"], start=1)
                    )
                    st.markdown(
                        f"""<div class="year-card year-card-good">
                        <div style="color:#34D399;font-weight:700;font-size:15.5px;margin-bottom:8px;">✦ أهم 3 أحداث إيجابية في سنة {inspected['age']} ({inspected['year']} م)</div>
                        {good_blocks}
                        </div>""",
                        unsafe_allow_html=True,
                    )
                with cb:
                    cut_txt = (
                        "<div style='font-size:12.5px;color:#FFFFFF;margin-top:6px;'><strong>تنبيهات الهيلاج والجيلية:</strong> " + html.escape(" · ".join(inspected["year_hyleg_cutters"])) + "</div>"
                        if inspected["year_hyleg_cutters"]
                        else ""
                    )
                    bad_blocks = "".join(
                        f"""<div style="margin-bottom:10px;padding-bottom:8px;border-bottom:1px dashed rgba(255,255,255,0.18);">
                        <div style="font-size:15px;font-weight:700;color:#FFFFFF;">{idx_b}. {html.escape(ev['title'])} <span style="color:#F87171;font-size:12.5px;">({ev['prob_pct']}% · {ev['score']} ن)</span></div>
                        <div style="font-size:12.5px;color:#FFFFFF;line-height:1.65;">
                        <strong>التحذير:</strong> {html.escape(ev['desc'])}<br>
                        <strong>التسيير والعبور:</strong> {html.escape(ev['tasyir_ev'])} · {html.escape(ev['transit_ev'])}
                        </div></div>"""
                        for idx_b, ev in enumerate(inspected["top_bad"], start=1)
                    )
                    st.markdown(
                        f"""<div class="year-card year-card-bad">
                        <div style="color:#F87171;font-weight:700;font-size:15.5px;margin-bottom:8px;">⚠ أهم 3 أحداث سلبية في سنة {inspected['age']} ({inspected['year']} م)</div>
                        {bad_blocks}{cut_txt}
                        </div>""",
                        unsafe_allow_html=True,
                    )

                _render_df(pd.DataFrame([
                    {
                        "العمر": f"{y['age']} سنة",
                        "السنة وعودة الشمس": f"{y['year']} م ({y['sr_date']})",
                        "الانتهاء": y["prof_label"],
                        "أهم 3 أحداث إيجابية": " | ".join(f"{i+1}) {e['title']} ({e['prob_pct']}%)" for i, e in enumerate(y["top_good"])),
                        "أهم 3 أحداث سلبية": " | ".join(f"{i+1}) {e['title']} ({e['prob_pct']}%)" for i, e in enumerate(y["top_bad"])),
                        "قواطع الهيلاج والجيلية": " · ".join(y["year_hyleg_cutters"]) if y["year_hyleg_cutters"] else ("نشاط: " + "، ".join(y["outer_active"]) if y["outer_active"] else "—"),
                    }
                    for y in filtered_years
                ]))
            else:
                st.info("لا توجد سنوات مطابقة لعوامل التصفية الحالية.")

    with tab4:
        dark_report = st.checkbox("عرض التقرير بالخلفية الغامقة والنصوص البيضاء الناصعة (يتحول تلقائياً لورقي عند الطباعة)", value=True)
        printable_html = build_printable_html(chart, hyleg, sigs, forecast, dark_screen=dark_report)
        st.download_button(
            label="تحميل التقرير الشامل القابل للطباعة (HTML)",
            data=printable_html.encode("utf-8"),
            file_name=f"tasyir_report_{clean_name.replace(' ', '_')}.html",
            mime="text/html",
        )
        st.components.v1.html(printable_html, height=780, scrolling=True)


if __name__ == "__main__":
    main()
