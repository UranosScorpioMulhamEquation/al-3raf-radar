import datetime
import html
import math
from typing import Dict, List, Optional, Tuple

import pandas as pd
import streamlit as st
import swisseph as swe
import os
import uuid
# ==================== إعدادات الأمان ونظام الترخيص ====================
KEY_FILE = "license.key"


def get_machine_id() -> str:
    return hex(uuid.getnode())


def generate_password(mid: str) -> str:
    digits = ''.join(filter(str.isdigit, mid))
    if not digits:
        try:
            digits = str(int(mid, 16))
        except Exception:
            return "Error"
    num = int(digits)
    result = round(abs(num / 2 * 3.14))
    return str(result)[:6]


if 'authenticated' not in st.session_state:
    st.session_state['authenticated'] = os.path.exists(KEY_FILE)

if not st.session_state['authenticated']:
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
            st.session_state['authenticated'] = True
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
    page_title="رادار العرّاف | استرو رادار",
    page_icon="🪐",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    /* استدعاء خطوط عربية فاخرة ومحسنة للشاشات الرقمية */
    @import url('https://fonts.googleapis.com/css2?family=Amiri:wght@700&family=IBM+Plex+Sans+Arabic:wght@300;400;500;600;700&display=swap');

    :root {
        --font-main: 'IBM Plex Sans Arabic', -apple-system, BlinkMacSystemFont, sans-serif;
        --font-title: 'Amiri', Georgia, serif;
        --bg-space: #070A11;
        --card-bg: rgba(18, 26, 44, 0.7);
        --card-border: rgba(229, 184, 105, 0.22);
        --gold-glow: #F59E0B;
        --starlight-gold: #E5B869;
        --text-primary: #F8FAFC;
        --text-secondary: #94A3B8;
        --accent-blue: #38BDF8;
    }

    /* ---------------- 1. ضبط الخلفية والخطوط والاتجاه العام ---------------- */
    html, body, [class*="css"], .stApp {
        direction: rtl !important;
        text-align: right !important;
        font-family: var(--font-main) !important;
        background-color: var(--bg-space) !important;
        background-image: 
            radial-gradient(circle at 90% 10%, rgba(56, 189, 248, 0.08) 0%, transparent 40%),
            radial-gradient(circle at 10% 90%, rgba(245, 158, 11, 0.06) 0%, transparent 40%),
            linear-gradient(180deg, #070A11 0%, #0F172A 100%) !important;
        color: var(--text-primary) !important;
    }

    /* شريط الرأس الافتراضي في Streamlit */
    [data-testid="stHeader"] {
        background: transparent !important;
    }

    /* ---------------- 2. البانر الرئيسي الفاخر (Astro Banner) ---------------- */
    .astro-banner {
        position: relative;
        background: linear-gradient(135deg, rgba(23, 33, 56, 0.85) 0%, rgba(13, 19, 33, 0.95) 100%);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border: 1px solid var(--card-border);
        border-radius: 18px;
        padding: 26px 32px;
        margin-bottom: 24px;
        box-shadow: 0 12px 35px -5px rgba(0, 0, 0, 0.5), 
                    0 0 25px rgba(229, 184, 105, 0.08);
        overflow: hidden;
    }

    /* هالة ضوئية خافتة أعلى البانر */
    .astro-banner::before {
        content: "";
        position: absolute;
        top: -40%;
        right: 15%;
        width: 250px;
        height: 250px;
        background: radial-gradient(circle, rgba(229, 184, 105, 0.15) 0%, transparent 70%);
        pointer-events: none;
        border-radius: 50%;
    }

    .astro-banner h1 {
        font-family: var(--font-title) !important;
        font-size: 32px !important;
        font-weight: 700 !important;
        margin: 0 !important;
        background: linear-gradient(135deg, #FFFFFF 10%, var(--starlight-gold) 60%, #F59E0B 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: -0.5px;
        display: flex;
        align-items: center;
        gap: 12px;
    }

    .astro-banner p {
        color: var(--text-secondary) !important;
        font-size: 14.5px !important;
        margin: 8px 0 0 0 !important;
        line-height: 1.7;
        font-weight: 400;
    }

    /* ---------------- 3. بطاقات المقاييس والإحصائيات (Metrics) ---------------- */
    div[data-testid="stMetric"] {
        background: var(--card-bg) !important;
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 14px !important;
        padding: 16px 22px !important;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
    }

    div[data-testid="stMetric"]:hover {
        border-color: rgba(229, 184, 105, 0.45) !important;
        transform: translateY(-3px);
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.5), 0 0 20px rgba(229, 184, 105, 0.15);
    }

    div[data-testid="stMetric"] label {
        color: var(--text-secondary) !important;
        font-size: 13.5px !important;
        font-weight: 500 !important;
    }

    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: #FFFFFF !important;
        font-size: 28px !important;
        font-weight: 700 !important;
        font-family: var(--font-main) !important;
        text-shadow: 0 0 15px rgba(229, 184, 105, 0.2);
    }

    /* ---------------- 4. حقول الإدخال والتحكم (Forms & Inputs) ---------------- */
    .stTextInput input, .stNumberInput input, .stDateInput input, .stTimeInput input {
        background: rgba(13, 19, 33, 0.8) !important;
        color: #FFFFFF !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        border-radius: 10px !important;
        padding: 10px 14px !important;
        direction: rtl !important;
        text-align: right !important;
        font-family: var(--font-main) !important;
        transition: all 0.25s ease;
    }

    .stTextInput input:focus, .stNumberInput input:focus {
        border-color: var(--starlight-gold) !important;
        box-shadow: 0 0 12px rgba(229, 184, 105, 0.3) !important;
    }

    div[data-baseweb="select"] > div {
        background: rgba(13, 19, 33, 0.8) !important;
        color: #FFFFFF !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        border-radius: 10px !important;
        direction: rtl !important;
        text-align: right !important;
    }

    .stSelectbox label, .stTextInput label, .stDateInput label, .stRadio label {
        color: var(--text-primary) !important;
        font-weight: 500 !important;
        font-size: 13.5px !important;
    }

    /* ---------------- 5. الأزرار التفاعلية (Interactive Buttons) ---------------- */
    .stButton > button {
        background: linear-gradient(135deg, #F59E0B 0%, #D97706 100%) !important;
        color: #070A11 !important;
        font-weight: 700 !important;
        font-family: var(--font-main) !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 10px 26px !important;
        letter-spacing: 0.3px;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 15px rgba(217, 119, 6, 0.3) !important;
    }

    .stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 25px rgba(245, 158, 11, 0.5) !important;
        background: linear-gradient(135deg, #FBBF24 0%, #E58614 100%) !important;
    }

    .stButton > button:active {
        transform: translateY(0) !important;
    }

    /* ---------------- 6. القائمة الجانبية (Sidebar) ---------------- */
    section[data-testid="stSidebar"] {
        background: rgba(9, 14, 25, 0.92) !important;
        backdrop-filter: blur(25px);
        border-left: 1px solid rgba(255, 255, 255, 0.08) !important;
        direction: rtl !important;
        text-align: right !important;
    }

    /* ---------------- 7. شريط التمرير المخصص (Custom Scrollbar) ---------------- */
    ::-webkit-scrollbar {
        width: 7px;
        height: 7px;
    }
    ::-webkit-scrollbar-track {
        background: #070A11;
    }
    ::-webkit-scrollbar-thumb {
        background: #1E293B;
        border-radius: 4px;
        border: 1px solid rgba(229, 184, 105, 0.15);
    }
    ::-webkit-scrollbar-thumb:hover {
        background: #334155;
    }

    /* ---------------- 8. وضع الطباعة ---------------- */
    @media print {
        section[data-testid="stSidebar"], .stButton, .stDownloadButton {
            display: none !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==============================================================================
# عرض البانر مع الأيقونة الفلكية
# ==============================================================================
st.markdown(
    """
    <div class="astro-banner">
        <h1>☉ رادار العرّاف — تطوير استرو رادار</h1>
        <p style="font-weight: 500; color: #E2E8F0; margin-bottom: 4px;">المنظومة الاستكشافية المتقدمة لتحليل المدارات والتوقعات الفلكية بأسلوب رقمي دقيق</p>
        <p style="font-size: 13px; color: #94A3B8;">استخراج الهيلاج والكدخداه • الأدلة المئة للبيوت الاثني عشر • تسيير الأدلة والعبور (±1 سنة) • تقرير قابل للطباعة</p>
    </div>
    """,
    unsafe_allow_html=True,
)
# ==============================================================================
# 2. قاعدة بيانات دول العالم ومدنها (محلية مدمجة داخل الكود بالكامل)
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
    "JO": {"name": "الأردن", "cities": [
        {"name": "عمّان", "lat": 31.9454, "lon": 35.9284, "pop": 4007526, "tz": "Asia/Amman"},
    ]},
    "LB": {"name": "لبنان", "cities": [
        {"name": "بيروت", "lat": 33.8938, "lon": 35.5018, "pop": 2424000, "tz": "Asia/Beirut"},
    ]},
    "PS": {"name": "فلسطين", "cities": [
        {"name": "القدس", "lat": 31.7683, "lon": 35.2137, "pop": 936425, "tz": "Asia/Jerusalem"},
        {"name": "غزة", "lat": 31.5017, "lon": 34.4668, "pop": 590481, "tz": "Asia/Gaza"},
    ]},
    "KW": {"name": "الكويت", "cities": [
        {"name": "مدينة الكويت", "lat": 29.3759, "lon": 47.9774, "pop": 3000000, "tz": "Asia/Kuwait"},
    ]},
    "QA": {"name": "قطر", "cities": [
        {"name": "الدوحة", "lat": 25.2854, "lon": 51.5310, "pop": 2382000, "tz": "Asia/Qatar"},
    ]},
    "BH": {"name": "البحرين", "cities": [
        {"name": "المنامة", "lat": 26.2285, "lon": 50.5860, "pop": 635000, "tz": "Asia/Bahrain"},
    ]},
    "OM": {"name": "سلطنة عُمان", "cities": [
        {"name": "مسقط", "lat": 23.5880, "lon": 58.3829, "pop": 1720000, "tz": "Asia/Muscat"},
    ]},
    "YE": {"name": "اليمن", "cities": [
        {"name": "صنعاء", "lat": 15.3694, "lon": 44.1910, "pop": 2957000, "tz": "Asia/Aden"},
    ]},
    "MA": {"name": "المغرب", "cities": [
        {"name": "الدار البيضاء", "lat": 33.5731, "lon": -7.5898, "pop": 3359818, "tz": "Africa/Casablanca"},
        {"name": "الرباط", "lat": 34.0209, "lon": -6.8416, "pop": 577827, "tz": "Africa/Casablanca"},
    ]},
    "DZ": {"name": "الجزائر", "cities": [
        {"name": "الجزائر", "lat": 36.7538, "lon": 3.0588, "pop": 3915811, "tz": "Africa/Algiers"},
    ]},
    "TN": {"name": "تونس", "cities": [
        {"name": "تونس", "lat": 36.8065, "lon": 10.1815, "pop": 1056247, "tz": "Africa/Tunis"},
    ]},
    "LY": {"name": "ليبيا", "cities": [
        {"name": "طرابلس", "lat": 32.8872, "lon": 13.1913, "pop": 1176000, "tz": "Africa/Tripoli"},
    ]},
    "SD": {"name": "السودان", "cities": [
        {"name": "الخرطوم", "lat": 15.5007, "lon": 32.5599, "pop": 5274321, "tz": "Africa/Khartoum"},
    ]},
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
                    return round((off.total_seconds() / 3600.0) * 2) / 2.0
            except Exception:
                pass
    return round((lon / 15.0) * 2) / 2.0


@st.cache_data(show_spinner=False)
def load_all_world_countries_and_cities() -> Tuple[List[Dict], Dict[str, List[Dict]], bool]:
    """استدعاء كافة دول العالم ومدنها عبر دوال مكتبة geonamescache محلياً دون تضخيم حجم الملف."""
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
# 3. الثوابت الفلكية العربية والفارسية القديمة
# ==============================================================================
PLANETS_SWE = {
    "Sun": (swe.SUN, "الشمس", "☉", True, False, 19, 69.5, 120),
    "Moon": (swe.MOON, "القمر", "☽", True, False, 25, 66.5, 108),
    "Mercury": (swe.MERCURY, "عطارد", "☿", False, False, 20, 48.0, 76),
    "Venus": (swe.VENUS, "الزهرة", "♀", True, False, 8, 45.0, 82),
    "Mars": (swe.MARS, "المريخ", "♂", False, True, 15, 40.5, 66),
    "Jupiter": (swe.JUPITER, "المشتري", "♃", True, False, 12, 45.5, 79),
    "Saturn": (swe.SATURN, "زحل", "♄", False, True, 30, 43.5, 57),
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


def whole_sign_house(point_lon: float, asc_lon: float) -> int:
    asc_s = int(norm_deg(asc_lon) // 30) % 12
    pt_s = int(norm_deg(point_lon) // 30) % 12
    return ((pt_s - asc_s) % 12) + 1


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


def detect_aspect(lon1: float, lon2: float, max_orb: float = 6.0) -> Optional[Tuple[str, float, bool, bool]]:
    dist = angular_dist(lon1, lon2)
    aspects = [
        (0.0, "اقتران", False, False),
        (60.0, "تسديس", False, True),
        (90.0, "تربيع", True, False),
        (120.0, "تثليث", False, True),
        (180.0, "مقابلة", True, False),
    ]
    for target, name, is_hard, is_soft in aspects:
        orb = abs(dist - target)
        if orb <= max_orb:
            return (name, orb, is_hard, is_soft)
    return None


def essential_dignity(planet_id: str, lon: float, is_diurnal: bool) -> Tuple[int, List[str]]:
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
    if trip == planet_id or sign[6] == planet_id:
        score += 3
        labels.append("مثلثة")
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


# ==============================================================================
# 4. حساب وقت الميلاد بالخيارات الثلاثة (اختيار الطالع / ساعة ودقيقة / 3 فترات شمسية)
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
        local_midnight_utc.hour + local_midnight_utc.minute / 60.0,
    )
    best_jd = jd0 + 0.5
    best_diff = 360.0
    step = 5.0 / (24.0 * 60.0)
    for i in range(289):
        jd = jd0 + i * step
        _, ascmc = swe.houses(jd, lat, lon, b"W")
        diff = angular_dist(ascmc[0], target_asc)
        if diff < best_diff:
            best_diff = diff
            best_jd = jd
    fine_step = 15.0 / (24.0 * 3600.0)
    refined_jd = best_jd
    for j in range(-20, 21):
        jd = best_jd + j * fine_step
        _, ascmc = swe.houses(jd, lat, lon, b"W")
        diff = angular_dist(ascmc[0], target_asc)
        if diff < best_diff:
            best_diff = diff
            refined_jd = jd
    return refined_jd


def resolve_birth_jd_ut(
    birth_date: datetime.date,
    lat: float,
    lon: float,
    utc_offset: float,
    time_mode: str,
    asc_sign_idx: int,
    asc_deg: int,
    exact_time: datetime.time,
    approx_period: str,
) -> Tuple[float, str, Optional[float]]:
    if time_mode == "ساعة ودقيقة ميلاد":
        local_dt = datetime.datetime.combine(birth_date, exact_time)
        utc_dt = local_dt - datetime.timedelta(hours=utc_offset)
        ut_hour = utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0
        jd_ut = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, ut_hour)
        return jd_ut, f"{exact_time.strftime('%H:%M')} (ساعة ودقيقة دقيقة)", None

    if time_mode == "اختيار الطالع مباشرة":
        target_asc = norm_deg((asc_sign_idx % 12) * 30.0 + max(0, min(29, asc_deg)))
        jd_ut = _find_jd_for_ascendant(birth_date, lat, lon, utc_offset, target_asc)
        _, _, _, ut_h = swe.revjul(jd_ut)
        local_h = (ut_h + utc_offset) % 24.0
        hh = int(local_h)
        mm = int(round((local_h - hh) * 60)) % 60
        return jd_ut, f"طالع مختار: {asc_deg}° {ZODIAC_SIGNS[asc_sign_idx][0]} (الوقت الموافق ≈ {hh:02d}:{mm:02d})", target_asc

    local_midnight_utc = datetime.datetime(birth_date.year, birth_date.month, birth_date.day) - datetime.timedelta(
        hours=utc_offset
    )
    jd_start = swe.julday(
        local_midnight_utc.year,
        local_midnight_utc.month,
        local_midnight_utc.day,
        local_midnight_utc.hour + local_midnight_utc.minute / 60.0,
    )
    geopos = (lon, lat, 0.0)

    def _calc_event(flag: int, jd_ref: float, fallback_offset_h: float) -> float:
        for ephe_flag in (swe.FLG_SWIEPH, swe.FLG_MOSEPH):
            for call_args in (
                (jd_ref, swe.SUN, flag, geopos, 0.0, 0.0, ephe_flag),
                (jd_ref, swe.SUN, "", ephe_flag, flag, geopos, 0.0, 0.0),
            ):
                try:
                    res_flag, tret = swe.rise_trans(*call_args)
                    if res_flag >= 0 and tret:
                        return float(tret[0])
                except Exception:
                    continue
        return jd_ref + fallback_offset_h / 24.0

    disc_center = getattr(swe, "BIT_DISC_CENTER", 256)
    mtransit_flag = getattr(swe, "CALC_MTRANSIT", getattr(swe, "CALC_MTRANS", 4))
    jd_sunrise = _calc_event(swe.CALC_RISE | disc_center, jd_start, 6.0)
    jd_noon = _calc_event(mtransit_flag, jd_start, 12.0)
    jd_sunset = _calc_event(swe.CALC_SET | disc_center, jd_start, 18.0)
    jd_next_sunrise = _calc_event(swe.CALC_RISE | disc_center, jd_sunset, 30.0)

    if approx_period == "مولود من بعد شروق الشمس للظهيرة":
        jd_mid = (jd_sunrise + jd_noon) / 2.0
    elif approx_period == "مولود من بعد الظهيرة لغروب الشمس":
        jd_mid = (jd_noon + jd_sunset) / 2.0
    else:
        jd_mid = (jd_sunset + jd_next_sunrise) / 2.0

    _, _, _, ut_h = swe.revjul(jd_mid)
    local_h = (ut_h + utc_offset) % 24.0
    hh = int(local_h)
    mm = int(round((local_h - hh) * 60)) % 60
    return jd_mid, f"{approx_period} (الوسط الفلكي ≈ {hh:02d}:{mm:02d})", None


# ==============================================================================
# 5. حساب الخارطة الميلادية ورسمة دائرة البروج SVG
# ==============================================================================
def _calc_planet_lon(jd_ut: float, swe_id: int) -> Tuple[float, float]:
    xx = None
    for ephe_flag in (swe.FLG_SWIEPH | swe.FLG_SPEED, swe.FLG_MOSEPH | swe.FLG_SPEED):
        try:
            xx, _ = swe.calc_ut(jd_ut, swe_id, ephe_flag)
            break
        except Exception:
            continue
    if xx is None:
        xx, _ = swe.calc_ut(jd_ut, swe_id, swe.FLG_MOSEPH | swe.FLG_SPEED)
    return norm_deg(xx[0]), float(xx[3])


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
    exact_time: datetime.time,
    approx_period: str,
) -> Dict:
    swe.set_ephe_path("")
    safe_lat = max(-89.0, min(89.0, float(lat)))
    safe_lon = float(lon)
    jd_ut, time_display, forced_asc = resolve_birth_jd_ut(
        birth_date, safe_lat, safe_lon, utc_offset,
        time_mode, asc_sign_idx, asc_deg, exact_time, approx_period,
    )

    _cusps, ascmc = swe.houses(jd_ut, safe_lat, safe_lon, b"W")
    asc = forced_asc if forced_asc is not None else norm_deg(ascmc[0])
    mc = norm_deg(ascmc[1])
    dsc = norm_deg(asc + 180.0)
    ic = norm_deg(mc + 180.0)

    raw_lons = {}
    raw_speeds = {}
    for pid, (swe_id, *_rest) in PLANETS_SWE.items():
        p_lon, spd = _calc_planet_lon(jd_ut, swe_id)
        raw_lons[pid] = p_lon
        raw_speeds[pid] = spd

    sun_house = whole_sign_house(raw_lons["Sun"], asc)
    is_diurnal = 7 <= sun_house <= 12

    planets = {}
    for pid, (_swe_id, name_ar, sym, is_ben, is_mal, *_yrs) in PLANETS_SWE.items():
        p_lon = raw_lons[pid]
        speed = raw_speeds[pid]
        dig_score, dig_labels = essential_dignity(pid, p_lon, is_diurnal)
        planets[pid] = {
            "id": pid,
            "name_ar": name_ar,
            "symbol": sym,
            "lon": p_lon,
            "formatted": format_deg_min(p_lon),
            "house": whole_sign_house(p_lon, asc),
            "speed": speed,
            "retro": speed < 0,
            "is_ben": is_ben,
            "is_mal": is_mal,
            "dig_score": dig_score,
            "dig_labels": dig_labels,
        }

    sun_lon = planets["Sun"]["lon"]
    moon_lon = planets["Moon"]["lon"]
    fortune_lon = norm_deg(asc + moon_lon - sun_lon) if is_diurnal else norm_deg(asc + sun_lon - moon_lon)
    spirit_lon = norm_deg(asc + sun_lon - moon_lon) if is_diurnal else norm_deg(asc + moon_lon - sun_lon)

    lots = {
        "سهم السعادة": {"lon": fortune_lon, "house": whole_sign_house(fortune_lon, asc), "formatted": format_deg_min(fortune_lon), "formula": "الطالع + القمر - الشمس" if is_diurnal else "الطالع + الشمس - القمر"},
        "سهم الغيب (الروح)": {"lon": spirit_lon, "house": whole_sign_house(spirit_lon, asc), "formatted": format_deg_min(spirit_lon), "formula": "الطالع + الشمس - القمر" if is_diurnal else "الطالع + القمر - الشمس"},
        "سهم الطالع": {"lon": asc, "house": 1, "formatted": format_deg_min(asc), "formula": "درجة الطالع الأصلية"},
        "سهم العاشر": {"lon": mc, "house": whole_sign_house(mc, asc), "formatted": format_deg_min(mc), "formula": "درجة وسط السماء (العاشر)"},
        "سهم السابع": {"lon": dsc, "house": 7, "formatted": format_deg_min(dsc), "formula": "درجة الطالع + 180°"},
        "سهم الرابع": {"lon": ic, "house": whole_sign_house(ic, asc), "formatted": format_deg_min(ic), "formula": "درجة وسط السماء + 180°"},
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
        "time_display": time_display,
        "is_diurnal": is_diurnal,
        "asc": asc,
        "mc": mc,
        "dsc": dsc,
        "ic": ic,
        "planets": planets,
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
        tx, ty = _xy(r_center + 30.0 + tier * 20.0, scr_ang)
        col = "#9A3412" if p["is_mal"] else "#1E3A5F"
        parts.append(f'<line x1="{dx:.1f}" y1="{dy:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" stroke="#D6CEBE" stroke-width="0.9"/>')
        parts.append(f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="3.4" fill="{col}"/>')
        parts.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="middle" dominant-baseline="central" font-size="10" font-weight="bold" fill="{col}">{p["symbol"]} {p["name_ar"]}</text>')

    fort_ang = 180.0 + norm_deg(chart["lots"]["سهم السعادة"]["lon"] - asc_start)
    fx, fy = _xy(r_house - 14.0, fort_ang)
    parts.append(f'<text x="{fx:.1f}" y="{fy:.1f}" text-anchor="middle" dominant-baseline="central" font-size="9.5" font-weight="bold" fill="#14532D">⊗ السعادة</text>')

    if hyleg:
        hy_ang = 180.0 + norm_deg(hyleg["hyleg_lon"] - asc_start)
        hx1, hy1 = _xy(r_sign + 3.0, hy_ang)
        parts.append(f'<circle cx="{hx1:.1f}" cy="{hy1:.1f}" r="4.2" fill="none" stroke="#B45309" stroke-width="1.8"/>')

    if directed_age is not None and directed_age > 0:
        d_ang = 180.0 + norm_deg((chart["asc"] + directed_age) - asc_start)
        px1, py1 = _xy(r_outer + 2.0, d_ang)
        px2, py2 = _xy(r_center, d_ang)
        parts.append(f'<line x1="{px1:.1f}" y1="{py1:.1f}" x2="{px2:.1f}" y2="{py2:.1f}" stroke="#B45309" stroke-width="1.8" stroke-dasharray="4 3"/>')
        parts.append(f'<circle cx="{px1:.1f}" cy="{py1:.1f}" r="4.5" fill="#B45309"/>')

    sect_lbl = "خارطة نهارية" if chart["is_diurnal"] else "خارطة ليلية"
    parts.append(f'<text x="{cx}" y="{cy - 14}" text-anchor="middle" font-size="11.5" font-weight="bold" fill="#1C1917">{sect_lbl}</text>')
    parts.append(f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" font-size="10.5" fill="#44403C">{chart["birth_date"]}</text>')
    parts.append(f'<text x="{cx}" y="{cy + 21}" text-anchor="middle" font-size="9.5" fill="#78716C">{html.escape(chart["city_name"])}</text>')
    parts.append("</svg>")
    return "".join(parts)


# ==============================================================================
# 6. استخراج الهيلاج والكدخداه والعمر الافتراضي الفلكي
# ==============================================================================
def extract_hyleg_and_alcocoden(chart: Dict) -> Dict:
    hyleg_houses = {1, 7, 9, 10, 11}
    planets = chart["planets"]
    asc = chart["asc"]
    fortune = chart["lots"]["سهم السعادة"]
    is_diurnal = chart["is_diurnal"]

    if is_diurnal:
        if planets["Sun"]["house"] in hyleg_houses:
            h_name, h_type, h_lon, h_house = "الشمس", "Sun", planets["Sun"]["lon"], planets["Sun"]["house"]
        elif planets["Moon"]["house"] in hyleg_houses:
            h_name, h_type, h_lon, h_house = "القمر", "Moon", planets["Moon"]["lon"], planets["Moon"]["house"]
        elif fortune["house"] in hyleg_houses:
            h_name, h_type, h_lon, h_house = "سهم السعادة", "Fortune", fortune["lon"], fortune["house"]
        else:
            h_name, h_type, h_lon, h_house = "الطالع", "Ascendant", asc, 1
    else:
        if planets["Moon"]["house"] in hyleg_houses:
            h_name, h_type, h_lon, h_house = "القمر", "Moon", planets["Moon"]["lon"], planets["Moon"]["house"]
        elif planets["Sun"]["house"] in hyleg_houses:
            h_name, h_type, h_lon, h_house = "الشمس", "Sun", planets["Sun"]["lon"], planets["Sun"]["house"]
        elif fortune["house"] in hyleg_houses:
            h_name, h_type, h_lon, h_house = "سهم السعادة", "Fortune", fortune["lon"], fortune["house"]
        else:
            h_name, h_type, h_lon, h_house = "الطالع", "Ascendant", asc, 1

    breakdown = dignity_breakdown_at_lon(h_lon, is_diurnal)
    candidates = sorted(
        [pid for pid, (sc, _lbls) in breakdown.items() if sc > 0],
        key=lambda pid: (breakdown[pid][0], essential_dignity(pid, planets[pid]["lon"], is_diurnal)[0]),
        reverse=True,
    )

    sign_idx = int(norm_deg(h_lon) // 30) % 12
    alcocoden = ZODIAC_SIGNS[sign_idx][2]
    for cand in candidates:
        if cand == h_type or detect_aspect(planets[cand]["lon"], h_lon, 10.0):
            alcocoden = cand
            break

    alc = planets[alcocoden]
    alc_score, alc_labels = essential_dignity(alcocoden, alc["lon"], is_diurnal)
    _, _, _, _, _, ym, ymid, yg = PLANETS_SWE[alcocoden]

    if alc["house"] in {1, 4, 7, 10} and alc_score >= 3 and not alc["retro"]:
        base_years = yg
        years_kind = "السنين الكبرى"
    elif alc["house"] in {1, 4, 7, 10, 2, 5, 8, 11} or alc_score >= 0:
        base_years = ymid
        years_kind = "السنين الوسطى"
    else:
        base_years = ym
        years_kind = "السنين الصغرى"

    total_years = float(base_years)
    adjustments = [f"الأساس ({years_kind} لكوكب {alc['name_ar']}): {base_years} سنة"]

    for other_id in ("Jupiter", "Venus", "Saturn", "Mars"):
        if other_id == alcocoden:
            continue
        asp = detect_aspect(alc["lon"], planets[other_id]["lon"], 7.0)
        if not asp:
            continue
        other_minor = PLANETS_SWE[other_id][5]
        other_name = planets[other_id]["name_ar"]
        other_sc, _ = essential_dignity(other_id, planets[other_id]["lon"], is_diurnal)
        if other_id in ("Jupiter", "Venus") and (asp[0] == "اقتران" or asp[3]):
            total_years += other_minor
            adjustments.append(f"+ {other_minor} سنة لاتصال السعد ({other_name} — {asp[0]})")
        elif other_id in ("Saturn", "Mars") and (asp[0] == "اقتران" or asp[2]):
            if other_sc >= 4:
                pen = round(other_minor * 0.25)
            elif alc_score < 0:
                pen = round(other_minor * 0.6)
            else:
                pen = round(other_minor * 0.4)
            total_years -= pen
            adjustments.append(f"- {pen} سنة لاتصال النحس ({other_name} — {asp[0]})")

    if alc["retro"]:
        total_years -= 5
        adjustments.append("- 5 سنوات لكون الكدخداه راجعاً في سيره")

    estimated_lifespan = max(24, min(120, int(round(total_years))))
    max_tasyir = 90 if estimated_lifespan >= 90 else estimated_lifespan

    hyleg_pts, hyleg_pt_labels = breakdown[alcocoden]
    hyleg_pt_str = "، ".join(hyleg_pt_labels) if hyleg_pt_labels else "رب البرج"
    alc_labels_str = "، ".join(alc_labels)
    mechanism_ar = (
        f"مفاضلة الحظوظ الخمسة ({hyleg_pts} نقاط في درجة الهيلاج: {hyleg_pt_str}) "
        f"· {years_kind} · {alc_labels_str}"
    )

    return {
        "hyleg_name": h_name,
        "hyleg_type": h_type,
        "hyleg_lon": h_lon,
        "hyleg_formatted": format_deg_min(h_lon),
        "hyleg_house": h_house,
        "alcocoden_id": alcocoden,
        "alcocoden_name": alc["name_ar"],
        "alcocoden_house": alc["house"],
        "years_kind": years_kind,
        "base_years": base_years,
        "estimated_lifespan": estimated_lifespan,
        "max_tasyir": max_tasyir,
        "alc_labels": alc_labels_str,
        "hyleg_pts": hyleg_pts,
        "hyleg_pt_str": hyleg_pt_str,
        "mechanism_ar": mechanism_ar,
        "adjustments": adjustments,
    }


# ==============================================================================
# 7. استخراج الأدلة الـ 100 الكاملة للخارطة الميلادية (جميع البيوت الـ 12)
# ==============================================================================
def _house_ruler(asc_lon: float, h_num: int) -> str:
    asc_sign = int(norm_deg(asc_lon) // 30) % 12
    return ZODIAC_SIGNS[(asc_sign + h_num - 1) % 12][2]


def _house_cusp_lon(asc_lon: float, h_num: int) -> float:
    asc_sign = int(norm_deg(asc_lon) // 30) % 12
    return norm_deg(((asc_sign + h_num - 1) % 12) * 30.0 + (asc_lon % 30.0))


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
        return _house_cusp_lon(asc, h)

    def r_lon(h: int) -> float:
        return p_lon(_house_ruler(asc, h))

    # تماماً 100 دليل شاملة جميع البيوت الـ 12 والفئات المطلوبة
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
        ("دليل الزوج / الزوجة (القرين الأساسي)", "البيت 7 · الزواج والشراكات", 7, "سهم الزواج", "الطالع + الزهرة - زحل (أو الشمس للأنثى)", norm_deg(asc + p_lon("Venus") - p_lon("Saturn")) if gender == "ذكر" else norm_deg(asc + p_lon("Sun") - p_lon("Venus")), "Venus" if gender == "ذكر" else "Sun"),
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
        if sc >= 4 and not p_obj["retro"]:
            verdict = "دليل قوي وسعيد في موضعه"
        elif sc >= 1 and not p_obj["retro"]:
            verdict = "دليل معتدل ومستقر"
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
                "primary_formatted": p_obj["formatted"],
                "ruler_name": pl[ruler_id]["name_ar"],
                "lot_name": lot_name,
                "lot_formula": lot_formula,
                "lot_lon": lot_lon,
                "lot_formatted": format_deg_min(lot_lon),
                "lot_house": whole_sign_house(lot_lon, asc),
                "dig_score": sc,
                "dig_labels": "، ".join(lbls),
                "verdict": verdict,
            }
        )
    return result


# ==============================================================================
# 8. محرك تسيير الأدلة + العبور الفلكي الحقيقي (المراحل العمرية + نافذة ± 1 سنة)
# ==============================================================================
DOMAIN_TEMPLATES = [
    # سلبية
    ("health_acute", "negative", 1, 63, 43, "وعكة صحية حادة أو إرهاق جسدي أو عارض طارئ", "الصحة والبدن", "مؤشر على حرارة أو إصابة عابرة أو ضعف مناعة يستدعي عناية طبية ووقاية."),
    ("health_chronic", "negative", 1, 63, 42, "تراجع في الحيوية أو عارض صحي باطني يحتاج متابعة", "الصحة والبدن", "ثقل في البدن أو تعب مزمن يظهر أثره عند اقتران زحل أو تربيعه لدليل الصحة."),
    ("father_concern", "negative", 1, 63, 24, "ظرف دقيق يمس الأب أو تراجع في أحواله الصحية أو المهنية", "الأهل (الدرجة الأولى)", "ضغط فلكي على دليل الأب يوجب الانتباه لصحته وأحواله المعيشية."),
    ("mother_concern", "negative", 1, 63, 78, "متاعب أو وعكة تخص الأم أو انشغال بالأسرة", "الأهل (الدرجة الأولى)", "اتصال نحيس بدليل الأم أو سهمها يثير قلقاً أسرياً أو حاجة لرعايتها."),
    ("siblings_friction", "negative", 1, 63, 16, "خلاف أو قطيعة أو ظرف صعب يخص أحد الإخوة أو الأخوات", "الإخوة والأقارب", "توتر في بيت الإخوة قد ينتج عن سوء تفاهم أو أزمة يمر بها أحدهم."),
    ("relatives_blood", "negative", 1, 63, 25, "أزمة عائلية أو فقد أو خلاف بين الأقارب بصلة الدم (الدرجة 1-4)", "الأهل والأقارب", "تأثر دليل العشيرة والنسب والأجداد والأعمام والأخوال بعبور ثقيل وتسيير ضاغط."),
    ("school_travel_short", "negative", 1, 25, 23, "تعثر دراسي أو صعوبة في التكيف التعليمي أو الانتقال المدرسي", "التعليم والمحيط القريب", "ضغط على دليل عطارد والبيت الثالث يسبب تشتتاً أو تغييراً مفاجئاً في الدراسة."),
    ("family_home_change", "negative", 1, 63, 32, "اضطراب في السكن أو انتقال عائلي قسري أو متاعب عقارية", "السكن والعقار", "اهتزاز استقرار البيت الرابع يدل على تغيير مسكن بغير رغبة أو أعطال ومصاريف سكنية."),
    ("secret_envy_occult", "negative", 1, 63, 94, "تعرّض لأذى خفي أو حسد شديد أو مكيدة من أعداء سريين", "الأعداء السريون والخفاء", "انكشاف تسيير الثاني عشر نحو النحوس مع عبور ضاغط يشير لعداوات مستترة أو أذى باطني."),
    ("conspiracy_betrayal", "negative", 1, 63, 95, "وشاية أو مؤامرة خفية أو خذلان من شخص موثوق", "الأعداء السريون والخفاء", "حذر واجب من الثقة المفرطة أو إفشاء الأسرار، إذ تنشط المكائد الخفية في هذه الفترة."),
    ("wealth_loss", "negative", 1, 63, 8, "ضائقة مالية أو خسارة مقتنيات أو تراجع في الموارد المعيشية", "المال والرزق", "تراجع السيولة أو نفقات طارئة ترهق الميزانية الشخصية أو العائلية."),
    ("psychological_stress", "negative", 1, 63, 44, "ضغط نفسي وعصبي أو عزلة وقلق داخلي حاد", "الصحة النفسية", "عبور زحل أو تسيير عطارد نحو القواطع يثير القلق والأرق والحاجة إلى السكينة."),
    ("marriage_crisis", "negative", 16, 63, 50, "خلافات زوجية حادة أو تهديد بالانفصال أو فتور في الشراكة", "الزواج والشراكة", "نحوسة تسيير السابع أو سهم الزواج مع عبور المريخ/زحل توجب الحكمة لتفادي القطيعة."),
    ("lover_heartbreak", "negative", 16, 50, 39, "خيبة عاطفية أو فراق حبيب أو توتر في علاقة ارتباط", "العاطفة والعشق", "انقباض دليل العاطفة والزهرة يشير إلى خذلان عاطفي أو تباعد القلوب."),
    ("career_crisis", "negative", 18, 63, 76, "أزمة مهنية أو فقدان وظيفة أو صراع مع الرؤساء في العمل", "العمل والمنصب", "تسيير وسط السماء والعاشر نحو النحوس ينذر بضغوط وظيفية أو اضطرار لترك عمل."),
    ("debt_loss_eighth", "negative", 18, 63, 56, "تراكم ديون أو التزامات مالية ثقيلة أو نزاع على ميراث", "الديون والمواريث", "انفعال البيت الثامن ينذر بديون ضاغطة أو بطء في تحصيل حق موروث أو مشترك."),
    ("children_worry", "negative", 20, 63, 34, "قلق يخص الأولاد (ذكوراً أو إناثاً) في صحتهم أو مسارهم", "الأولاد والذرية", "تأثر دليل الأبناء يتطلب مضاعفة الرعاية الصحية والتربوية للأبناء في هذه السنة."),
    ("higher_ed_travel_delay", "negative", 16, 63, 65, "عرقلة في سفر بعيد أو معاملة هجرة أو تعثر في دراسة جامعية", "السفر والهجرة والجامعة", "تراجع أو تربيع لدليل البيت التاسع يبطئ إجراءات السفر أو الامتحانات العليا."),
    ("friends_betrayal", "negative", 16, 63, 91, "فتور في العلاقات الاجتماعية أو خصومة مع صديق أو شريك مشروع", "الأصدقاء والمجتمع", "توتر الحادي عشر يحذر من الكفالات المالية للأصدقاء أو الاعتماد على وعود غير موثقة."),
    ("surgery_crisis", "negative", 16, 63, 61, "تداخل جراحي أو أزمة مفاجئة أو خسارة مالية غير متوقعة", "الأزمات والفقد", "اقتران المريخ أو تسيير الثامن يستدعي الحذر في القيادة والالتزام بالفحوصات الوقائية."),
    # إيجابية (16-63)
    ("pos_marriage", "positive", 17, 63, 49, "زواج مبارك أو عقد قران واستقرار عاطفي وأسري", "الزواج والارتباط", "اتصال المشتري أو الزهرة بسهم الزواج ودليل السابع يفتح باب الارتباط الرسمي والوفاق."),
    ("pos_romance", "positive", 16, 55, 40, "خطوبة سعيدة أو بداية قصة حب صادقة وانسجام وجداني", "العاطفة والخطوبة", "سعادة دليل الحب والعشيق تمنح قبولاً عاطفياً ولحظات مودة ومصاهرة طيبة."),
    ("pos_career_rise", "positive", 19, 63, 77, "ترقية وظيفية رفيعة أو نيل منصب قيادي وعلو في المكانة", "العمل والمنصب", "بلوغ تسيير العاشر لمقارنات السعود وعبور المشتري الداعم يرفع الشأن والسلطان المهني."),
    ("pos_job_project_income", "positive", 18, 63, 79, "زيادة في الدخل من الوظيفة أو انطلاق مشروع تجاري رابح", "مال الوظيفة والمشاريع", "تظافر حظوظ العاشر والحادي عشر يثمر عن علاوات ومكاسب مالية من العمل أو المشاريع."),
    ("pos_wealth_fortune", "positive", 18, 63, 8, "انفراجة مالية كبرى وتحسن ملموس في الثروة والرزق", "المال والرزق", "سعادة سهم السعادة والبيت الثاني تجلب تدفقاً مالياً وسداداً للالتزامات ووفرة."),
    ("pos_real_estate", "positive", 21, 63, 32, "تملك منزل أو عقار جديد أو تأسيس استقرار سكني مريح", "العقار والسكن", "اتصال السعود بسهم العقار والبيت الرابع ييسر شراء بيت أو أرض أو ترميم السكن."),
    ("pos_university_degree", "positive", 16, 45, 66, "تفوق أكاديمي أو قبول جامعي مرموق أو نيل شهادة عليا", "التعليم الجامعي", "دعم المشتري وعطارد للبيت التاسع يفتح آفاق التخرج والتفوق والبعثات العلمية."),
    ("pos_migration_travel", "positive", 18, 63, 65, "سفر ميمون أو نجاح إجراءات هجرة واستقرار في وجهة جديدة", "السفر والهجرة", "انفتاح دلالات التاسع والقمر والمشتري يسهل الحصول على تأشيرة أو انتقال مثمر للخارج."),
    ("pos_children_birth", "positive", 20, 55, 34, "بشارة إنجاب مولود (ذكر أو أنثى) أو نجاح باهر للأبناء", "الأولاد والذرية", "سعادة دليل الخامس وسهم الأولاد تبشر بقدوم ذرية مباركة أو تفوق يفرح القلب."),
    ("pos_inheritance_partner_wealth", "positive", 22, 63, 58, "حصول على مال غير متوقع عبر ميراث أو شراكة أو تحسن مال الزوج", "أموال الشريك والمواريث", "سعادة دليل الثامن بعبور المشتري تمنح دعماً مالياً من الشريك أو استلام مستحقات وميراث."),
    ("pos_social_allies", "positive", 16, 63, 85, "دعم قوي من أصدقاء نافذين وتوسع مثمر في العلاقات الاجتماعية", "الأصدقاء والمجتمع", "نشاط البيت الحادي عشر يجمع حولك أوفياء وشفاعات تفتح أبواب الفرص والنجاح."),
    ("pos_victory_protection", "positive", 16, 63, 99, "انتصار على الخصوم وانكشاف المكائد وشفاء وتحصين روحي وصحي", "الحصانة والشفاء", "اتصال المشتري بدليل النجاة والصحة يبدد الأذى الخفي ويعيد العافية والسكينة."),
]


def _compute_annual_transits(chart: Dict, max_age: int) -> List[Dict]:
    birth_date: datetime.date = chart["birth_date"]
    base_year = birth_date.year
    annuals = []
    for age in range(1, max_age + 1):
        yr = base_year + age
        samples = []
        for m in (2, 5, 8, 11):
            jd_s = swe.julday(yr, m, min(28, birth_date.day), 12.0)
            sat, _ = _calc_planet_lon(jd_s, swe.SATURN)
            jup, _ = _calc_planet_lon(jd_s, swe.JUPITER)
            mar, _ = _calc_planet_lon(jd_s, swe.MARS)
            samples.append({"Saturn": sat, "Jupiter": jup, "Mars": mar})
        annuals.append({"age": age, "year": yr, "samples": samples})
    return annuals


def _evaluate_candidate(chart: Dict, sig: Dict, tpl: Tuple, annual: Dict) -> Dict:
    tpl_id, polarity, _min_a, _max_a, _sig_idx, title, category, desc = tpl
    age = annual["age"]
    dir_lot = norm_deg(sig["lot_lon"] + age)
    dir_pl = norm_deg(sig["primary_lon"] + age)
    dir_asc = norm_deg(chart["asc"] + age)

    raw_score = 0.0
    tasyir_reasons = []
    transit_reasons = []

    for pid, np in chart["planets"].items():
        asp_lot = detect_aspect(dir_lot, np["lon"], 1.8)
        if asp_lot:
            if np["is_ben"]:
                raw_score += 3.5 if (asp_lot[0] == "اقتران" or asp_lot[3]) else 1.0
                tasyir_reasons.append(f"تسيير {sig['lot_name']} ({asp_lot[0]} {np['name_ar']} في {format_deg_min(dir_lot)})")
            elif np["is_mal"]:
                raw_score += -3.8 if (asp_lot[0] == "اقتران" or asp_lot[2]) else -1.5
                tasyir_reasons.append(f"تسيير {sig['lot_name']} ({asp_lot[0]} {np['name_ar']} النحس في {format_deg_min(dir_lot)})")
            else:
                raw_score += -1.2 if asp_lot[2] else 1.0
                tasyir_reasons.append(f"تسيير {sig['lot_name']} ({asp_lot[0]} عطارد)")

        asp_pl = detect_aspect(dir_pl, np["lon"], 1.5)
        if asp_pl:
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
            if np["is_ben"]:
                raw_score += 0.5 if asp_asc[2] else 1.6
                tasyir_reasons.append(f"تسيير الطالع ({asp_asc[0]} {np['name_ar']})")
            else:
                raw_score += -0.6 if asp_asc[3] else -1.8
                tasyir_reasons.append(f"تسيير الطالع ({asp_asc[0]} {np['name_ar']})")

    term_ruler = get_term_ruler(dir_lot)
    term_meta = PLANETS_SWE[term_ruler]
    if term_meta[3]:
        raw_score += 0.9
    elif term_meta[4]:
        raw_score -= 0.9

    if polarity == "negative" and sig["dig_score"] < 0:
        raw_score -= 0.7
    elif polarity == "positive" and sig["dig_score"] > 0:
        raw_score += 0.7

    sat_hit = jup_hit = mar_hit = False
    for samp in annual["samples"]:
        if not sat_hit:
            h1 = detect_aspect(samp["Saturn"], sig["primary_lon"], 3.2)
            h2 = detect_aspect(samp["Saturn"], sig["lot_lon"], 3.0)
            h3 = detect_aspect(samp["Saturn"], dir_lot, 2.8)
            hit = h1 or h2 or h3
            if hit and (hit[0] == "اقتران" or hit[2]):
                sat_hit = True
                raw_score -= 2.6
                transit_reasons.append(f"عبور زحل ({hit[0]} في {format_deg_min(samp['Saturn'])})")
        if not mar_hit:
            h1 = detect_aspect(samp["Mars"], sig["primary_lon"], 3.0)
            h2 = detect_aspect(samp["Mars"], sig["lot_lon"], 2.8)
            hit = h1 or h2
            if hit and (hit[0] == "اقتران" or hit[2]):
                mar_hit = True
                raw_score -= 1.5
                transit_reasons.append(f"عبور المريخ ({hit[0]} في {format_deg_min(samp['Mars'])})")
        if not jup_hit:
            h1 = detect_aspect(samp["Jupiter"], sig["primary_lon"], 3.5)
            h2 = detect_aspect(samp["Jupiter"], sig["lot_lon"], 3.2)
            h3 = detect_aspect(samp["Jupiter"], dir_lot, 3.0)
            hit = h1 or h2 or h3
            if hit and (hit[0] == "اقتران" or hit[3]):
                jup_hit = True
                raw_score += 2.8
                transit_reasons.append(f"عبور المشتري ({hit[0]} في {format_deg_min(samp['Jupiter'])})")

    dir_house = whole_sign_house(dir_lot, chart["asc"])
    tas_ev = tasyir_reasons[0] if tasyir_reasons else f"مسير {sig['lot_name']} في البيت {dir_house} · حد {term_meta[1]} ({format_deg_min(dir_lot)})"
    if transit_reasons:
        tr_ev = transit_reasons[0]
    else:
        tr_ev = (
            f"عبور زحل في البيت {whole_sign_house(annual['samples'][1]['Saturn'], chart['asc'])} في عام {annual['year']}"
            if polarity == "negative"
            else f"عبور المشتري في البيت {whole_sign_house(annual['samples'][1]['Jupiter'], chart['asc'])} في عام {annual['year']}"
        )

    magnitude = -raw_score if polarity == "negative" else raw_score
    return {
        "tpl_id": tpl_id,
        "polarity": polarity,
        "title": title,
        "category": category,
        "sig_index": sig["index"],
        "sig_title": sig["title"],
        "age": age,
        "year": annual["year"],
        "score": round(magnitude, 2),
        "tasyir_ev": tas_ev,
        "transit_ev": tr_ev,
        "desc": desc,
    }


def _pick_top_10(chart: Dict, sigs: List[Dict], annuals: List[Dict], polarity: str, min_age: int, max_age: int) -> List[Dict]:
    if max_age < min_age:
        return []
    eligible_tpls = [t for t in DOMAIN_TEMPLATES if t[1] == polarity and t[2] <= max_age and t[3] >= min_age]
    candidates = []
    for tpl in eligible_tpls:
        sig = sigs[tpl[4] - 1]
        for ann in annuals:
            if min_age <= ann["age"] <= max_age:
                candidates.append(_evaluate_candidate(chart, sig, tpl, ann))

    candidates.sort(key=lambda c: c["score"], reverse=True)
    selected: List[Dict] = []
    used_tpls = set()
    used_years: Dict[int, int] = {}

    for c in candidates:
        if len(selected) >= 10:
            break
        if c["tpl_id"] in used_tpls or used_years.get(c["age"], 0) >= 1:
            continue
        selected.append(c)
        used_tpls.add(c["tpl_id"])
        used_years[c["age"]] = 1

    if len(selected) < 10:
        for c in candidates:
            if len(selected) >= 10:
                break
            if any(s["tpl_id"] == c["tpl_id"] and abs(s["age"] - c["age"]) < 3 for s in selected):
                continue
            if used_years.get(c["age"], 0) >= 2:
                continue
            selected.append(c)
            used_years[c["age"]] = used_years.get(c["age"], 0) + 1

    selected.sort(key=lambda c: c["age"])
    out = []
    for idx, item in enumerate(selected[:10], start=1):
        if polarity == "negative":
            lvl = "قوي جداً" if item["score"] >= 5.0 else ("قوي" if item["score"] >= 3.0 else "متوسط")
        else:
            lvl = "قوي جداً" if item["score"] >= 5.0 else ("قوي" if item["score"] >= 3.0 else ("داعم" if item["score"] >= 1.5 else "متوسط"))
        yr = item["year"]
        ag = item["age"]
        out.append(
            {
                "rank": idx,
                "title": item["title"],
                "category": item["category"],
                "sig_index": item["sig_index"],
                "sig_title": item["sig_title"],
                "level": lvl,
                "peak_age": ag,
                "peak_year": yr,
                "window_years": f"{yr - 1} — {yr} — {yr + 1} م",
                "window_ages": f"{max(0, ag - 1)} / {ag} / {ag + 1} سنة",
                "tasyir_ev": item["tasyir_ev"],
                "transit_ev": item["transit_ev"],
                "desc": item["desc"],
            }
        )
    return out


def run_forecast_analysis(chart: Dict, hyleg: Dict, sigs: List[Dict]) -> Dict:
    lifespan = hyleg["estimated_lifespan"]
    annuals = _compute_annual_transits(chart, max(1, min(63, lifespan)))

    stage_defs = [
        ("childhood", "أهم 10 أحداث سلبية في فترة الطفولة", 1, 15),
        ("youth", "أهم 10 أحداث سلبية في عمر المراهقة والشباب", 16, 31),
        ("maturity", "أهم 10 أحداث سلبية في عمر النضج", 32, 47),
        ("elder", "أهم 10 أحداث سلبية في مرحلة الكهولة", 48, 63),
    ]

    neg_stages = []
    for sid, title, min_a, max_a in stage_defs:
        supported = lifespan >= min_a
        eff_max = min(max_a, lifespan)
        is_partial = supported and lifespan < max_a
        note = (
            f"تم حجب هذه المرحلة لأن العمر الافتراضي الفلكي ({lifespan} سنة) لا يبلغ بداية المرحلة ({min_a} سنة)."
            if not supported
            else (
                f"العمر الافتراضي يدعم هذه المرحلة جزئياً حتى عمر {eff_max} سنة فقط."
                if is_partial
                else f"المرحلة كاملة مدعومة بالعمر الافتراضي الفلكي ({lifespan} سنة)."
            )
        )
        events = _pick_top_10(chart, sigs, annuals, "negative", min_a, eff_max) if supported else []
        neg_stages.append(
            {
                "id": sid,
                "title": title,
                "range_label": f"من عمر {min_a} إلى {eff_max} سنة" if is_partial else f"من عمر {min_a} إلى {max_a} سنة",
                "supported": supported,
                "note": note,
                "events": events,
            }
        )

    pos_supported = lifespan >= 16
    pos_eff_max = min(63, lifespan)
    pos_events = _pick_top_10(chart, sigs, annuals, "positive", 16, pos_eff_max) if pos_supported else []

    return {
        "negative_stages": neg_stages,
        "positive_stage": {
            "title": f"أهم 10 أحداث إيجابية (من 16 إلى {pos_eff_max} سنة حسب العمر الافتراضي)" if lifespan < 63 else "أهم 10 أحداث إيجابية (من 16 إلى 63 سنة)",
            "supported": pos_supported,
            "note": f"تم احتساب الفرص الإيجابية من عمر 16 حتى {pos_eff_max} سنة." if pos_supported else f"العمر الافتراضي ({lifespan} سنة) دون سن 16 سنة.",
            "events": pos_events,
        },
    }


# ==============================================================================
# 9. بناء التقرير القابل للطباعة HTML
# ==============================================================================
def build_printable_html(chart: Dict, hyleg: Dict, sigs: List[Dict], forecast: Dict) -> str:
    wheel_svg = render_zodiac_wheel_svg(chart, hyleg)

    def _ev_rows(events: List[Dict]) -> str:
        return "".join(
            f"<tr><td>{e['rank']}</td><td><strong>{html.escape(e['title'])}</strong><br><small>{html.escape(e['category'])} · {html.escape(e['sig_title'])} (دليل {e['sig_index']})<br>{html.escape(e['desc'])}</small></td>"
            f"<td><strong>{html.escape(e['level'])}</strong></td>"
            f"<td><strong>{e['peak_year']} م (عمر {e['peak_age']})</strong><br><small>النافذة (±1): {html.escape(e['window_years'])}<br>({html.escape(e['window_ages'])})</small></td>"
            f"<td>{html.escape(e['tasyir_ev'])}</td><td>{html.escape(e['transit_ev'])}</td></tr>"
            for e in events
        )

    planet_rows = "".join(
        f"<tr><td>{p['symbol']} {html.escape(p['name_ar'])}</td><td>{html.escape(p['formatted'])}</td>"
        f"<td>{HOUSE_TITLES[p['house']]}</td><td>{'راجع ↺' if p['retro'] else 'مستقيم →'}</td>"
        f"<td>{html.escape('، '.join(p['dig_labels']))} ({p['dig_score']})</td></tr>"
        for p in chart["planets"].values()
    )

    lot_rows = "".join(
        f"<tr><td>{html.escape(k)}</td><td>{html.escape(v['formatted'])}</td><td>البيت {v['house']}</td><td>{html.escape(v['formula'])}</td></tr>"
        for k, v in chart["lots"].items()
    )

    sig_rows = "".join(
        f"<tr><td>{s['index']}</td><td><strong>{html.escape(s['title'])}</strong><br><small>{html.escape(s['category'])}</small></td>"
        f"<td>البيت {s['house']}</td><td>{html.escape(s['primary_name'])} (ب{s['primary_house']})</td><td>{html.escape(s['ruler_name'])}</td>"
        f"<td>{html.escape(s['lot_name'])}<br><small>{html.escape(s['lot_formatted'])} · {html.escape(s['lot_formula'])}</small></td>"
        f"<td>{html.escape(s['dig_labels'])} ({s['dig_score']}) — {html.escape(s['verdict'])}</td></tr>"
        for s in sigs
    )

    neg_html = ""
    for st_blk in forecast["negative_stages"]:
        if st_blk["supported"]:
            neg_html += f"<h3>{html.escape(st_blk['title'])} — {html.escape(st_blk['range_label'])}</h3><p><small>{html.escape(st_blk['note'])}</small></p>"
            neg_html += f"<table><thead><tr><th>#</th><th>الحدث والدليل</th><th>الدرجة</th><th>السنة المتوقعة (±1)</th><th>دليل التسيير</th><th>دليل العبور</th></tr></thead><tbody>{_ev_rows(st_blk['events'])}</tbody></table>"
        else:
            neg_html += f"<h3>{html.escape(st_blk['title'])}</h3><p>{html.escape(st_blk['note'])}</p>"

    pos_blk = forecast["positive_stage"]
    pos_html = (
        f"<h3>{html.escape(pos_blk['title'])}</h3><p><small>{html.escape(pos_blk['note'])}</small></p>"
        f"<table><thead><tr><th>#</th><th>الحدث والدليل</th><th>القوة</th><th>السنة المتوقعة (±1)</th><th>دليل التسيير</th><th>دليل العبور</th></tr></thead><tbody>{_ev_rows(pos_blk['events'])}</tbody></table>"
        if pos_blk["supported"]
        else f"<p>{html.escape(pos_blk['note'])}</p>"
    )

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<title>رادار العرّاف - تطوير استرو رادار — {html.escape(chart['name'])}</title>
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
<h1>رادار العرّاف - تطوير استرو رادار — التقرير الفلكي الاستشاري</h1>
<p><strong>الاسم:</strong> {html.escape(chart['name'])} | <strong>الجنس:</strong> {html.escape(chart['gender'])} | <strong>تاريخ الميلاد:</strong> {chart['birth_date']} | <strong>البلد والمدينة:</strong> {html.escape(chart['country_name'])} - {html.escape(chart['city_name'])} | <strong>الوقت:</strong> {html.escape(chart['time_display'])}</p>
<p><strong>الطالع:</strong> {html.escape(format_deg_min(chart['asc']))} ({'نهارية' if chart['is_diurnal'] else 'ليلية'}) | <strong>الهيلاج:</strong> {html.escape(hyleg['hyleg_name'])} ({html.escape(hyleg['hyleg_formatted'])}) | <strong>الكدخداه:</strong> {html.escape(hyleg['alcocoden_name'])} | <strong>العمر الافتراضي:</strong> {hyleg['estimated_lifespan']} سنة ({html.escape(hyleg['years_kind'])})</p>
<p><small><strong>منهجية الكدخداه:</strong> {html.escape(hyleg['mechanism_ar'])} — {html.escape(' | '.join(hyleg['adjustments']))}</small></p>
<h2>أولاً: دائرة البروج (كل برج بيت)</h2>
<div class="wheel-wrap">{wheel_svg}</div>
<h2>ثانياً: الكواكب السبعة والأسهم الأساسية</h2>
<table><thead><tr><th>الكوكب</th><th>الدرجة والبرج</th><th>البيت</th><th>السير</th><th>الحظوظ</th></tr></thead><tbody>{planet_rows}</tbody></table>
<table><thead><tr><th>السهم</th><th>الموقع</th><th>البيت</th><th>المعادلة</th></tr></thead><tbody>{lot_rows}</tbody></table>
<h2>ثالثاً: الأحداث السلبية عبر المراحل العمرية (التسيير + العبور ± 1 سنة)</h2>
{neg_html}
<h2>رابعاً: أهم 10 أحداث إيجابية (16 – 63 سنة حسب العمر الافتراضي)</h2>
{pos_html}
<h2>خامساً: الأدلة الكاملة للخارطة الميلادية (100 دليل)</h2>
<table><thead><tr><th>#</th><th>الدليل</th><th>البيت</th><th>الكوكب المختص</th><th>رب البيت</th><th>السهم المرافق</th><th>الحظوظ والحكم</th></tr></thead><tbody>{sig_rows}</tbody></table>
</body>
</html>"""


# ==============================================================================
# 10. واجهة المستخدم التفاعلية في Streamlit
# ==============================================================================
def _render_df(df: pd.DataFrame) -> None:
    try:
        st.dataframe(df, width="stretch", hide_index=True)
    except TypeError:
        st.dataframe(df, use_container_width=True, hide_index=True)


def main():
    st.markdown(
        """
        <div class="astro-banner">
            <h1>رادار العرّاف - تطوير استرو رادار</h1>
            <p>استخراج الهيلاج والكدخداه · الأدلة المئة للبيوت الاثني عشر · تسيير الأدلة والعبور (±1 سنة) · تقرير قابل للطباعة</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    countries_list, cities_by_country, using_geonames = load_all_world_countries_and_cities()
    default_country_idx = next((i for i, c in enumerate(countries_list) if c["code"] == "SA"), 0)

    with st.sidebar:
        st.header("معطيات الخارطة الميلادية")
        name = st.text_input("الاسم الكامل", value="أحمد بن عبد الله")
        gender = st.radio("الجنس", options=["ذكر", "أنثى"], horizontal=True)
        birth_date = st.date_input(
            "تاريخ الميلاد",
            value=datetime.date(1990, 5, 15),
            min_value=datetime.date(1900, 1, 1),
            max_value=datetime.date(2035, 12, 31),
        )

        time_mode = st.selectbox(
            "تحديد وقت الميلاد (3 خيارات)",
            options=["ساعة ودقيقة ميلاد", "اختيار الطالع مباشرة", "الفترة التقريبية (شروق / ظهيرة / ليل)"],
        )

        asc_sign_idx = 3
        asc_deg = 15
        exact_time = datetime.time(8, 30)
        approx_period = "مولود من بعد شروق الشمس للظهيرة"

        if time_mode == "ساعة ودقيقة ميلاد":
            exact_time = st.time_input("ساعة ودقيقة الميلاد", value=datetime.time(8, 30))
        elif time_mode == "اختيار الطالع مباشرة":
            col_s, col_d = st.columns([2, 1])
            with col_s:
                asc_sign_idx = st.selectbox(
                    "برج الطالع",
                    options=list(range(12)),
                    index=3,
                    format_func=lambda idx: f"{ZODIAC_SIGNS[idx][1]} {ZODIAC_SIGNS[idx][0]}",
                )
            with col_d:
                asc_deg = int(st.number_input("الدرجة", min_value=0, max_value=29, value=15))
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
        city_search = st.text_input("تصفية مدن الدولة (اختياري)", value="")
        q_norm = city_search.strip().lower()
        filtered_cities = (
            [
                c for c in country_cities
                if q_norm in c["name"].lower() or q_norm in c.get("name_ar", c["name"]).lower()
            ]
            if q_norm
            else country_cities
        ) or country_cities

        city = st.selectbox(
            f"مدينة الميلاد ({len(country_cities)} مدينة)",
            options=filtered_cities[:500],
            format_func=lambda c: (
                f"{c.get('name_ar', c['name'])} ({c['name']})"
                if c.get("name_ar", c["name"]) != c["name"]
                else f"{c['name']} ({c['lat']:.2f}, {c['lon']:.2f})"
            ),
        )
        if not using_geonames:
            st.caption("لتفعيل جميع مدن العالم (24,000+ مدينة): pip install geonamescache timezonefinder")

        default_utc = _estimate_utc_offset(
            city["lat"],
            city["lon"],
            birth_date,
            city.get("tz", ""),
        )
        tz_ctx = (selected_country["code"], city["name"], str(birth_date))
        if st.session_state.get("_last_tz_ctx") != tz_ctx:
            st.session_state["_last_tz_ctx"] = tz_ctx
            st.session_state["utc_offset_input"] = float(default_utc)
        utc_offset = st.number_input("فرق التوقيت (UTC)", key="utc_offset_input", step=0.5)

    clean_name = name.strip() or "صاحب الخارطة"
    chart = compute_natal_chart(
        name=clean_name,
        gender=gender,
        city_name=city.get("name_ar", city["name"]),
        country_name=selected_country["name_ar"],
        birth_date=birth_date,
        lat=city["lat"],
        lon=city["lon"],
        utc_offset=utc_offset,
        time_mode=time_mode,
        asc_sign_idx=asc_sign_idx,
        asc_deg=asc_deg,
        exact_time=exact_time,
        approx_period=approx_period,
    )
    hyleg = extract_hyleg_and_alcocoden(chart)
    sigs = extract_all_100_significators(chart, hyleg)
    forecast = run_forecast_analysis(chart, hyleg, sigs)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("الطالع والحيز", format_deg_min(chart["asc"]), "نهارية" if chart["is_diurnal"] else "ليلية")
    c2.metric("الهيلاج المستخرج", hyleg["hyleg_name"], f"{hyleg['hyleg_formatted']} · ب{hyleg['hyleg_house']}")
    c3.metric("الكدخداه", hyleg["alcocoden_name"], f"البيت {hyleg['alcocoden_house']} · {hyleg['hyleg_pts']} نقاط")
    c4.metric("العمر الافتراضي الفلكي", f"{hyleg['estimated_lifespan']} سنة", hyleg["years_kind"])
    st.caption(f"آلية الكدخداه: {hyleg['mechanism_ar']} | {' · '.join(hyleg['adjustments'])}")

    tab1, tab2, tab3, tab4 = st.tabs(["الخارطة والهيلاج", "الأدلة المئة (100)", "تسيير الأدلة والعبور", "التقرير القابل للطباعة"])

    with tab1:
        col_w, col_t = st.columns([5, 7])
        with col_w:
            st.subheader("دائرة البروج والبيوت الكاملة")
            age_ptr = st.slider("مؤشر تسيير الطالع (درجة لكل سنة)", 0, hyleg["max_tasyir"], 0)
            svg_code = render_zodiac_wheel_svg(chart, hyleg, age_ptr if age_ptr > 0 else None)
            st.components.v1.html(
                f'<!DOCTYPE html><html lang="ar" dir="rtl"><body style="margin:0;display:flex;justify-content:center;">{svg_code}</body></html>',
                height=475,
                scrolling=False,
            )
        with col_t:
            st.subheader("الكواكب السبعة وحظوظها")
            _render_df(pd.DataFrame([
                {
                    "الكوكب": f"{p['symbol']} {p['name_ar']}",
                    "الدرجة والبرج": p["formatted"],
                    "البيت": HOUSE_TITLES[p["house"]],
                    "السير": "راجع ↺" if p["retro"] else "مستقيم →",
                    "الحظوظ": f"{'، '.join(p['dig_labels'])} ({p['dig_score']})",
                }
                for p in chart["planets"].values()
            ]))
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
        pos_blk = forecast["positive_stage"]
        st.subheader(pos_blk["title"])
        st.caption(pos_blk["note"])
        if pos_blk["supported"]:
            _render_df(pd.DataFrame([
                {
                    "#": e["rank"],
                    "الحدث الإيجابي": e["title"],
                    "القوة": e["level"],
                    "السنة المتوقعة": f"{e['peak_year']} م (عمر {e['peak_age']})",
                    "النافذة (±1 سنة)": f"{e['window_years']} ({e['window_ages']})",
                    "التسيير": e["tasyir_ev"],
                    "العبور": e["transit_ev"],
                }
                for e in pos_blk["events"]
            ]))

        st.divider()
        st.subheader("الأحداث السلبية عبر المراحل العمرية (وفق العمر الافتراضي)")
        for st_blk in forecast["negative_stages"]:
            st.markdown(f"#### {st_blk['title']} — {st_blk['range_label']}")
            st.caption(st_blk["note"])
            if st_blk["supported"]:
                _render_df(pd.DataFrame([
                    {
                        "#": e["rank"],
                        "الحدث السلبي": e["title"],
                        "التأثير": e["level"],
                        "السنة المتوقعة": f"{e['peak_year']} م (عمر {e['peak_age']})",
                        "النافذة (±1 سنة)": f"{e['window_years']} ({e['window_ages']})",
                        "التسيير": e["tasyir_ev"],
                        "العبور": e["transit_ev"],
                    }
                    for e in st_blk["events"]
                ]))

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
