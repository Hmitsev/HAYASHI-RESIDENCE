import base64
from pathlib import Path

import streamlit as st

from database.db import get_connection


# =====================================
# НАСТРОЙКИ НА СТРАНИЦАТА
# =====================================
st.set_page_config(
    page_title="HAYASHI Kitchen & Lobby",
    page_icon="👨‍🍳",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# =====================================
# BACKGROUND
# =====================================
BACKGROUND_CANDIDATES = [
    "Designer (10).png",
    "kitchen_background.png",
    "kitchen_banner.png",
    "Screenshot 2026-09-09 025744.png",
]


def find_asset(file_names):
    for file_name in file_names:
        file_path = Path("assets") / file_name
        if file_path.exists():
            return file_path
    return None


@st.cache_data
def get_base64_image(file_path):
    with open(file_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode()


background_path = find_asset(BACKGROUND_CANDIDATES)
background_css = ""

if background_path:
    background_base64 = get_base64_image(background_path)
    background_css = f"""
        background-image:
            linear-gradient(
                rgba(3, 5, 8, 0.76),
                rgba(3, 5, 8, 0.92)
            ),
            url("data:image/png;base64,{background_base64}");
        background-size: cover;
        background-position: center;
        background-repeat: no-repeat;
        background-attachment: fixed;
    """


# =====================================
# CSS
# =====================================
st.markdown(
    f"""
    <style>
    .stApp {{
        {background_css}
        background-color: #080B12;
        color: #F5E6C8;
    }}

    [data-testid="stHeader"] {{ background: transparent; }}
    [data-testid="stStatusWidget"],
    [data-testid="stSpinner"],
    .stSpinner {{ display: none !important; }}
    footer {{ visibility: hidden; }}

    .block-container {{
        max-width: 1500px;
        padding-top: 1.2rem;
        padding-bottom: 4rem;
    }}

    h1, h2, h3, h4 {{ color: #F5E6C8 !important; }}
    p, label, span {{ color: #F5E6C8; }}

    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: rgba(7, 11, 18, 0.90);
        border: 1px solid rgba(212, 175, 55, 0.34);
        border-radius: 18px;
        box-shadow: 0 14px 35px rgba(0, 0, 0, 0.30);
    }}

    [data-testid="stMetric"] {{
        background: rgba(7, 11, 18, 0.78);
        border: 1px solid rgba(212, 175, 55, 0.28);
        border-radius: 16px;
        padding: 16px;
    }}

    [data-testid="stAlert"] {{
        background: rgba(7, 11, 18, 0.90);
        border: 1px solid rgba(212, 175, 55, 0.30);
        border-radius: 14px;
    }}

    div[data-testid="stButton"] button {{
        border-radius: 12px;
        font-weight: 700;
        min-height: 44px;
    }}

    div[data-testid="stButton"] button[kind="primary"] {{
        background: linear-gradient(135deg, #B98528, #D4AF37, #F5D77B) !important;
        border: 1px solid #F5D77B !important;
        color: #111111 !important;
        font-weight: 800 !important;
    }}

    div[data-testid="stButton"] button[kind="primary"] p {{
        color: #111111 !important;
        font-weight: 800 !important;
    }}

    @media only screen and (max-width: 768px) {{
        .block-container {{
            padding-left: 0.8rem;
            padding-right: 0.8rem;
        }}
        h1 {{ font-size: 30px !important; }}
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


# =====================================
# SESSION STATE
# =====================================
if "kitchen_auth" not in st.session_state:
    st.session_state.kitchen_auth = False
if "kitchen_message" not in st.session_state:
    st.session_state.kitchen_message = None
if "kitchen_error" not in st.session_state:
    st.session_state.kitchen_error = None


# =====================================
# ДОСТЪП ДО КУХНЯТА
# =====================================
KITCHEN_PASSWORD = "kitchen2026"

if not st.session_state.kitchen_auth:
    st.title("👨‍🍳 HAYASHI Kitchen & Lobby")
    st.caption("Достъп до активните хотелски поръчки")

    password = st.text_input(
        "Парола",
        type="password",
        key="kitchen_password",
    )

    if st.button(
        "Вход",
        key="kitchen_login",
        type="primary",
        use_container_width=True,
    ):
        if password == KITCHEN_PASSWORD:
            st.session_state.kitchen_auth = True
            st.rerun()
        else:
            st.error("Невалидна парола.")
    st.stop()


# =====================================
# ГОРНА ЛЕНТА
# =====================================
title_col, logout_col = st.columns([6, 1])

with title_col:
    st.markdown(
        """
        <div style="
            text-align:center;
            color:#D4AF37;
            font-size:34px;
            font-weight:900;
            letter-spacing:1px;
            padding-top:4px;
        ">
            👨‍🍳 HAYASHI · KITCHEN & LOBBY CASA BALA
        </div>
        """,
        unsafe_allow_html=True,
    )

with logout_col:
    if st.button(
        "🚪 Изход",
        key="kitchen_logout",
        use_container_width=True,
    ):
        st.session_state.kitchen_auth = False
        st.rerun()


# =====================================
# UNIFIED FOOD / DRINK SERVICE BOARD
# =====================================
from html import escape

st.markdown("""
<style>
@keyframes hayashiBell {0%,100%{transform:rotate(0)} 20%{transform:rotate(18deg)} 40%{transform:rotate(-16deg)} 60%{transform:rotate(12deg)} 80%{transform:rotate(-8deg)}}
.hayashi-bell {text-align:center;font-size:46px;animation:hayashiBell .85s ease-in-out infinite}
.hayashi-bell strong {color:#ff6464;font-size:26px}
.hayashi-food {background:#302111;border-left:6px solid #ffad46;padding:12px;border-radius:10px;margin:7px 0;font-size:19px;font-weight:800}
.hayashi-drink {background:#102a37;border-left:6px solid #55caff;padding:12px;border-radius:10px;margin:7px 0;font-size:19px;font-weight:800}
.hayashi-room {font-size:28px;font-weight:900;color:#ffd36b}
</style>
""", unsafe_allow_html=True)

# Demo Room Service IDs 1-4; classification by menu ID is reliable even with translations.
# All other items are classified using a small fallback for the existing demo menus.
DRINK_WORDS = ('вода', 'напит', 'кафе', 'чай', 'сок', 'бира', 'вино', 'кока', 'кола',
               'спрайт', 'фанта', 'water', 'coffee', 'tea', 'juice', 'beer', 'wine',
               'cola', 'sprite', 'fanta', 'espresso', 'cappuccino', 'whisky', 'vodka')

def kind_of(item):
    if item['source'] == 'LOBBY':
        return 'DRINK' if item['department'] == 'BAR' else 'FOOD'
    if item['menu_id'] == 4:
        return 'DRINK'
    if item['menu_id'] in (1, 2, 3):
        return 'FOOD'
    return 'DRINK' if any(word in item['name'].lower() for word in DRINK_WORDS) else 'FOOD'


def load_orders():
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT rso.id, hr.room_number, rso.created_at, rso.order_status,
                   rso.total_amount, i.id, i.item_id, i.item_name,
                   i.quantity, i.unit_price, i.notes, COALESCE(i.item_status,'NEW')
            FROM room_service_orders rso
            JOIN hotel_rooms hr ON hr.id = rso.room_id
            JOIN room_service_order_items i ON i.order_id = rso.id
            WHERE rso.order_status NOT IN ('COMPLETED','CANCELLED')
              AND COALESCE(i.item_status,'NEW') NOT IN ('COMPLETED','CANCELLED')
            ORDER BY rso.created_at, rso.id, i.id
        """)
        room_rows = cur.fetchall()
        cur.execute("""
            SELECT o.id, o.table_number, o.created_at, o.order_status,
                   o.total_amount, i.id, i.item_name, i.quantity,
                   i.unit_price, COALESCE(i.department,'BAR'),
                   COALESCE(i.item_status,'NEW')
            FROM lobby_bar_orders o
            JOIN lobby_bar_order_items i ON i.order_id = o.id
            WHERE o.order_status NOT IN ('COMPLETED','CANCELLED')
              AND COALESCE(i.item_status,'NEW') NOT IN ('COMPLETED','CANCELLED')
            ORDER BY o.created_at, o.id, i.id
        """)
        lobby_rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    orders = {}
    for r in room_rows:
        key = ('ROOM', r[0])
        if key not in orders:
            orders[key] = {'source':'ROOM', 'id':r[0], 'place':str(r[1]),
                           'created':r[2], 'status':r[3], 'total':r[4], 'items':[]}
        orders[key]['items'].append({'source':'ROOM','id':r[5],'menu_id':r[6],
            'name':r[7],'qty':r[8],'price':r[9],'note':r[10],
            'status':r[11], 'department':''})
    for r in lobby_rows:
        key = ('LOBBY', r[0])
        if key not in orders:
            orders[key] = {'source':'LOBBY', 'id':r[0], 'place':str(r[1]),
                           'created':r[2], 'status':r[3], 'total':r[4], 'items':[]}
        orders[key]['items'].append({'source':'LOBBY','id':r[5],'menu_id':None,
            'name':r[6],'qty':r[7],'price':r[8],'note':'',
            'status':r[10], 'department':str(r[9]).upper()})
    return list(orders.values())


def change_item(source, order_id, item_id, new_status):
    if new_status not in ('PREPARING','READY'):
        raise ValueError('Невалиден статус')
    order_table, item_table = (('room_service_orders','room_service_order_items')
                               if source == 'ROOM' else
                               ('lobby_bar_orders','lobby_bar_order_items'))
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(f"""UPDATE {item_table} SET item_status = %s
            WHERE id = %s AND order_id = %s
              AND COALESCE(item_status,'NEW') IN ('NEW','PREPARING')""",
            (new_status,item_id,order_id))
        if cur.rowcount:
            # Parent READY only after every non-cancelled item is READY.
            # Reception and existing service screens read this same parent status.
            cur.execute(f"""UPDATE {order_table} SET order_status = CASE
                WHEN NOT EXISTS (SELECT 1 FROM {item_table}
                    WHERE order_id = %s AND COALESCE(item_status,'NEW')
                    NOT IN ('READY','COMPLETED','CANCELLED')) THEN 'READY'
                ELSE 'PREPARING' END,
                updated_at = CURRENT_TIMESTAMP
                WHERE id = %s AND order_status NOT IN ('COMPLETED','CANCELLED')""",
                (order_id,order_id))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def change_group(source, order_id, item_ids, new_status):
    # Batch by food or drink, never overwrite already READY items.
    if not item_ids or new_status not in ('PREPARING','READY'):
        return
    order_table, item_table = (('room_service_orders','room_service_order_items')
                               if source == 'ROOM' else
                               ('lobby_bar_orders','lobby_bar_order_items'))
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(f"""UPDATE {item_table} SET item_status = %s
            WHERE order_id = %s AND id = ANY(%s)
              AND COALESCE(item_status,'NEW') IN ('NEW','PREPARING')""",
            (new_status,order_id,list(item_ids)))
        cur.execute(f"""UPDATE {order_table} SET order_status = CASE
            WHEN NOT EXISTS (SELECT 1 FROM {item_table}
                WHERE order_id = %s AND COALESCE(item_status,'NEW')
                NOT IN ('READY','COMPLETED','CANCELLED')) THEN 'READY'
            ELSE 'PREPARING' END,
            updated_at = CURRENT_TIMESTAMP
            WHERE id = %s AND order_status NOT IN ('COMPLETED','CANCELLED')""",
            (order_id,order_id))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


@st.fragment(run_every='15s')
def live_board():
    try:
        orders = load_orders()
    except Exception as error:
        st.error(f'Поръчките не могат да се заредят: {error}')
        return
    pending = sum(any(i['status'] == 'NEW' for i in o['items']) for o in orders)
    a,b,c = st.columns(3)
    a.metric('Активни поръчки',len(orders))
    b.metric('Нови поръчки',pending)
    c.metric('Готови за доставка',sum(all(i['status'] == 'READY' for i in o['items']) for o in orders))
    if pending:
        st.markdown(f'<div class="hayashi-bell">🔔 <strong>{pending}</strong></div>',unsafe_allow_html=True)
    if not orders:
        st.success('Няма активни поръчки.')
        return
    for order in orders:
        source, oid = order['source'],order['id']
        with st.container(border=True):
            if source == 'ROOM':
                st.markdown(f'<div class="hayashi-room">🛎️ СТАЯ {escape(order["place"])} · ПОРЪЧКА #{oid}</div>',unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="hayashi-room">🍹 LOBBY · МАСА {escape(order["place"])} · ПОРЪЧКА #{oid}</div>',unsafe_allow_html=True)
            if order['created']:
                st.caption(f'Получена: {order["created"].strftime("%d.%m.%Y %H:%M")}')
            if order['status'] == 'READY':
                st.success('🟢 ГОТОВА ЗА ДОСТАВЯНЕ · видима за рецепция / сервиз')
            elif order['status'] == 'PREPARING':
                st.warning('🟡 В ПОДГОТОВКА')
            else:
                st.error('🔴 НОВА ПОРЪЧКА')
            for kind, title in (('FOOD','🍽️ ХРАНА · КУХНЯ'),('DRINK','🥤 НАПИТКИ · ЛОБИ БАР')):
                group = [i for i in order['items'] if kind_of(i) == kind]
                if not group:
                    continue
                st.markdown(f'### {title}')
                for item in group:
                    left,right = st.columns([5,3],vertical_alignment='center')
                    with left:
                        css = 'hayashi-food' if kind == 'FOOD' else 'hayashi-drink'
                        st.markdown(f'<div class="{css}">{escape(str(item["name"]))} × {item["qty"]}</div>',unsafe_allow_html=True)
                        if item['note']:
                            st.caption(f'📝 {item["note"]}')
                    with right:
                        status = item['status']
                        if status == 'READY':
                            st.success('🟢 ГОТОВО')
                        elif status == 'PREPARING':
                            st.warning('🟡 ПОДГОТВЯ СЕ')
                        else:
                            st.error('🔴 НОВО')
                        x,y = st.columns(2)
                        if x.button('🟡 Подготовка',key=f'prep_{source}_{oid}_{item["id"]}',
                                    disabled=status != 'NEW',use_container_width=True):
                            try:
                                change_item(source,oid,item['id'],'PREPARING')
                                st.rerun(scope='fragment')
                            except Exception as e:
                                st.error(str(e))
                        if y.button('✅ Готово',key=f'ready_{source}_{oid}_{item["id"]}',
                                    disabled=status == 'READY',use_container_width=True):
                            try:
                                change_item(source,oid,item['id'],'READY')
                                st.rerun(scope='fragment')
                            except Exception as e:
                                st.error(str(e))
                pending_ids = [i['id'] for i in group if i['status'] in ('NEW','PREPARING')]
                p,r = st.columns(2)
                if p.button(f'🟡 Подготви всички · {"храна" if kind == "FOOD" else "напитки"}',
                            key=f'group_p_{source}_{oid}_{kind}',disabled=not any(i['status']=='NEW' for i in group),use_container_width=True):
                    try:
                        change_group(source,oid,pending_ids,'PREPARING')
                        st.rerun(scope='fragment')
                    except Exception as e:
                        st.error(str(e))
                if r.button(f'✅ Готови всички · {"храна" if kind == "FOOD" else "напитки"}',
                            key=f'group_r_{source}_{oid}_{kind}',disabled=not pending_ids,use_container_width=True):
                    try:
                        change_group(source,oid,pending_ids,'READY')
                        st.rerun(scope='fragment')
                    except Exception as e:
                        st.error(str(e))
            st.caption('Общият статус става READY само когато храната и напитките са готови.')

live_board()
st.caption('Powered by HMITSEVAPPS')
