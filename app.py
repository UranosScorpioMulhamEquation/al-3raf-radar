# -*- coding: utf-8 -*-
"""
رادار العرّاف — الإصدار الاستشاري المطور (appnew_developed.py)
متوافق تماماً مع مكتبة Swiss Ephemeris (pyswisseph) وحسابات التنجيم العربي والفارسي القديم.

أبرز التصحيحات الفلكية والبرمجية المطبقة دون أي اختصار:
1. استقبال الوقت الدقيق بالساعات والدقائق والثواني (HH:MM:SS) وحساب التوقيت العالمي بدقة الثانية مع الإبقاء على فرق التوقيت الافتراضي للمدينة تلقائياً.
2. تحديد النهارية والليلية (الحيّز) بالارتفاع الفلكي الحقيقي للشمس فوق الأفق (swe.azalt) لا بالبيوت المتساوية.
3. التسيير الفلكي الحقيقي بمطالع البلد والميل الكلي الحقيقي لمسار الشمس (swe.cotrans + Oblique Ascension)
   بتثبيت مفتاح نايبود الدقيق حصراً (0.985647335° / سنة).
4. مسح العبور السنوي بـ 36 عينة سنوياً بين عودتي الشمس (كل ~10 أيام) لعدم تفويت عبور المريخ أو التراجعات.
5. تدقيق استخراج الهيلاج والكدخداه: اشتراط اتصال الكدخداه بالهيلاج، إدراج درجة الاجتماع/الاستقبال السابق (SAN)،
   احتساب الاحتراق (Combustion) وصميم القلب (Cazimi) والعقدتين (الرأس والذنب)، وتصحيح قاعدة السواقط،
   وضبط أجرام القواطع الجيلية (أورانوس، نبتون، بلوتو) والتمييز بين الاتصال المقبل والمنصرف.
6. حساب أوتاد ورؤوس البيوت بنظام القبيسي (Alcabitius: b'B') للأسهم مع بيوت كل برج بيت (Whole Sign: b'W').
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
# 1. إعدادات الصفحة والتصميم العربي الاحترافي (RTL - Cosmic Luxury UI)
# ==============================================================================
st.set_page_config(
    page_title="رادار العرّاف الدولي - تطوير استرو رادار",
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
        --bg-space: #070A11;
        --card-bg: rgba(18, 26, 44, 0.7);
        --card-border: rgba(229, 184, 105, 0.22);
        --gold-glow: #F59E0B;
        --starlight-gold: #E5B869;
        --text-primary: #FFFFFF;
        --text-secondary: #FFFFFF;
        --accent-blue: #38BDF8;
    }

    html, body, .stApp, [data-testid="stAppViewContainer"] {
        direction: rtl !important;
        text-align: right !important;
        font-family: var(--font-main) !important;
        background-color: var(--bg-space) !important;
        background-image:
            radial-gradient(circle at 90% 10%, rgba(56, 189, 248, 0.08) 0%, transparent 40%),
            radial-gradient(circle at 10% 90%, rgba(245, 158, 11, 0.06) 0%, transparent 40%),
            linear-gradient(180deg, #070A11 0%, #0F172A 100%) !important;
        color: #FFFFFF !important;
    }

    [data-testid="stHeader"] { background: transparent !important; }
    div[data-testid="stHorizontalBlock"] { gap: 1.2rem !important; }

    /* ضمان وضوح النصوص العامة وعناوين الحقول والنصوص التوضيحية باللون الأبيض الناصع */
    [data-testid="stMarkdownContainer"],
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stMarkdownContainer"] span,
    [data-testid="stWidgetLabel"],
    [data-testid="stWidgetLabel"] p,
    [data-testid="stWidgetLabel"] label,
    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p,
    .stCaption,
    [data-testid="stRadio"] label,
    [data-testid="stCheckbox"] label,
    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary p,
    button[data-baseweb="tab"] {
        color: #FFFFFF !important;
    }

    .astro-banner {
        position: relative;
        background: linear-gradient(135deg, rgba(23, 33, 56, 0.85) 0%, rgba(13, 19, 33, 0.95) 100%);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border: 1px solid var(--card-border);
        border-radius: 18px;
        padding: 26px 32px;
        margin-bottom: 24px;
        box-shadow: 0 12px 35px -5px rgba(0, 0, 0, 0.5), 0 0 25px rgba(229, 184, 105, 0.08);
        overflow: hidden;
    }

    .astro-banner h1 {
        font-family: var(--font-title) !important;
        font-size: 32px !important;
        font-weight: 700 !important;
        margin: 0 !important;
        background: linear-gradient(135deg, #FFFFFF 10%, var(--starlight-gold) 60%, #F59E0B 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .astro-banner p {
        color: #FFFFFF !important;
        font-size: 14.5px !important;
        margin: 8px 0 0 0 !important;
        line-height: 1.7;
    }

    div[data-testid="stMetric"] {
        background: var(--card-bg) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 14px !important;
        padding: 16px 22px !important;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
    }

    div[data-testid="stMetric"] label,
    div[data-testid="stMetric"] [data-testid="stMetricLabel"],
    div[data-testid="stMetric"] [data-testid="stMetricLabel"] p {
        color: #FFFFFF !important;
        font-size: 13.5px !important;
    }

    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: #FFFFFF !important;
        font-size: 26px !important;
        font-weight: 700 !important;
    }

    div[data-baseweb="input"],
    div[data-baseweb="base-input"],
    div[data-baseweb="select"] > div {
        background: rgba(13, 19, 33, 0.85) !important;
        border: 1px solid rgba(255, 255, 255, 0.14) !important;
        border-radius: 10px !important;
        color: #FFFFFF !important;
    }

    .stTextInput input, .stNumberInput input, .stDateInput input {
        border: none !important;
        background: transparent !important;
        color: #FFFFFF !important;
        font-family: var(--font-main) !important;
        padding: 8px 12px !important;
        direction: rtl !important;
        text-align: right !important;
    }

    .stTextInput input::placeholder,
    .stNumberInput input::placeholder,
    .stDateInput input::placeholder {
        color: rgba(255, 255, 255, 0.85) !important;
        opacity: 1 !important;
    }

    div[data-baseweb="select"] input {
        border: none !important;
        background: transparent !important;
        padding: 0 !important;
        margin: 0 !important;
        color: #FFFFFF !important;
    }

    div[data-baseweb="select"] div,
    div[data-baseweb="select"] span,
    div[data-baseweb="select"] [data-testid="stMarkdownContainer"] p {
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
        text-align: right !important;
    }

    div[data-baseweb="select"] svg { fill: #FFFFFF !important; }

    .stButton > button,
    .stButton > button p,
    .stButton > button span {
        background: linear-gradient(135deg, #F59E0B 0%, #D97706 100%) !important;
        color: #070A11 !important;
        font-weight: 700 !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 10px 26px !important;
    }

    section[data-testid="stSidebar"] {
        background: rgba(9, 14, 25, 0.92) !important;
        border-left: 1px solid rgba(255, 255, 255, 0.08) !important;
        direction: rtl !important;
        text-align: right !important;
        color: #FFFFFF !important;
    }

    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 {
        color: #FFFFFF !important;
    }

    .year-card {
        background: rgba(18, 26, 44, 0.82);
        border: 1px solid rgba(229, 184, 105, 0.25);
        border-radius: 14px;
        padding: 16px 20px;
        margin-bottom: 12px;
        color: #FFFFFF !important;
    }
    .year-card-good { border-right: 4px solid #10B981; }
    .year-card-bad { border-right: 4px solid #EF4444; }
    .cutter-badge {
        display: inline-block;
        background: rgba(190, 18, 60, 0.22);
        border: 1px solid rgba(244, 63, 94, 0.45);
        color: #FDA4AF;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 12px;
        margin-left: 6px;
        margin-bottom: 4px;
    }

    .mundane-box {
        background: linear-gradient(135deg, rgba(16, 28, 48, 0.92) 0%, rgba(12, 20, 36, 0.96) 100%);
        border: 1px solid rgba(56, 189, 248, 0.35);
        border-radius: 16px;
        padding: 20px 24px;
        margin: 14px 0 18px 0;
        color: #FFFFFF !important;
    }
    .mundane-item {
        background: rgba(7, 10, 17, 0.65);
        border: 1px solid rgba(255, 255, 255, 0.08);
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
        <h1>☉ رادار العرّاف الدولي - تطوير استرو رادار (Swiss Ephemeris الدقيق)</h1>
        <p style="font-weight: 500; color: #E2E8F0; margin-bottom: 4px;">المنظومة الفلكية العربية والفارسية القديمة والتنجيم الدولي بدقة الثواني ومطالع البلد لمدة 120 سنة</p>
        <p style="font-size: 13px; color: #94A3B8;">الوقت الدقيق (HH:MM:SS) • التسيير بمطالع نايبود (120 سنة) • أهم 3 أحداث إيجابية و3 سلبية سنوياً • التنجيم الدولي للدول • الأدلة المئة</p>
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
# 3. الثوابت الفلكية العربية والفارسية القديمة + الكواكب الجيلية + العقدتان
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
    "Uranus": (swe.URANUS, "أورانوس", "♅", "قاطع جيلي: المفاجآت والقطيعة والانقلابات السريعة"),
    "Neptune": (swe.NEPTUNE, "نبتون", "♆", "قاطع جيلي: الغموض والوهم والخفاء والعلل الباطنية"),
    "Pluto": (swe.PLUTO, "بلوتو", "♇", "قاطع جيلي: الجذور والتحولات القسرية والأزمات الكبرى"),
}

NODES_LABELS = {
    "NorthNode": ("الرأس (العقدة الشمالية)", "☊", "يزيد ويمد الدلالة عند الاقتران (طبيعة سعد)"),
    "SouthNode": ("الذنب (العقدة الجنوبية)", "☋", "ينقص ويقطع الدلالة عند الاقتران (طبيعة نحس)"),
}

# الأجرام التنجيمية الكلاسيكية (أنصاف الأجرام عند البيروني والقبيسي)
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
    """إرجاع (خط الطول البروجي، خط العرض البروجي، السرعة اليومية للطول، المسافة)."""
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
    """تحويل الإحداثيات البروجية إلى استوائية (المطلع المستقيم RA والميل Decl) عبر swe.cotrans."""
    res = swe.cotrans((lon, lat_ecl, 1.0), -abs(eps))
    return norm_deg(res[0]), float(res[1])


def oblique_ascension(lon: float, lat_ecl: float, geo_lat: float, eps: float) -> float:
    """حساب المطلع البلدي (Oblique Ascension) لدرجة معينة عند عرض جغرافي محدد."""
    ra, decl = ecliptic_to_equatorial(lon, lat_ecl, eps)
    safe_phi = max(-66.0, min(66.0, geo_lat))
    tan_prod = math.tan(math.radians(safe_phi)) * math.tan(math.radians(decl))
    tan_prod = max(-0.9999, min(0.9999, tan_prod))
    ad = math.degrees(math.asin(tan_prod))
    return norm_deg(ra - ad)


def oa_to_ecliptic_lon(target_oa: float, geo_lat: float, eps: float) -> float:
    """تحويل المطلع البلدي المسير (OA) إلى خط الطول البروجي المقابل بدقة ثانية قوسية."""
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
    """حساب الارتفاع الفلكي الحقيقي للشمس فوق الأفق عبر swe.azalt (لتحديد النهارية والليلية بيقين)."""
    try:
        xin = (sun_lon, sun_lat, 1.0)
        xaz = swe.azalt(jd_ut, swe.ECL2HOR, (geo_lon, geo_lat, 0.0), 1013.25, 15.0, xin)
        return float(xaz[1])
    except Exception:
        return 0.0


def find_prenatal_syzygy(jd_ut: float) -> Dict:
    """استخراج درجة الاجتماع أو الاستقبال السابق للولادة (SAN) بدقة Swiss Ephemeris."""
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
# 5. حساب وقت الميلاد بالخيارات الثلاثة (بما فيها الساعات والدقائق والثواني)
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

    # تنقيح متدرج حتى دقة نصف ثانية زمنية (< 0.002°)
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

    # حساب الشروق والغروب الظاهري (الحافة العليا للشمس مع الانكسار الجوي) كما في التنجيم الكلاسيكي
    mtransit_flag = getattr(swe, "CALC_MTRANSIT", getattr(swe, "CALC_MTRANS", 4))
    jd_sunrise = _calc_event(swe.CALC_RISE, jd_start, 6.0)
    jd_noon = _calc_event(mtransit_flag, jd_sunrise, 6.0)
    jd_sunset = _calc_event(swe.CALC_SET, jd_noon, 6.0)
    jd_next_sunrise = _calc_event(swe.CALC_RISE, jd_sunset, 12.0)

    if approx_period == "مولود من بعد شروق الشمس للظهيرة":
        jd_mid = (jd_sunrise + jd_noon) / 2.0
    elif approx_period == "مولود من بعد الظهيرة لغروب الشمس":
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
# 6. حساب الخارطة الميلادية ورسمة دائرة البروج SVG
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

    # تحديد الحيز (النهارية/الليلية) بالارتفاع الفلكي الحقيقي للشمس فوق الأفق (swe.azalt)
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

    # العقدتان القمريتان (الرأس والذنب - Mean Node المعتمدة في التنجيم العربي الكلاسيكي)
    nn_lon, nn_lat, _nn_d, nn_spd = _calc_planet_full(jd_ut, swe.MEAN_NODE)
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
        f"الاجتماع/الاستقبال السابق ({syzygy['kind']})": {"lon": syzygy["lon"], "house": whole_sign_house(syzygy["lon"], asc), "formatted": format_deg_min_sec(syzygy["lon"]), "formula": "درجة النيرين السابقة للولادة (SAN)"},
    }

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


def render_zodiac_wheel_svg(chart: Dict, hyleg: Optional[Dict] = None, directed_age: Optional[int] = None) -> str:
    cx, cy = 270.0, 270.0
    r_outer, r_sign, r_house, r_center = 246.0, 202.0, 166.0, 72.0
    asc_sign_idx = int(norm_deg(chart["asc"]) // 30) % 12
    asc_start = asc_sign_idx * 30.0

    def _xy(r: float, ang_deg: float) -> Tuple[float, float]:
        rad = math.radians(ang_deg)
        return cx + r * math.cos(rad), cy - r * math.sin(rad)

    parts = [
        '<svg viewBox="0 0 540 540" xmlns="http://www.w3.org/2000/svg" style="max-width:460px;width:100%;height:auto;display:block;margin:auto;font-family:Tahoma,Arial,sans-serif;">',
        f'<circle cx="{cx}" cy="{cy}" r="{r_outer}" fill="#FBF9F5" stroke="#1E3A5F" stroke-width="1.5"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{r_sign}" fill="#FFFFFF" stroke="#B8B0A0" stroke-width="1"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{r_house}" fill="#FFFFFF" stroke="#E5DFD3" stroke-width="1"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{r_center}" fill="#F3EFE6" stroke="#1E3A5F" stroke-width="1.1"/>',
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
        stroke = "#1E3A5F" if h_off % 3 == 0 else "#DFD8C8"
        sw = "1.4" if h_off % 3 == 0 else "0.8"
        parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{sw}"/>')
        parts.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" dominant-baseline="central" font-size="11" font-weight="bold" fill="#1C1917">{s_sym} {s_name}</text>')
        parts.append(f'<text x="{hx:.1f}" y="{hy:.1f}" text-anchor="middle" dominant-baseline="central" font-size="10.5" fill="#57534E">{h_off + 1}</text>')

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
        col = "#9A3412" if p["is_mal"] else "#1E3A5F"
        parts.append(f'<line x1="{dx:.1f}" y1="{dy:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" stroke="#D6CEBE" stroke-width="0.9"/>')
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
        parts.append(f'<line x1="{dx:.1f}" y1="{dy:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" stroke="#E9D5FF" stroke-width="0.9" stroke-dasharray="2 2"/>')
        parts.append(f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="3.6" fill="#7E22CE"/>')
        parts.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="middle" dominant-baseline="central" font-size="9.5" font-weight="bold" fill="#6B21A8">{op["symbol"]} {op["name_ar"]}</text>')

    for nid, n_col in (("NorthNode", "#0F766E"), ("SouthNode", "#B91C1C")):
        nd = chart.get("nodes", {}).get(nid)
        if nd:
            n_ang = 180.0 + norm_deg(nd["lon"] - asc_start)
            nx, ny = _xy(r_house - 6.0, n_ang)
            parts.append(f'<text x="{nx:.1f}" y="{ny:.1f}" text-anchor="middle" dominant-baseline="central" font-size="10.5" font-weight="bold" fill="{n_col}">{nd["symbol"]}</text>')

    fort_ang = 180.0 + norm_deg(chart["lots"]["سهم السعادة"]["lon"] - asc_start)
    fx, fy = _xy(r_house - 34.0, fort_ang)
    parts.append(f'<text x="{fx:.1f}" y="{fy:.1f}" text-anchor="middle" dominant-baseline="central" font-size="9.5" font-weight="bold" fill="#14532D">⊗ السعادة</text>')

    if hyleg:
        hy_ang = 180.0 + norm_deg(hyleg["hyleg_lon"] - asc_start)
        hx1, hy1 = _xy(r_sign + 3.0, hy_ang)
        parts.append(f'<circle cx="{hx1:.1f}" cy="{hy1:.1f}" r="4.2" fill="none" stroke="#B45309" stroke-width="1.8"/>')

    if directed_age is not None and directed_age > 0:
        dir_asc_lon = oa_to_ecliptic_lon(
            chart["asc_oa"] + directed_age * chart.get("tasyir_rate", NAIBOD_RATE),
            chart["lat"],
            chart["eps"],
        )
        d_ang = 180.0 + norm_deg(dir_asc_lon - asc_start)
        px1, py1 = _xy(r_outer + 2.0, d_ang)
        px2, py2 = _xy(r_center, d_ang)
        parts.append(f'<line x1="{px1:.1f}" y1="{py1:.1f}" x2="{px2:.1f}" y2="{py2:.1f}" stroke="#B45309" stroke-width="1.8" stroke-dasharray="4 3"/>')
        parts.append(f'<circle cx="{px1:.1f}" cy="{py1:.1f}" r="4.5" fill="#B45309"/>')

    sect_lbl = "خارطة نهارية (شمس فوق الأفق)" if chart["is_diurnal"] else "خارطة ليلية (شمس تحت الأفق)"
    parts.append(f'<text x="{cx}" y="{cy - 14}" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#1C1917">{sect_lbl}</text>')
    parts.append(f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" font-size="10.5" fill="#44403C">{chart["birth_date"]}</text>')
    parts.append(f'<text x="{cx}" y="{cy + 21}" text-anchor="middle" font-size="9.5" fill="#78716C">{html.escape(chart["city_name"])}</text>')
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

    # اشتراط الشرط المزدوج: وقوع الدليل في موضع هيلاجي + وجود كدخداه ناظر له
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

    # أثر العقدتين القمريتين (الرأس والذنب) بالاقتران الدقيق
    for nid, nd in nodes.items():
        asp_n = detect_aspect(nd["lon"], h_lon, 3.0)
        if asp_n and asp_n[0] == "اقتران":
            if nid == "NorthNode":
                observations.append(f"اقتران الرأس بالهيلاج (جرم {asp_n[1]:.2f}°)")
            else:
                observations.append(f"اقتران الذنب القاطع بالهيلاج (جرم {asp_n[1]:.2f}°)")

    # فحص القواطع الجيلية (أورانوس، نبتون، بلوتو) بأجرام دقيقة (≤ 3.0° للهيلاج و ≤ 2.5° للكدخداه)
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
# 8. استخراج الأدلة الـ 100 الكاملة للخارطة الميلادية (برؤوس بيوت القبيسي + البروج)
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
# 9. محرك التسيير بمطالع البلد + العبور الفلكي الحقيقي (36 رصداً سنوياً بين عودتي الشمس)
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

# قوالب التنجيم الدولي للدول (تعمل على مدى 1–120 سنة من تأسيس الدولة وتغطي الشعب والأمن والاقتصاد والمعيشة)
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


def find_solar_return_jd(natal_jd: float, natal_sun_lon: float, age: int) -> float:
    """إيجاد لحظة عودة الشمس السنوية الدقيقة (Solar Return) عبر Swiss Ephemeris."""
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
    """مسح العبور السنوي بـ 36 رصداً سنوياً (كل ~10.1 يوم) بين عودتي الشمس لعدم تفويت أي عبور للمريخ أو التراجعات."""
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

    # التسيير بمطالع البلد (Oblique Ascension Primary Direction) بدلاً من مجرد جمع الدرجة البروجية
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

    # العبور الفلكي الحقيقي (مسح جميع العينات الـ 36 لاقتناص أدق جرم وتاريخ)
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
        for tr_key, lim, holder_name in (("Saturn", 3.0, "sat"), ("Mars", 2.8, "mar"), ("Jupiter", 3.2, "jup")):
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


def _stage_name_for_age(age: int) -> str:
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
    is_state = chart.get("gender") == "دولة"
    templates = MUNDANE_TEMPLATES if is_state else DOMAIN_TEMPLATES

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
                "stage": _stage_name_for_age(age),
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
    """استخراج خلاصة التنجيم الدولي (أهم 3 أحداث سلبية + أهم 3 أحداث إيجابية تخص الشعب والأمن والاقتصاد والمعيشة)."""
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


def run_forecast_analysis(chart: Dict, hyleg: Dict, sigs: List[Dict], horizon_years: Optional[int] = None) -> Dict:
    target_years = max(1, int(horizon_years or 120))
    annuals = _compute_annual_transits(chart, target_years)
    yearly_timeline = _build_yearly_best_events(chart, hyleg, sigs, annuals)
    mundane_summary = extract_mundane_international_summary(chart, hyleg, sigs, yearly_timeline)
    return {
        "target_years": target_years,
        "yearly_timeline": yearly_timeline,
        "mundane_summary": mundane_summary,
    }


# ==============================================================================
# 10. بناء التقرير القابل للطباعة HTML
# ==============================================================================
def build_printable_html(chart: Dict, hyleg: Dict, sigs: List[Dict], forecast: Dict) -> str:
    wheel_svg = render_zodiac_wheel_svg(chart, hyleg)

    planet_rows = "".join(
        f"<tr><td>{p['symbol']} {html.escape(p['name_ar'])}</td><td>{html.escape(p['formatted'])}</td>"
        f"<td>{HOUSE_TITLES[p['house']]} (قبيسي: ب{p['quad_house']})</td><td>{'راجع ↺' if p['retro'] else 'مستقيم →'} · {html.escape(p['solar_cond'])}</td>"
        f"<td>{html.escape('، '.join(p['dig_labels']))} ({p['dig_score']})</td></tr>"
        for p in chart["planets"].values()
    )

    outer_rows = "".join(
        f"<tr><td>{op['symbol']} {html.escape(op['name_ar'])}</td><td>{html.escape(op['formatted'])}</td>"
        f"<td>{HOUSE_TITLES[op['house']]}</td><td>{'راجع ↺' if op['retro'] else 'مستقيم →'}</td>"
        f"<td>{html.escape(op['role'])}</td></tr>"
        for op in chart.get("outer_planets", {}).values()
    )

    node_rows = "".join(
        f"<tr><td>{nd['symbol']} {html.escape(nd['name_ar'])}</td><td>{html.escape(nd['formatted'])}</td>"
        f"<td>{HOUSE_TITLES[nd['house']]}</td><td>{html.escape(nd['role'])}</td></tr>"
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

    def _fmt_top3_html(events: List[Dict], accent: str) -> str:
        items = []
        for idx_e, ev in enumerate(events[:3], start=1):
            items.append(
                f"<div style='margin-bottom:6px;padding-bottom:4px;border-bottom:1px dashed #E5DFD3;'>"
                f"<strong style='color:{accent};'>{idx_e}. {html.escape(ev['title'])}</strong> "
                f"<small>({ev.get('prob_pct', 75)}% · {ev['score']} ن)</small><br>"
                f"<small>تسيير: {html.escape(ev['tasyir_ev'])} | عبور: {html.escape(ev['transit_ev'])}</small>"
                f"</div>"
            )
        return "".join(items)

    yearly_rows = "".join(
        f"<tr>"
        f"<td><strong>سنة {y['age']}</strong><br>{y['year']} م (عودة الشمس: {y['sr_date']})<br><small>{html.escape(y['prof_label'])} · {html.escape(y['stage'])}</small></td>"
        f"<td>{_fmt_top3_html(y.get('top_good', [y['best_good']]), '#065F46')}</td>"
        f"<td>{_fmt_top3_html(y.get('top_bad', [y['best_bad']]), '#991B1B')}</td>"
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
            f"<li><strong style='color:#065F46;'>{e['rank']}. {html.escape(e['domain'])} (قوة {e['score']}):</strong> "
            f"{html.escape(e['detail'])} <br><small style='color:#57534E;'>{html.escape(e['evidence'])}</small></li>"
            for e in ms["pos_events"]
        )
        m_neg_rows = "".join(
            f"<li><strong style='color:#991B1B;'>{e['rank']}. {html.escape(e['domain'])} (شدة {e['score']}):</strong> "
            f"{html.escape(e['detail'])} <br><small style='color:#57534E;'>{html.escape(e['evidence'])}</small></li>"
            for e in ms["neg_events"]
        )
        mundane_block = f"""
        <h2>قسم تفسير التنجيم الدولي (الدولة: الشعب والأمن والاقتصاد والمعيشة)</h2>
        <table>
          <thead>
            <tr>
              <th style="width:50%;color:#065F46;">أهم 3 أحداث ودلالات إيجابية (حالة الشعب · الأمان · المعيشة · الاقتصاد)</th>
              <th style="width:50%;color:#991B1B;">أهم 3 أحداث ودلالات سلبية (الشعب · الأمن · الاقتصاد · المعيشة)</th>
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

    total_yrs = forecast.get("target_years", 120)
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<title>رادار العرّاف الدولي - تطوير استرو رادار — {html.escape(chart['name'])}</title>
<style>
body {{ font-family: Tahoma, Arial, sans-serif; direction: rtl; color: #1C1917; margin: 24px; line-height: 1.55; font-size: 12px; }}
h1 {{ color: #1E3A5F; border-bottom: 2px solid #1E3A5F; padding-bottom: 8px; font-size: 20px; }}
h2 {{ color: #1E3A5F; border-bottom: 1px solid #DFD8C8; padding-bottom: 5px; margin-top: 22px; font-size: 16px; }}
h3 {{ color: #1C1917; font-size: 14px; margin-top: 16px; margin-bottom: 4px; }}
table {{ width: 100%; border-collapse: collapse; margin: 10px 0 16px 0; font-size: 11.5px; }}
th, td {{ border: 1px solid #D6CEBE; padding: 6px 8px; text-align: right; vertical-align: top; }}
th {{ background: #F3EFE6; }}
.wheel-wrap {{ max-width: 460px; margin: 14px auto; text-align: center; }}
button {{ background: #1E3A5F; color: #fff; border: none; padding: 8px 16px; border-radius: 6px; cursor: pointer; font-weight: bold; margin-bottom: 12px; }}
@media print {{ button {{ display: none; }} tr {{ page-break-inside: avoid; }} }}
</style>
</head>
<body>
<button onclick="window.print()">طباعة التقرير الفلكي الكامل (PDF / طابعة)</button>
<h1>رادار العرّاف الدولي - تطوير استرو رادار (التقرير الفلكي الكامل · Swiss Ephemeris)</h1>
<p><strong>الاسم / الكيان:</strong> {html.escape(chart['name'])} | <strong>الجنس / الفئة:</strong> {html.escape(chart['gender'])} | <strong>تاريخ الميلاد / التأسيس:</strong> {chart['birth_date']} | <strong>الموقع:</strong> {html.escape(chart['country_name'])} - {html.escape(chart['city_name'])} ({chart['lat']:.4f}, {chart['lon']:.4f}) | <strong>الوقت:</strong> {html.escape(chart['time_display'])}</p>
<p><strong>الطالع:</strong> {html.escape(format_deg_min_sec(chart['asc']))} ({'نهارية' if chart['is_diurnal'] else 'ليلية'} · ارتفاع الشمس {chart['sun_alt']}°) | <strong>الهيلاج:</strong> {html.escape(hyleg['hyleg_name'])} ({html.escape(hyleg['hyleg_formatted'])}) | <strong>الكدخداه:</strong> {html.escape(hyleg['alcocoden_name'])} | <strong>مفتاح التسيير:</strong> نايبود الدقيق ({NAIBOD_RATE:.6f}°/سنة بمطالع البلد)</p>
<p><small><strong>منهجية الكدخداه:</strong> {html.escape(hyleg['mechanism_ar'])} — {html.escape(' | '.join(hyleg['observations']))}</small></p>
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
<h2>رابعاً: الأدلة الكاملة للخارطة الميلادية (100 دليل)</h2>
<table><thead><tr><th>#</th><th>الدليل</th><th>البيت</th><th>الكوكب المختص</th><th>رب البيت</th><th>السهم المرافق</th><th>الحظوظ والحكم</th></tr></thead><tbody>{sig_rows}</tbody></table>
</body>
</html>"""


# ==============================================================================
# 11. واجهة المستخدم التفاعلية في Streamlit (بإدخال الساعات والدقائق والثواني)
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
        st.header("معطيات الخارطة الميلادية / الدولية")
        name = st.text_input("الاسم الكامل / اسم الدولة", value="أحمد بن عبد الله")
        gender = st.radio("الجنس", options=["ذكر", "أنثى", "دولة"], horizontal=True)
        if gender == "دولة":
            st.caption("تم تفعيل وضع التنجيم الدولي للدول: أدخل تاريخ تأسيس الدولة أو إعلان استقلالها لتحليل الشعب والأمن والاقتصاد والمعيشة.")
        birth_date = st.date_input(
            "تاريخ الميلاد / تأسيس الدولة",
            value=datetime.date(1990, 5, 15),
            min_value=datetime.date(1900, 1, 1),
            max_value=datetime.date(2035, 12, 31),
        )

        time_mode = st.selectbox(
            "تحديد وقت الميلاد (3 خيارات)",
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
                "الفترة الشمسية للميلاد",
                options=[
                    "مولود من بعد شروق الشمس للظهيرة",
                    "مولود من بعد الظهيرة لغروب الشمس",
                    "مولود من بعد غروب الشمس لقبل شروق الشمس اليوم التالي",
                ],
            )

        selected_country = st.selectbox(
            f"دولة الميلاد ({len(countries_list)} دولة)",
            options=countries_list,
            index=default_country_idx,
            format_func=lambda c: f"{c['name_ar']} ({c['name_en']})",
        )
        country_cities = cities_by_country.get(selected_country["code"], [])
        city = st.selectbox(
            f"مدينة الميلاد ({len(country_cities)} مدينة)",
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

    clean_name = name.strip() or "صاحب الخارطة"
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

    ms = forecast.get("mundane_summary")
    if ms:
        pos_items_html = "".join(
            f"""<div class="mundane-item">
            <div style="color:#34D399;font-weight:700;font-size:14.5px;">✦ {e['rank']}. {html.escape(e['domain'])} (قوة {e['score']})</div>
            <div style="color:#E2E8F0;font-size:13px;margin-top:4px;">{html.escape(e['detail'])}</div>
            <div style="color:#94A3B8;font-size:12px;margin-top:3px;">{html.escape(e['evidence'])}</div>
            </div>"""
            for e in ms["pos_events"]
        )
        neg_items_html = "".join(
            f"""<div class="mundane-item">
            <div style="color:#F87171;font-weight:700;font-size:14.5px;">⚠ {e['rank']}. {html.escape(e['domain'])} (شدة {e['score']})</div>
            <div style="color:#E2E8F0;font-size:13px;margin-top:4px;">{html.escape(e['detail'])}</div>
            <div style="color:#94A3B8;font-size:12px;margin-top:3px;">{html.escape(e['evidence'])}</div>
            </div>"""
            for e in ms["neg_events"]
        )
        st.markdown(
            f"""<div class="mundane-box">
            <div style="font-size:18px;font-weight:700;color:#38BDF8;margin-bottom:10px;">🌐 قسم تفسير التنجيم الدولي للدولة: {html.escape(chart['name'])} (حالة الشعب · الأمن · الاقتصاد · المعيشة)</div>
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px;">
              <div><div style="color:#34D399;font-weight:700;margin-bottom:8px;">أهم 3 أحداث إيجابية للدولة (الشعب + الأمان + المعيشة + الاقتصاد)</div>{pos_items_html}</div>
              <div><div style="color:#F87171;font-weight:700;margin-bottom:8px;">أهم 3 أحداث سلبية للدولة (الشعب + الأمن + الاقتصاد + المعيشة)</div>{neg_items_html}</div>
            </div>
            </div>""",
            unsafe_allow_html=True,
        )

    tab1, tab2, tab3, tab4 = st.tabs(["الخارطة والهيلاج", "الأدلة المئة (100)", "تسيير 120 سنة والعبور", "التقرير القابل للطباعة"])

    with tab1:
        col_w, col_t = st.columns([5, 7])
        with col_w:
            st.subheader("دائرة البروج والبيوت الكاملة")
            age_ptr = st.slider("مؤشر تسيير الطالع بمطالع البلد (سنة)", 0, hyleg["max_tasyir"], 0)
            svg_code = render_zodiac_wheel_svg(chart, hyleg, age_ptr if age_ptr > 0 else None)
            st.components.v1.html(
                f'<!DOCTYPE html><html lang="ar" dir="rtl"><body style="margin:0;display:flex;justify-content:center;">{svg_code}</body></html>',
                height=475,
                scrolling=False,
            )
        with col_t:
            st.subheader("الكواكب السبعة وحظوظها ومطالعها")
            _render_df(pd.DataFrame([
                {
                    "الكوكب": f"{p['symbol']} {p['name_ar']}",
                    "الدرجة والبرج": p["formatted"],
                    "البيت": f"{HOUSE_TITLES[p['house']]} (قبيسي: {p['quad_house']})",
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
                    "البيت": HOUSE_TITLES[op["house"]],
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
                    "البيت": HOUSE_TITLES[nd["house"]],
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
                st.info("لم تُرصد قواطع جيلية نحيسة مباشرة (اقتران/تربيع/مقابلة) على درجة الهيلاج أو الكدخداه في لحظة الولادة.")

            st.subheader("الأوتاد والأسهم الأساسية")
            _render_df(pd.DataFrame([
                {"السهم": k, "الموقع": v["formatted"], "البيت": f"البيت {v['house']}", "المعادلة": v["formula"]}
                for k, v in chart["lots"].items()
            ]))

    with tab2:
        st.subheader("الأدلة المئة للخارطة الميلادية (جميع البيوت الاثني عشر)")
        col_f1, col_f2 = st.columns([1, 2])
        with col_f1:
            house_filter = st.selectbox(
                "تصفية حسب البيت",
                options=[0] + list(range(1, 13)),
                format_func=lambda h: "جميع البيوت (100)" if h == 0 else HOUSE_TITLES[h],
            )
        with col_f2:
            sig_q = st.text_input("بحث في الأدلة (مثلاً: السحرة، الهجرة، الميراث، القرابة)", value="")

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
                        f"""<div style="margin-bottom:10px;padding-bottom:8px;border-bottom:1px dashed rgba(255,255,255,0.12);">
                        <div style="font-size:15px;font-weight:700;color:#F8FAFC;">{idx_g}. {html.escape(ev['title'])} <span style="color:#34D399;font-size:12.5px;">({ev['prob_pct']}% · {ev['score']} ن)</span></div>
                        <div style="font-size:12.5px;color:#CBD5E1;line-height:1.65;">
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
                        "<div style='font-size:12.5px;color:#FDA4AF;margin-top:6px;'><strong>تنبيهات الهيلاج والجيلية:</strong> " + html.escape(" · ".join(inspected["year_hyleg_cutters"])) + "</div>"
                        if inspected["year_hyleg_cutters"]
                        else ""
                    )
                    bad_blocks = "".join(
                        f"""<div style="margin-bottom:10px;padding-bottom:8px;border-bottom:1px dashed rgba(255,255,255,0.12);">
                        <div style="font-size:15px;font-weight:700;color:#F8FAFC;">{idx_b}. {html.escape(ev['title'])} <span style="color:#F87171;font-size:12.5px;">({ev['prob_pct']}% · {ev['score']} ن)</span></div>
                        <div style="font-size:12.5px;color:#CBD5E1;line-height:1.65;">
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
        printable_html = build_printable_html(chart, hyleg, sigs, forecast)
        st.download_button(
            label="تحميل التقرير الشامل القابل للطباعة (HTML)",
            data=printable_html.encode("utf-8"),
            file_name=f"tasyir_report_{clean_name.replace(' ', '_')}.html",
            mime="text/html",
        )
        st.components.v1.html(printable_html, height=780, scrolling=True)


if __name__ == "__main__":
    main()
