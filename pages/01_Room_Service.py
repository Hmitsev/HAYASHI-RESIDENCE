
from pathlib import Path
import base64
import mimetypes

import streamlit as st

from database.queries import create_room_service_order
from translations import get_translations


# =====================================
# НАСТРОЙКИ НА СТРАНИЦАТА
# =====================================

st.set_page_config(
    page_title="Room Service",
    page_icon="🍽️",
    layout="wide"
)


# =====================================
# ОБЩ ЕЗИК
# =====================================

if "lang" not in st.session_state:
    st.session_state.lang = "bg"

t = get_translations()


def asset_data_uri(asset_path):
    """Връща локална снимка като data URI за CSS/HTML."""
    path = Path(asset_path)
    if not path.exists():
        return ""
    mime_type = mimetypes.guess_type(path.name)[0] or "image/jpeg"
    encoded = base64.b64encode(path.read_bytes()).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"


# Фон на Room Service: ресторант Casa Bala с тъмно опушване,
# по същия визуален принцип като фона на Academy.
ROOM_SERVICE_BACKGROUND_CANDIDATES = [
    Path("assets") / "Designer (8).jpg",
    Path("assets") / "Designer(8).jpg",
    Path("assets") / "casa_bala_restaurant.jpg",
]
room_service_background_path = next(
    (path for path in ROOM_SERVICE_BACKGROUND_CANDIDATES if path.exists()),
    None
)

if room_service_background_path:
    background_uri = asset_data_uri(room_service_background_path)
    st.markdown(
        f"""
        <style>
        .stApp {{
            background:
                linear-gradient(rgba(3, 5, 9, 0.58), rgba(3, 5, 9, 0.68)),
                url('{background_uri}') center center / 90% auto fixed no-repeat;
        }}
        .stApp::before {{
            content: "";
            position: fixed;
            inset: 0;
            pointer-events: none;
            z-index: 0;
            background: rgba(0, 0, 0, 0.08);
            backdrop-filter: blur(1px);
            -webkit-backdrop-filter: blur(1px);
        }}
        [data-testid="stAppViewContainer"] > .main,
        [data-testid="stSidebar"] {{
            position: relative;
            z-index: 1;
        }}
        </style>
        """,
        unsafe_allow_html=True
    )


# =====================================
# SESSION STATE
# =====================================

if "cart" not in st.session_state:
    st.session_state.cart = []

if "last_order_id" not in st.session_state:
    st.session_state.last_order_id = None

if "room_service_sent" not in st.session_state:
    st.session_state.room_service_sent = False

if "room_service_error" not in st.session_state:
    st.session_state.room_service_error = None


# =====================================
# ФУНКЦИИ ЗА КОЛИЧКАТА
# =====================================

def add_to_cart(
    item_id,
    item_name,
    price,
    note=""
):
    st.session_state.cart.append(
        {
            "id": int(item_id),
            "name": str(item_name),
            "price": float(price),
            "note": str(note).strip()
        }
    )


def remove_one_from_cart(
    item_id,
    note=""
):
    note = str(note).strip()

    for index, cart_item in enumerate(
        st.session_state.cart
    ):
        same_item = (
            int(cart_item["id"]) == int(item_id)
        )

        same_note = (
            str(
                cart_item.get(
                    "note",
                    ""
                )
            ).strip()
            == note
        )

        if same_item and same_note:
            st.session_state.cart.pop(index)
            break

# =====================================
# НАВИГАЦИЯ
# =====================================

nav_col1, nav_col2 = st.columns([1, 5])

with nav_col1:
    if st.button(
        t["back"],
        key="room_service_back",
        use_container_width=True
    ):
        st.switch_page("app.py")




# =====================================
# БАНЕР НА ROOM SERVICE
# =====================================

ROOM_SERVICE_BANNER_CANDIDATES = [
    "image.png",
    "room_service_banner.png",
    "Screenshot 2026-09-09 025759.png",
    "room_service.png",
    "Room Service.png",
    "room_service_banner.jpg",
    "room_service_banner.jpeg",
]

room_service_banner_path = None

