import base64
from pathlib import Path

import streamlit as st

from translations import get_translations

# =========================================================
# НАСТРОЙКИ НА СТРАНИЦАТА
# =========================================================
st.set_page_config(
    page_title="FlowSuite Hotel",
    page_icon="🏨",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.markdown("""
<style>

/* Скрива всички плаващи бутони горе вдясно */
button[kind="header"] {
    display: none !important;
}

[data-testid="stDecoration"] {
    display: none !important;
}

[data-testid="stHeader"] {
    display: none !important;
}

[data-testid="stToolbar"] {
    display: none !important;
}

</style>
""", unsafe_allow_html=True)
st.markdown("""
<style>

/* Скрива status iframe */
iframe[title="Streamlit Cloud Status"]{
    display:none !important;
}

/* Backup */
iframe[src*="statuspage.io"]{
    display:none !important;
}

/* Backup 2 */
iframe[src*="streamlitstatus"]{
    display:none !important;
}

</style>
""", unsafe_allow_html=True)
# =========================================================
# ПЪТИЩА ДО ФАЙЛОВЕТЕ
# =========================================================
ASSETS_DIR = Path("assets")

HOTEL_BANNER_CANDIDATES = [
    "Screenshot 2026-09-09 025734.png",
    "hotel_banner.png",
    "hotel.png",
    "Hotel.png",
    "hotel.jpeg",
    "hotel.jpg",
]


# =========================================================
# ПОМОЩНИ ФУНКЦИИ
# =========================================================
@st.cache_data
def get_base64_image(file_path):
    with open(file_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode()


def find_asset(file_names):
    for file_name in file_names:
        file_path = ASSETS_DIR / file_name
        if file_path.exists():
            return file_path
    return None


def open_hotel_page(page_path, service_name_bg, service_name_en):
    target_page = Path(page_path)

    if target_page.exists():
        st.switch_page(page_path)
    elif st.session_state.lang == "bg":
        st.info(
            f"Секция „{service_name_bg}“ ще бъде добавена "
            "в следващата стъпка."
        )
    else:
        st.info(
            f"The “{service_name_en}” section will be added "
            "in the next step."
        )


# =========================================================
# SESSION STATE
# =========================================================
if "lang" not in st.session_state:
    st.session_state.lang = "bg"

t = get_translations()
# =========================================================
# НОМЕР НА СТАЯТА ОТ QR КОДА
# Пример: ?room=204
# =========================================================
raw_room_number = st.query_params.get("room")

if raw_room_number:
    try:
        room_number = int(raw_room_number)

        if 1 <= room_number <= 9999:
            st.session_state.room_number = room_number

    except (TypeError, ValueError):
        pass

room_number = st.session_state.get(
    "room_number",
    204
)
raw_table_number = st.query_params.get("table")

if raw_table_number:
    try:
        table_number = int(raw_table_number)

        if 1 <= table_number <= 999:
            st.session_state.table_number = table_number

    except (TypeError, ValueError):
        pass


table_number = st.session_state.get(
    "table_number",
    1
)

# =========================================================
# ЗАРЕЖДАНЕ НА ХОТЕЛСКАТА СНИМКА
# =========================================================
hotel_banner_path = find_asset(HOTEL_BANNER_CANDIDATES)


# =========================================================
# ОСНОВЕН CSS
# ВАЖНО: няма f пред тройните кавички, затова CSS скобите са единични.
# =========================================================
hotel_background_css = ""
if hotel_banner_path:
    hotel_background_b64 = get_base64_image(hotel_banner_path)
    hotel_background_css = f"""
    background:
        linear-gradient(rgba(3, 5, 9, 0.52), rgba(3, 5, 9, 0.64)),
        url('data:image/png;base64,{hotel_background_b64}') center center / 90% auto fixed no-repeat;
    background-color: #080b10;
    """

page_style = f"""
<style>
.stApp {{
    {hotel_background_css}
    color: #F5E6C8;
}}
.stApp::before {{
    content: "";
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    background: rgba(0,0,0,0.06);
    backdrop-filter: blur(1px);
    -webkit-backdrop-filter: blur(1px);
}}
[data-testid="stAppViewContainer"] > .main,
[data-testid="stSidebar"] {{
    position: relative;
    z-index: 1;
}}

[data-testid="stSidebar"],
[data-testid="collapsedControl"],
[data-testid="stStatusWidget"],
[data-testid="stSpinner"],
.stSpinner {{
    display: none !important;
}}

[data-testid="stHeader"] {{
    background: transparent !important;
}}

[data-testid="stToolbar"] {{
    right: 1rem;
}}

footer {{
    visibility: hidden;
}}

.block-container {{
    max-width: 1180px;
    padding-top: 0.45rem;
    padding-bottom: 2rem;
    padding-left: 1.25rem;
    padding-right: 1.25rem;
}}

h1, h2, h3, p, label, span {{
    color: #F5E6C8;
}}

/* Всички Streamlit бутони */
div[data-testid="stButton"] button {{
    min-height: 36px !important;
    height: 36px !important;
    padding: 0 0.65rem !important;
    border-radius: 10px !important;
    font-size: 13px !important;
    font-weight: 700 !important;
    line-height: 1 !important;
    transition: all 0.2s ease;
}}

div[data-testid="stButton"] button p {{
    margin: 0 !important;
    font-size: 13px !important;
    font-weight: 700 !important;
    line-height: 1 !important;
}}

/* Основни златни бутони */
div[data-testid="stButton"] button[kind="primary"],
div[data-testid="stButton"] button[data-testid="stBaseButton-primary"] {{
    width: 100%;
    background: linear-gradient(
        135deg,
        #B98528 0%,
        #D4AF37 48%,
        #F5D77B 100%
    ) !important;
    border: 1px solid #F5D77B !important;
    color: #101010 !important;
    box-shadow: 0 4px 12px rgba(212, 175, 55, 0.18) !important;
}}

div[data-testid="stButton"] button[kind="primary"] p,
div[data-testid="stButton"] button[data-testid="stBaseButton-primary"] p {{
    color: #101010 !important;
}}

div[data-testid="stButton"] button:hover {{
    transform: translateY(-1px);
    border-color: #FFD96A !important;
}}

/* Вторичен бутон, включително езиковия */
div[data-testid="stButton"] button[kind="secondary"],
div[data-testid="stButton"] button[data-testid="stBaseButton-secondary"] {{
    background: rgba(8, 12, 18, 0.86) !important;
    border: 1px solid rgba(212, 175, 55, 0.72) !important;
    color: #F5D77B !important;
}}

div[data-testid="stButton"] button[kind="secondary"] p,
div[data-testid="stButton"] button[data-testid="stBaseButton-secondary"] p {{
    color: #F5D77B !important;
}}

/* Компактен банер */
[data-testid="stImage"] img {{
    width: 100% !important;
    max-height: 620px !important;
    object-fit: cover !important;
    border-radius: 14px !important;
}}

.compact-welcome {{
    margin: 8px 0 2px 0;
    text-align: center;
    font-size: 22px;
    font-weight: 750;
}}

.hotel-services-title {{
    margin: 2px 0 10px 0;
    text-align: center;
    font-size: 18px;
    font-weight: 700;
    color: #F5E6C8;
}}

/* Намалява вертикалните празнини между Streamlit елементите */
[data-testid="stVerticalBlock"] {{
    gap: 0.55rem;
}}

[data-testid="stCaptionContainer"] p {{
    margin: 0 !important;
    font-size: 12px !important;
    line-height: 1.2 !important;
}}

@media only screen and (max-width: 768px) {{
    .stApp {{
        background-size: auto 100% !important;
        background-position: center top !important;
        background-attachment: scroll !important;
        background-repeat: no-repeat !important;
        min-height: 100vh;
    }}
    .stApp::before {{
        background: rgba(0, 0, 0, 0.14);
        backdrop-filter: none;
        -webkit-backdrop-filter: none;
    }}
    .block-container {{
        padding-top: 0.2rem;
        padding-left: 0.7rem;
        padding-right: 0.7rem;
        padding-bottom: 1.5rem;
    }}

    [data-testid="stImage"] img {{
        max-height: 360px !important;
        border-radius: 12px !important;
    }}

    .compact-welcome {{
        margin: 5px 0 0 0;
        font-size: 18px;
    }}

    .hotel-services-title {{
        margin: 0 0 7px 0;
        font-size: 16px;
    }}

    div[data-testid="stButton"] button {{
        min-height: 34px !important;
        height: 34px !important;
        padding: 0 0.5rem !important;
        font-size: 12px !important;
        border-radius: 9px !important;
    }}

    div[data-testid="stButton"] button p {{
        font-size: 12px !important;
    }}

    [data-testid="stCaptionContainer"] p {{
        font-size: 11px !important;
    }}
}}
</style>
"""

st.markdown(page_style, unsafe_allow_html=True)

# Хотелската снимка вече е background на основния прозорец.

st.markdown(
    f'<div class="compact-welcome">{t["welcome"]}</div>',
    unsafe_allow_html=True,
)


# =========================================================
# КАРТИ НА УСЛУГИТЕ
# =========================================================

st.markdown(
    "<div style='height:120px;'></div>",
    unsafe_allow_html=True
)

from hotel_content import services
try:
    guest_services = services()
except Exception:
    guest_services = {}  # Preserve existing navigation if migration is pending.
def service_visible(key):
    item = guest_services.get(key, {'enabled': True, 'visible': True})
    return item['enabled'] and item['visible']

visible_buttons = [key for key in ('information','room_service','minibar','spa','assistance') if service_visible('technical' if key=='assistance' else key)]
columns = st.columns(len(visible_buttons), gap="small") if visible_buttons else []
column_map = dict(zip(visible_buttons,columns))



# =========================================================
# HOTEL INFORMATION
# =========================================================
if "information" in column_map:
  with column_map["information"]:
    st.markdown('<div style="text-align:center;color:#F5D77B;font-size:15px;font-weight:600;margin-bottom:8px">' + ('Полезна информация за престоя' if st.session_state.lang=='bg' else 'Useful information for your stay') + '</div>',unsafe_allow_html=True)
    if st.button('Информация' if st.session_state.lang=='bg' else 'Information',key='hotel_information_btn',type='primary',use_container_width=True):
        open_hotel_page('pages/05_Information.py','Информация','Information')

# =========================================================
# MINIBAR
# =========================================================
if "minibar" in column_map:
  with column_map["minibar"]:
    st.markdown('<div style="text-align:center;color:#F5D77B;font-size:15px;font-weight:600;margin-bottom:8px">' + ('Поръчки и зареждане' if st.session_state.lang=='bg' else 'Orders and restocking') + '</div>',unsafe_allow_html=True)
    if st.button('Минибар' if st.session_state.lang=='bg' else 'Minibar',key='minibar_home',type='primary',use_container_width=True):
        open_hotel_page('pages/07_Minibar.py','Минибар','Minibar')

# =========================================================
# ROOM SERVICE
# =========================================================

if "room_service" in column_map:
  with column_map["room_service"]:
    st.markdown(
        f"""
        <div style="
            text-align:center;
            color:#F5D77B;
            font-size:15px;
            font-weight:600;
            margin-bottom:8px;
        ">
            {t["room_service_description"]}
        </div>
        """,
        unsafe_allow_html=True
    )

    if st.button(
        f"🛎️ {t['room_service']}",
        key="room_service_btn",
        type="primary",
        use_container_width=True
    ):
        open_hotel_page(
            "pages/01_Room_Service.py",
            "Room Service",
            "Room Service"
        )


# =========================================================
# SPA
# =========================================================

if "spa" in column_map:
  with column_map["spa"]:
    st.markdown(
        f"""
        <div style="
            text-align:center;
            color:#F5D77B;
            font-size:15px;
            font-weight:600;
            margin-bottom:8px;
        ">
            {"Масажи, релакс и фитнес резервации" if st.session_state.lang == "bg" else "Massage, wellness and fitness reservations"}
        </div>
        """,
        unsafe_allow_html=True
    )

    if st.button(
        "✧ СПА и Фитнес" if st.session_state.lang == "bg" else "✧ SPA & Fitness",
        key="spa_btn",
        type="primary",
        use_container_width=True
    ):
        open_hotel_page(
            "pages/02_SPA.py",
            "СПА и Фитнес",
            "SPA & Fitness"
        )


# =========================================================
# ASSISTANCE
# =========================================================
if "assistance" in column_map:
  with column_map["assistance"]:

    st.markdown(
        f"""
        <div style="
            text-align:center;
            color:#F5D77B;
            font-size:15px;
            font-weight:600;
            margin-bottom:8px;
        ">
            {t["assistance_description"]}
        </div>
        """,
        unsafe_allow_html=True
    )

    if st.button(
        f"🛎️ {t['assistance']}",
        key="assistance_btn",
        type="primary",
        use_container_width=True
    ):
        open_hotel_page(
            "pages/04_Assistance.py",
            "Помощ",
            "Assistance"
        )


# =========================================================
# БРАНДИРАНЕ
# =========================================================
# =========================================================
# ЕЗИК
# =========================================================
st.markdown("<div style='height:120px'></div>", unsafe_allow_html=True)

bottom_left, bottom_right = st.columns([1, 8])

with bottom_left:

    if st.button(
        "🇬🇧 EN" if st.session_state.lang == "bg" else "🇧🇬 BG",
        key="lang_btn_bottom"
    ):
        st.session_state.lang = (
            "en"
            if st.session_state.lang == "bg"
            else "bg"
        )

        st.rerun()
st.caption(t["footer"])