for banner_name in ROOM_SERVICE_BANNER_CANDIDATES:
    candidate_path = Path("assets") / banner_name

    if candidate_path.exists():
        room_service_banner_path = candidate_path
        break


if room_service_banner_path:
    st.image(
        str(room_service_banner_path),
        use_container_width=True
    )
else:
    st.warning(
        "Room Service банерът не е намерен. "
        "Провери точното име на снимката в папка assets."
    )


# =====================================
# НОМЕР НА СТАЯТА
# =====================================

room_number = str(st.query_params.get("room", st.session_state.get("room_number", 204)))
if st.session_state.get("room_number") != room_number:
    st.session_state.room_number = room_number
    st.session_state.cart = []
    st.session_state.last_order_id = None



# Room Service entitlement is stored per active stay, never per room forever.
try:
    from guest_stays import active_stay
    from database.db import get_connection
    _active_stay = active_stay(room_number)
    current_stay_id = _active_stay[0] if _active_stay else None
    room_service_gift = False
    if current_stay_id is not None:
        _conn = get_connection()
        _cur = _conn.cursor()
        try:
            _cur.execute(
                "SELECT is_complimentary FROM stay_room_service_policy WHERE stay_id=%s",
                (current_stay_id,),
            )
            _policy = _cur.fetchone()
            room_service_gift = bool(_policy and _policy[0])
        finally:
            _cur.close()
            _conn.close()
except Exception as error:
    st.error(f'Не може да се провери активният престой: {error}')
    st.stop()
if current_stay_id is None:
    st.warning('Няма активно настаняване за тази стая. Рецепцията трябва да отвори нов престой, преди да се изпрати поръчка.')
if room_service_gift:
    st.success('🎁 Комплимент от HAYASHI RESIDENCE. Изберете желаните артикули и изпратете поръчката.')

# Breakfast and dinner entitlements are separate from the full-stay Room Service gift.
try:
    from datetime import datetime
    from zoneinfo import ZoneInfo
    _today = datetime.now(ZoneInfo('Europe/Sofia')).date()
    _breakfast_gift = _dinner_gift = False
    if current_stay_id is not None:
        _conn = get_connection()
        _cur = _conn.cursor()
        try:
            _cur.execute(
                """SELECT service FROM stay_compliments
                   WHERE stay_id=%s AND service_date=%s
                     AND service IN ('BREAKFAST','DINNER')""",
                (current_stay_id, _today),
            )
            _included = {row[0] for row in _cur.fetchall()}
            _breakfast_gift = 'BREAKFAST' in _included
            _dinner_gift = 'DINNER' in _included
        finally:
            _cur.close()
            _conn.close()
except Exception as error:
    _breakfast_gift=_dinner_gift=False
    st.error(f"Комплиментите не могат да се проверят: {error}")
    st.stop()

# Refresh the active-day entitlements while a guest keeps this page open.
# The first render already queries Neon; this lightweight fragment detects changes
# made later by Reception, or the midnight change in Europe/Sofia.
@st.fragment(run_every="60s")
def refresh_guest_compliments():
    try:
        fresh_day = datetime.now(ZoneInfo("Europe/Sofia")).date()
        fresh_stay = active_stay(room_number)
        fresh_stay_id = fresh_stay[0] if fresh_stay else None
        fresh_services = set()
        fresh_room_service_gift = False
        if fresh_stay_id is not None:
            conn = get_connection()
            cur = conn.cursor()
            try:
                cur.execute("""SELECT service FROM stay_compliments
                    WHERE stay_id=%s AND service_date=%s
                      AND service IN ('BREAKFAST','DINNER')""",
                    (fresh_stay_id, fresh_day))
                fresh_services = {row[0] for row in cur.fetchall()}
                cur.execute("""SELECT is_complimentary FROM stay_room_service_policy
                    WHERE stay_id=%s""", (fresh_stay_id,))
                policy = cur.fetchone()
                fresh_room_service_gift = bool(policy and policy[0])
            finally:
                cur.close()
                conn.close()
        if (fresh_day != _today or fresh_stay_id != current_stay_id or
                ('BREAKFAST' in fresh_services) != _breakfast_gift or
                ('DINNER' in fresh_services) != _dinner_gift or
                fresh_room_service_gift != room_service_gift):
            # Prevent an old cart from retaining yesterday's complimentary status.
            st.session_state.cart = []
            st.session_state.pop("main_category_selector", None)
            st.rerun()
    except Exception as error:
        st.caption(f"Проверката на актуалните комплименти е неуспешна: {error}")

refresh_guest_compliments()

_cart_stay_key = f"{room_number}:{current_stay_id}"
if st.session_state.get("room_service_cart_stay_key") != _cart_stay_key:
    st.session_state.cart = []
    st.session_state.room_service_cart_stay_key = _cart_stay_key

def is_gift_item(item_id):
    return room_service_gift or (int(item_id)==1 and _breakfast_gift) or (int(item_id)==2 and _dinner_gift)

# Complimentary quantity limits are configurable in Neon and scoped to this stay/day.
_gift_caps = {}
_gift_used = {}
_gift_error = None
if current_stay_id is not None and (_breakfast_gift or _dinner_gift):
    from database.db import get_connection
    try:
        _conn = get_connection(); _cur = _conn.cursor()
        try:
            _cur.execute("""SELECT service,item_id,max_qty_per_stay_day FROM hotel_compliment_limits
                            WHERE service IN ('BREAKFAST','DINNER')""")
            _gift_caps = {int(i):int(cap) for _,i,cap in _cur.fetchall()}
            _cur.execute("""SELECT i.item_id,COALESCE(SUM(i.quantity),0) FROM room_service_order_items i
               JOIN room_service_orders o ON o.id=i.order_id
               WHERE o.stay_id=%s AND (o.created_at AT TIME ZONE 'Europe/Sofia')::date=%s
                 AND o.order_status <> 'CANCELLED' AND i.complimentary=TRUE
               GROUP BY i.item_id""",(current_stay_id,_today))
            _gift_used={int(i):int(q) for i,q in _cur.fetchall()}
        finally:_cur.close();_conn.close()
    except Exception as error:
        _gift_error=str(error)
        st.error(f'Лимитите на комплиментите не могат да се проверят: {error}')

def gift_remaining(item_id):
    if not is_gift_item(item_id) or room_service_gift:
        return None
    return max(0,_gift_caps.get(int(item_id),0)-_gift_used.get(int(item_id),0))

def cart_qty(item_id):
    return sum(int(i['id'])==int(item_id) for i in st.session_state.cart)

# =====================================
# КАРТА С НОМЕРА НА СТАЯТА
# =====================================

st.markdown(
    f"""
    <div style="
        border:1px solid #D4AF37;
        border-radius:14px;
        padding:14px 18px;
        margin-top:14px;
        margin-bottom:18px;
        text-align:center;
        color:#F5E6C8;
        background:linear-gradient(
            135deg,
            rgba(15,23,42,0.96),
            rgba(8,14,25,0.96)
        );
        font-size:22px;
        font-weight:800;
        box-shadow:0 0 12px rgba(212,175,55,0.18);
    ">
        🛎️ {t["room"]} {room_number}
    </div>
    """,
    unsafe_allow_html=True
)

# =====================================
# МИНИ БАР · ВИЗУАЛИЗАЦИЯ ПО СТАЯ
# =====================================
st.markdown('''<style>
[data-testid="stExpander"] {border:1px solid #d4af37;}
</style>''',unsafe_allow_html=True)
with st.expander('🧊 Мини бар · продукти и заявка',expanded=False):
    from hotel_extras import minibar_for_room, confirm_minibar
    try:
        stay_id, products=minibar_for_room(room_number)
        if not stay_id:
            st.info('Няма активно настаняване за стаята.')
        elif not products:
            st.info('Няма налични продукти.')
        else:
            for product_id,name,stock,price in products:
                if stock<=0:continue
                with st.container(border=True):
                    st.write(f'**{name}** · €{price:.2f} · налични {stock} бр.')
                    qty=st.number_input('Количество',min_value=1,max_value=int(stock),value=1,key=f'mb_qty_{product_id}')
                    if st.button('🧺 Избери',key=f'mb_choose_{product_id}'):
                        st.session_state.mb_pending=(product_id,name,int(qty),float(price))
            pending=st.session_state.get('mb_pending')
            if pending:
                pid,name,qty,price=pending
                st.warning(f'Моля, потвърдете, че желаете {qty} × {name} от минибара. Общо €{qty*price:.2f} ще бъде добавено към сметката на стаята.')
                a,b=st.columns(2)
                if a.button('✅ Потвърждавам заявката',key='mb_confirm',type='primary'):
                    try:
                        request_id=confirm_minibar(room_number,pid,qty)
                        st.session_state.pop('mb_pending',None)
                        st.success(f'Заявка №{request_id} е записана към сметката на стаята.')
                        st.rerun()
                    except Exception as error:st.error(str(error))
                if b.button('Откажи',key='mb_cancel'):
                    st.session_state.pop('mb_pending',None);st.rerun()
    except Exception as error:st.error(f'Минибарът не може да се зареди: {error}')


# =====================================
# ЗАГЛАВИЕ НА МЕНЮТО + ЛОГО CASA BALA
# =====================================

CASA_BALA_LOGO_CANDIDATES = [
    Path("assets") / "casabala.logo.jpg",
    Path("assets") / "casa_bala_logo.jpg",
    Path("assets") / "casabala_logo.png",
]
casa_bala_logo_path = next(
    (path for path in CASA_BALA_LOGO_CANDIDATES if path.exists()),
    None
)
casa_bala_logo_uri = (
    asset_data_uri(casa_bala_logo_path)
    if casa_bala_logo_path
    else ""
)
logo_html = (
    f'<img src="{casa_bala_logo_uri}" alt="Casa Bala" '
    'style="width:58px;height:58px;object-fit:cover;border-radius:12px;'
    'border:1px solid rgba(212,175,55,0.70);box-shadow:0 0 14px rgba(212,175,55,0.22);">'
    if casa_bala_logo_uri
    else ""
)

st.markdown(
    f"""
    <div style="
        display:flex;
        align-items:center;
        justify-content:space-between;
        gap:14px;
        color:#F5E6C8;
        font-size:28px;
        font-weight:800;
        margin-top:28px;
        margin-bottom:18px;
        padding-bottom:10px;
        border-bottom:1px solid rgba(212,175,55,0.40);
    ">
        <span>🍽️ {t["room_service_menu"]}</span>
        {logo_html}
    </div>
    """,
    unsafe_allow_html=True
)


# =====================================
# КАТЕГОРИИ
# =====================================

if not room_service_gift and (_breakfast_gift or _dinner_gift):
    categories = (["Breakfast"] if _breakfast_gift else []) + (["Main Course"] if _dinner_gift else [])
else:
    categories = ["Breakfast", "Main Course", "Desserts", "Drinks"]

category_display = {
    "Breakfast": f"🍳 {t['breakfast']}",
    "Main Course": f"🍽️ {t['main_courses']}",
    "Desserts": f"🍰 {t['desserts']}",
    "Drinks": f"🥤 {t['beverages']}"
}

reverse_display = {
    displayed_name: internal_name
    for internal_name, displayed_name
    in category_display.items()
}

category_names = [
    category_display[category]
    for category in categories
]

if st.session_state.get("main_category_selector") not in category_names:
    st.session_state.pop("main_category_selector", None)
selected_display = st.segmented_control(
    "",
    category_names,
    default=category_names[0],
    key="main_category_selector"
)

selected_category = reverse_display.get(
    selected_display,
    categories[0]
)


# =====================================
# ДЕМОНСТРАЦИОННИ АРТИКУЛИ
# =====================================

demo_items = {
    "Breakfast": [
        (
            1,
            t["english_breakfast"],
            18,
            t["english_breakfast_description"]
        )
    ],

    "Main Course": [
        (
            2,
            t["club_sandwich"],
            24,
            t["club_sandwich_description"]
        )
    ],

    "Desserts": [
        (
            3,
            t["chocolate_souffle"],
            12,
            t["chocolate_souffle_description"]
        )
    ],

    "Drinks": [
        (
            4,
            t["mineral_water"],
            4,
            t["mineral_water_description"]
        )
    ]
}

items = demo_items.get(selected_category, [])
if not room_service_gift and (_breakfast_gift or _dinner_gift):
    _allowed = ({1} if _breakfast_gift else set()) | ({2} if _dinner_gift else set())
    items = [item for item in items if int(item[0]) in _allowed]
    st.info('🎁 За този ден са показани само включените в комплимента ястия. Поръчката се изпраща нормално до кухнята.')


if _breakfast_gift or _dinner_gift:
    included = (['🍳 Закуска'] if _breakfast_gift else []) + (['🍽️ Вечеря'] if _dinner_gift else [])
    st.success('🎁 Комплимент от HAYASHI RESIDENCE: ' + ', '.join(included) + '. Изберете количество и натиснете „Добави“.')

# =====================================
# СНИМКИ НА ROOM SERVICE АРТИКУЛИТЕ
# =====================================

burger_images = {}

# =====================================
# ПОКАЗВАНЕ НА АРТИКУЛИТЕ
# =====================================

if not items:

    st.info(
        t["no_items"]
    )

else:

    for item_index, item in enumerate(items):

        item_id = item[0]
        item_name = item[1]
        price = float(item[2])
        description = item[3] if len(item) > 3 else ""
        item_drink_group = item[4] if len(item) > 4 else ""
        item_wine_type = item[5] if len(item) > 5 else ""
        item_alcohol_type = item[6] if len(item) > 6 else ""

        col1, col2, col3, col4 = st.columns(
            [6, 0.7, 1.3, 1.7]
        )

        # =====================================
        # ИМЕ НА АРТИКУЛА
        # =====================================

        with col1:

            st.markdown(
                f"""
                <div style="
                    background-color:#0F172A;
                    border:1px solid #24324A;
                    border-radius:12px;
                    padding:12px 14px;
                    color:#F5E6C8;
                    font-weight:700;
                    font-size:18px;
                    min-height:52px;
                    display:flex;
                    align-items:center;
                ">
                    {item_name}
                </div>
                """,
                unsafe_allow_html=True
            )
            drink_variants = {

                "Кока-Кола 250ml": [
                    "Coca-Cola",
                    "Coca-Cola Zero"
                ],

                "Фанта 250ml": [
                    "Портокал",
                    "Лимон",
                    "Екзотик"
                ],

                "Натурален сок Cappy": [
                    "Праскова",
                    "Портокал",
                    "Ябълка",
                    "Мултивитамин"
                ],

                "Студен чай Fuzetea": [
                    "Праскова",
                    "Лимон",
                    "Зелен чай"
                ],

                "Schweppes Сода": [
                    "Сода",
                    "Тоник",
                    "Bitter Lemon"
                ]
            }

            selected_variant = ""

            if item_name in drink_variants:
                
                variant_col, _ = st.columns([2, 8])

                with variant_col:
                
                    selected_variant = st.selectbox(
                        "",
                        drink_variants[item_name],
                        key=f"variant_{item_id}_{item_index}"
                    )

        # =====================================
        # ИНФОРМАЦИЯ И КОМЕНТАР
        # =====================================
        
        with col2:
        
            with st.popover("ℹ️"):
        
                st.markdown(
                    f"""
                    <div style="
                        color:#F5E6C8;
                        font-size:28px;
                        font-weight:800;
                        text-align:center;
                        margin-bottom:10px;
                    ">
                        {item_name}
                    </div>
                    """,
                    unsafe_allow_html=True
            )
    
                drink_images = {
                    "Кока-Кола 250ml": "assets/kola.png",
                    "Спрайт 250ml": "assets/sprite.png",
                    "Фанта 250ml": "assets/fanta port.png",
                    "Минерална вода Банкя 330ml": "assets/bankq.png",
                
                    "Натурален сок Cappy": "assets/kapu praskova.png",
                    "Студен чай Fuzetea": "assets/stud.chai.png",
                    "Red Bull": "assets/red bul.png",
                    "Фреш 200ml": "assets/фреш.png",
                
                    "Капучино": "assets/kapochino.png",
                    "Бяло фрапе": "assets/фон топла напитка.png",
                    "Бяло фрапе с вкус": "assets/фон топла напитка.png",
                    "Черно фрапе": "assets/фон топла напитка.png",
                
                    "Beluga": "assets/beluga.png",
                    "Руски стандарт": "assets/ruski stand.png",
                    "Бургас 63": "assets/burgas 63.png",
                
                    "Bushmills": "assets/bushmils.png",
                    "Bushmills Black": "assets/bushmils black.png",
                    "Jack Daniels": "assets/jack.png",
                    "Jameson": "assets/jameson.png",
                    "Jameson Black Barrel": "assets/jameson.png"
                }
    
                image_path = burger_images.get(item_name)
    
                if not image_path:
                    image_path = drink_images.get(item_name)

                if image_path:
        
                    try:
                        st.image(
                            image_path,
                            use_container_width=True
                        )
        
                    except Exception:
                        st.caption(
                            "Снимката временно не е налична."
                        )
        
                if item_drink_group == "🥃 Алкохол":
        
                    st.markdown(
                        """
                        <div style="
                            background:#1F2937;
                            color:#FFD54F;
                            border:1px solid #D4AF37;
                            border-radius:10px;
                            padding:10px;
                            text-align:center;
                            font-weight:700;
                            margin-bottom:10px;
                        ">
                            🥃 Посочената цена е за 50 мл.
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
        
                if description:
        
                    st.write(
                        description
                    )
        
                else:
        
                    st.info(
                        "Няма описание."
                    )
        
                comment_label = t["comment"]

                if selected_category != "Drinks":
                    comment_label = t["kitchen_comment"]
        
                comment = st.text_area(
                    comment_label,
                    placeholder=t["comment_placeholder"],
                    key=f"comment_{item_id}_{item_index}",
                    height=80
                )
        
                if st.button(
                    t["save_comment"],
                    key=f"save_{item_id}_{item_index}"
                ):
        
                    st.session_state[
                        f"saved_note_{item_id}_{item_index}"
                    ] = comment
        
                    st.success(
                        t["comment_saved"]
                    )
        # =====================================
        # ЦЕНА
        # =====================================

        with col3:

            st.markdown(
                f"""
                <div style="
                    color:#FFD54F;
                    font-weight:700;
                    font-size:18px;
                    padding-left:15px;
                ">
                    {"🎁 КОМПЛИМЕНТ" if is_gift_item(item_id) else f"€ {price:.2f}"}
                </div>
                """,
                unsafe_allow_html=True
            )

        # =====================================
        # ДОБАВЯНЕ В КОЛИЧКАТА
        # =====================================
        

        with col4:

            item_is_in_cart = any(
                cart_item["id"] == item_id
                for cart_item in st.session_state.cart
            )

            if item_is_in_cart:

                st.markdown(
                    f"""
                    <div style="
                        background:#198754;
                        color:white;
                        border-radius:8px;
                        padding:4px 8px;
                        text-align:center;
                        font-size:12px;
                        font-weight:700;
                        margin-bottom:4px;
                    ">
                        ✅ {t["Added"]}
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            _remaining = gift_remaining(item_id)
            if _remaining is not None:
                st.caption(f'Остават {_remaining} комплиментни бр. за днес')
            _gift_qty = 1
            if is_gift_item(item_id):
                _quantity_key = f"gift_quantity_{item_id}"
                _max_quantity = max(1, _remaining) if _remaining is not None else 20
                if st.session_state.get(_quantity_key, 1) > _max_quantity:
                    st.session_state[_quantity_key] = _max_quantity
                _gift_qty = st.number_input(
                    "Количество", min_value=1,
                    max_value=max(1, _remaining) if _remaining is not None else 20,
                    value=1, step=1, key=f"gift_quantity_{item_id}")
            if st.button(t["Add"], key=f"Add_{item_id}",
                         disabled=(_gift_error is not None and is_gift_item(item_id)) or
                                  (_remaining is not None and cart_qty(item_id) + int(_gift_qty) > _remaining)):

                saved_comment = st.session_state.get(
                    f"saved_note_{item_id}_{item_index}",
                    ""
                )

                final_name = item_name

                if item_name in drink_variants and selected_variant:
                    final_name = (
                        f"{item_name} - {selected_variant}"
                    )

                for _ in range(int(_gift_qty)):
                    add_to_cart(
                        item_id=item_id,
                        item_name=final_name,
                        price=price,
                        note=saved_comment
                    )

                st.rerun()
# =====================================
# КОЛИЧКА
# =====================================

st.divider()

st.subheader(
    f"🛒 {t['cart']}"
)



if st.session_state.room_service_error:
    st.error(
        "Поръчката не беше изпратена.\n\n"
        f"Причина: {st.session_state.room_service_error}"
    )

    st.session_state.room_service_error = None


if st.session_state.last_order_id is not None:
    st.success(
        f"✅ Room Service поръчката е изпратена успешно!\n\n"
        f"🧾 Номер на поръчката: "
        f"{st.session_state.last_order_id}\n\n"
        f"🛎️ Стая № {room_number}\n\n"
        f"Рецепцията вече вижда Вашата поръчка."
        "Сумата по вашата поръчка ще бъде добавена към стаята ви."
    )

    st.session_state.last_order_id = None


if not st.session_state.cart:
    st.info(
        t["no_selected_items"]
    )

else:
    grouped = {}

    for item in st.session_state.cart:
        group_key = (
            item["id"],
            item.get("note", "")
        )

        if group_key not in grouped:
            grouped[group_key] = {
                "id": item["id"],
                "name": item["name"],
                "price": item["price"],
                "note": item.get("note", ""),
                "qty": 0
            }

        grouped[group_key]["qty"] += 1

    total = 0

    for data in grouped.values():
        qty = data["qty"]
        row_total = qty * data["price"]

        c1, c2, c3, c4, c5 = st.columns(
            [5, 1, 1, 1, 1]
        )

        with c1:
            st.write(
                data["name"]
            )

            if data["note"]:
                st.caption(
                    f"📝 {data['note']}"
                )

        with c2:
            if st.button(
                "➖",
                key=(
                    f"minus_{data['id']}_"
                    f"{data['note']}"
                )
            ):
                remove_one_from_cart(
                    data["id"],
                    data["note"]
                )

                st.rerun()

        with c3:
            st.write(
                f"x{qty}"
            )

        with c4:
            _plus_remaining = gift_remaining(data["id"])
            if st.button(
                "➕",
                disabled=(_plus_remaining is not None and cart_qty(data["id"]) >= _plus_remaining),
                key=(
                    f"plus_{data['id']}_"
                    f"{data['note']}"
                )
            ):
                add_to_cart(
                    item_id=data["id"],
                    item_name=data["name"],
                    price=data["price"],
                    note=data["note"]
                )

                st.rerun()

        with c5:
            st.write(
                "🎁 Комплимент" if is_gift_item(data["id"]) else f"€ {row_total:.2f}"
            )

        total += row_total

    _payable = sum(v['qty'] * v['price'] for v in grouped.values() if not is_gift_item(v['id']))
    if _payable > 0:
        st.success(f"За плащане: € {_payable:.2f}")
    else:
        st.success("🎁 Комплимент · без сума за плащане")

    # =====================================
# ФИНАЛНИ БУТОНИ
# =====================================

clear_col, send_col = st.columns(2)

with clear_col:
    if st.button(
        t["clear_cart"],
        key="clear_room_service_cart",
        use_container_width=True
    ):
        st.session_state.cart = []
        st.rerun()

with send_col:
    if st.button(
        t["send_order"],
        key="send_room_service_order",
        type="primary",
        use_container_width=True,
        disabled=(current_stay_id is None or not st.session_state.cart)
    ):
        try:
            order_id = create_room_service_order(
                room_number=room_number,
                cart=st.session_state.cart
            )

            st.session_state.cart = []
            st.session_state.last_order_id = order_id
            st.session_state.room_service_error = None

            st.rerun()

        except Exception as error:
            st.session_state.room_service_error = str(error)
            st.rerun()



# =====================================
# БРАНДИРАНЕ
# =====================================

st.divider()

st.caption(
    "Powered by HMITSEVAPPS"
)
