
import streamlit as st
import uuid
import base64
import mimetypes
from pathlib import Path
from database.db import get_connection



# =====================================
# НАСТРОЙКИ
# =====================================

st.set_page_config(
    page_title="Reception",
    page_icon="🛎️",
    layout="wide"
)

# =====================================
# ФОН НА РЕЦЕПЦИЯТА
# =====================================
def reception_asset_data_uri(asset_path):
    path = Path(asset_path)
    if not path.exists():
        return ""
    mime_type = mimetypes.guess_type(path.name)[0] or "image/png"
    encoded = base64.b64encode(path.read_bytes()).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"

reception_background_path = Path("assets") / "Screenshot 2026-09-09 025744.png"
if reception_background_path.exists():
    reception_background_uri = reception_asset_data_uri(reception_background_path)
    st.markdown(
        f"""
        <style>
        .stApp {{
            background:
                linear-gradient(rgba(3,5,9,.58), rgba(3,5,9,.68)),
                url('{reception_background_uri}') center center / 90% auto fixed no-repeat;
            background-color:#080b10;
        }}
        .stApp::before {{
            content:""; position:fixed; inset:0; pointer-events:none; z-index:0;
            background:rgba(0,0,0,.08);
            backdrop-filter:blur(1px);
            -webkit-backdrop-filter:blur(1px);
        }}
        [data-testid="stAppViewContainer"] > .main, [data-testid="stSidebar"] {{ position:relative; z-index:1; }}
        div[data-testid="stButton"] > button {{
            min-height:52px; border-radius:12px; border:1px solid rgba(212,175,55,.55);
            background:rgba(15,23,42,.90); color:#F5E6C8; font-weight:750;
        }}
        div[data-testid="stButton"] > button:hover {{
            border-color:#D4AF37; color:#FFD54F; background:rgba(23,32,50,.96);
        }}
        @media only screen and (max-width:768px) {{
            .stApp {{
                background-size:auto 100% !important;
                background-position:center top !important;
                background-attachment:scroll !important;
                background-repeat:no-repeat !important;
                min-height:100vh;
            }}
            .stApp::before {{
                background:rgba(0,0,0,.14);
                backdrop-filter:none;
                -webkit-backdrop-filter:none;
            }}
        }}
        </style>
        """, unsafe_allow_html=True
    )


# =====================================
# ДОСТЪП ДО РЕЦЕПЦИЯ
# =====================================

RECEPTION_PASSWORD = "reception2026"

if "reception_auth" not in st.session_state:
    st.session_state.reception_auth = False


if not st.session_state.reception_auth:

    st.title("🛎️ Reception")

    password = st.text_input(
        "Парола",
        type="password",
        key="reception_password"
    )

    if st.button(
        "Вход",
        key="reception_login",
        type="primary"
    ):
        if password == RECEPTION_PASSWORD:
            st.session_state.reception_auth = True
            st.rerun()
        else:
            st.error("Невалидна парола.")

    st.stop()

# =====================================
# ИЗХОД
# =====================================

logout_col1, logout_col2 = st.columns([5, 1])

with logout_col2:
    if st.button(
        "🚪 Изход",
        key="reception_logout",
        use_container_width=True
    ):
        st.session_state.reception_auth = False
        st.rerun()


# =====================================
# ЗАГЛАВИЕ И КАМБАНКА ЗА ИЗВЕСТИЯ
# =====================================

st.markdown(
    """
    <style>

    @keyframes bellShake {
        0% { transform: rotate(0deg); }
        15% { transform: rotate(18deg); }
        30% { transform: rotate(-16deg); }
        45% { transform: rotate(12deg); }
        60% { transform: rotate(-10deg); }
        75% { transform: rotate(6deg); }
        100% { transform: rotate(0deg); }
    }

    @keyframes notificationPulse {
        0% {
            box-shadow: 0 0 0 0 rgba(255,70,70,.75);
        }

        70% {
            box-shadow: 0 0 0 10px rgba(255,70,70,0);
        }

        100% {
            box-shadow: 0 0 0 0 rgba(255,70,70,0);
        }
    }

    .notification-bell-wrapper {
        display:flex;
        justify-content:flex-end;
        align-items:center;
        width:100%;
        min-height:80px;
    }

    .notification-bell {
        position:relative;
        font-size:56px;
        animation: bellShake 0.85s ease-in-out infinite;
        transform-origin:75% 10%;
        line-height:1;
    }

    .notification-count {
        position:absolute;
        top:-10px;
        right:-14px;

        min-width:26px;
        height:26px;

        display:flex;
        align-items:center;
        justify-content:center;

        background:#ff3b3b;
        color:white;

        border-radius:999px;
        border:2px solid white;

        font-size:13px;
        font-weight:900;

        animation: notificationPulse 1.4s infinite;
    }

    @media only screen and (max-width:768px){

        .notification-bell{
            font-size:46px;
        }

        .notification-count{
            min-width:22px;
            height:22px;
            font-size:11px;
        }
    }

    </style>
    """,
    unsafe_allow_html=True
)

# =====================================
# ЗАРЕЖДАНЕ НА ROOM SERVICE ПОРЪЧКИТЕ
# =====================================

def get_room_service_orders():
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                rso.id AS order_id,
                hr.room_number,
                rso.created_at,
                rso.order_status,
                rso.total_amount,
                rsoi.id AS order_item_id,
                rsoi.item_id,
                rsoi.item_name,
                rsoi.quantity,
                rsoi.unit_price,
                rsoi.notes,
                rsoi.item_status
            FROM room_service_orders rso
            JOIN hotel_rooms hr
                ON hr.id = rso.room_id
            JOIN room_service_order_items rsoi
                ON rsoi.order_id = rso.id
            WHERE rso.order_status <> 'COMPLETED'
            ORDER BY
                rso.created_at ASC,
                rso.id ASC,
                rsoi.id ASC
            """
        )

        return cur.fetchall()

    finally:
        cur.close()
        conn.close()

# =====================================
# ИСТОРИЯ НА ПРИКЛЮЧЕНИТЕ ПОРЪЧКИ
# =====================================

def get_completed_room_service_orders():
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                rso.id AS order_id,
                hr.room_number,
                rso.created_at,
                rso.order_status,
                rso.total_amount,
                rsoi.id AS order_item_id,
                rsoi.item_id,
                rsoi.item_name,
                rsoi.quantity,
                rsoi.unit_price,
                rsoi.notes,
                rsoi.item_status
            FROM room_service_orders rso
            JOIN hotel_rooms hr
                ON hr.id = rso.room_id
            JOIN room_service_order_items rsoi
                ON rsoi.order_id = rso.id
            WHERE rso.order_status = 'COMPLETED'
            ORDER BY
                rso.completed_at DESC,
                rso.id DESC,
                rsoi.id ASC
            LIMIT 100
            """
        )

        return cur.fetchall()

    finally:
        cur.close()
        conn.close()
        # =====================================
# ПРОМЯНА НА ROOM SERVICE СТАТУС
# =====================================
def update_room_service_order_status(
    order_id,
    new_status
):
    conn = get_connection()
    cur = conn.cursor()

    try:
        normalized_status = str(
            new_status
        ).strip().upper()

        allowed_statuses = (
            "DELIVERING",
            "COMPLETED"
        )

        if normalized_status not in allowed_statuses:
            raise ValueError(
                "Невалиден Room Service статус."
            )

        cur.execute(
            """
            UPDATE room_service_orders
            SET
                order_status = %s,
                updated_at = CURRENT_TIMESTAMP,
                completed_at = CASE
                    WHEN %s = 'COMPLETED'
                    THEN CURRENT_TIMESTAMP
                    ELSE NULL
                END
            WHERE id = %s
              AND ((%s = 'DELIVERING' AND order_status = 'READY')
                OR (%s = 'COMPLETED' AND order_status IN ('READY','DELIVERING')))
            """,
            (
                normalized_status,
                normalized_status,
                order_id,
                normalized_status,
                normalized_status
            )
        )

        if cur.rowcount == 0:
            raise ValueError(
                "Поръчката не е готова за тази стъпка или вече е приключена."
            )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()

# =====================================
# ЗАРЕЖДАНЕ НА ACTIVITIES ЗАЯВКИТЕ
# =====================================

def get_activity_requests():
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                ar.id,
                hr.room_number,
                ar.activity_name,
                ar.guest_message,
                ar.request_status,
                ar.created_at,
                ar.total_amount
            FROM activity_requests ar
            JOIN hotel_rooms hr
                ON hr.id = ar.room_id
            WHERE UPPER(TRIM(ar.request_status)) IN (
                'NEW',
                'CONTACTED',
                'CONFIRMED'
            )
            ORDER BY
                ar.created_at ASC,
                ar.id ASC
            """
        )

        return cur.fetchall()

    finally:
        cur.close()
        conn.close()
# =====================================
# БРОЙ НОВИ ACTIVITIES ЗАЯВКИ
# =====================================

def get_new_activity_notifications():
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                COUNT(*) AS new_request_count,
                ARRAY_AGG(
                    DISTINCT hr.room_number
                    ORDER BY hr.room_number
                ) AS room_numbers
            FROM activity_requests ar
            JOIN hotel_rooms hr
                ON hr.id = ar.room_id
            WHERE ar.request_status = 'NEW'
            """
        )

        result = cur.fetchone()

        new_request_count = int(
            result[0] or 0
        )

        room_numbers = (
            list(result[1])
            if result[1]
            else []
        )

        return (
            new_request_count,
            room_numbers
        )

    finally:
        cur.close()
        conn.close()
# =====================================
# ПРОМЯНА НА СТАТУС НА ACTIVITY ЗАЯВКА
# =====================================
def update_activity_request_status(
    request_id,
    new_status,
    total_amount=None
):
    conn = get_connection()
    cur = conn.cursor()

    try:
        normalized_status = str(
            new_status
        ).strip().upper()

        allowed_statuses = (
            "NEW",
            "CONTACTED",
            "CONFIRMED",
            "COMPLETED",
            "CANCELLED"
        )

        if normalized_status not in allowed_statuses:
            raise ValueError(
                "Невалиден Activity статус."
            )

        if normalized_status in (
            "CONFIRMED",
            "COMPLETED"
        ):
            if total_amount is None:
                raise ValueError(
                    "Въведете цена на Activity услугата."
                )

            normalized_amount = float(
                total_amount
            )

            if normalized_amount <= 0:
                raise ValueError(
                    "Цената трябва да бъде по-голяма от 0."
                )

            cur.execute(
                """
                UPDATE activity_requests
                SET
                    request_status = %s,
                    total_amount = %s,
                    updated_at = CURRENT_TIMESTAMP,
                    completed_at = CASE
                        WHEN %s = 'COMPLETED'
                        THEN CURRENT_TIMESTAMP
                        ELSE NULL
                    END
                WHERE id = %s
                """,
                (
                    normalized_status,
                    normalized_amount,
                    normalized_status,
                    request_id
                )
            )

        elif normalized_status == "CANCELLED":
            cur.execute(
                """
                UPDATE activity_requests
                SET
                    request_status = 'CANCELLED',
                    updated_at = CURRENT_TIMESTAMP,
                    completed_at = CURRENT_TIMESTAMP
                WHERE id = %s
                """,
                (request_id,)
            )

            cur.execute(
                """
                UPDATE room_charges
                SET
                    charge_status = 'CANCELLED',
                    updated_at = CURRENT_TIMESTAMP
                WHERE source_key = %s
                  AND charge_status = 'OPEN'
                """,
                (
                    f"ACTIVITY:{request_id}",
                )
            )

        else:
            cur.execute(
                """
                UPDATE activity_requests
                SET
                    request_status = %s,
                    updated_at = CURRENT_TIMESTAMP,
                    completed_at = NULL
                WHERE id = %s
                """,
                (
                    normalized_status,
                    request_id
                )
            )

            cur.execute(
                """
                UPDATE room_charges
                SET
                    charge_status = 'CANCELLED',
                    updated_at = CURRENT_TIMESTAMP
                WHERE source_key = %s
                  AND charge_status = 'OPEN'
                """,
                (
                    f"ACTIVITY:{request_id}",
                )
            )    

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()


# =====================================
# БРОЙ НОВИ ROOM SERVICE ПОРЪЧКИ
# =====================================

def get_new_room_service_notifications():

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute(
            """
            SELECT COUNT(*)
            FROM room_service_orders
            WHERE UPPER(TRIM(order_status)) IN ('NEW', 'READY')
            """
        )

        return cur.fetchone()[0]

    finally:
        cur.close()
        conn.close()
        # =====================================
# ОБСЛУЖВАЩ ПЕРСОНАЛ - ЗАЯВКИ
# =====================================
def get_service_requests():

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                sr.id,
                hr.room_number,
                sr.department,
                sr.category,
                sr.request_type,
                sr.guest_message,
                sr.priority,
                sr.request_status,
                sr.created_at
            FROM service_requests sr
            JOIN hotel_rooms hr
                ON hr.id = sr.room_id
            WHERE sr.request_status <> 'COMPLETED'
            ORDER BY sr.created_at ASC
            """
        )

        return cur.fetchall()

    finally:
        cur.close()
        conn.close()
# =====================================
# БРОЙ НОВИ СЕРВИЗНИ ЗАЯВКИ
# =====================================
def get_new_service_request_count():

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM service_requests
            WHERE request_status = 'NEW'
            """
        )

        return int(
            cur.fetchone()[0] or 0
        )

    finally:
        cur.close()
        conn.close()
        
# =====================================
# ЗАРЕЖДАНЕ НА АКТИВНИ SPA ЗАЯВКИ
# =====================================

def get_spa_requests():
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                sr.id,
                hr.room_number,
                sr.service_name,
                sr.guest_message,
                sr.request_status,
                sr.created_at,
                sr.reservation_date,
                sr.reservation_time,
                sr.duration_minutes,
                sr.total_amount
            FROM spa_requests sr
            JOIN hotel_rooms hr
                ON hr.id = sr.room_id
            WHERE UPPER(TRIM(sr.request_status)) IN (
                'NEW',
                'CONTACTED',
                'CONFIRMED'
            )
            ORDER BY
                sr.reservation_date ASC NULLS LAST,
                sr.reservation_time ASC NULLS LAST,
                sr.created_at ASC,
                sr.id ASC
            """
        )

        return cur.fetchall()

    finally:
        cur.close()
        conn.close()
# =====================================
# SPA АРХИВ
# =====================================

def get_archived_spa_requests():
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                sr.id,
                hr.room_number,
                sr.service_name,
                sr.guest_message,
                sr.request_status,
                sr.created_at,
                sr.reservation_date,
                sr.reservation_time,
                sr.duration_minutes,
                sr.completed_at
            FROM spa_requests sr
            JOIN hotel_rooms hr
                ON hr.id = sr.room_id
            WHERE UPPER(TRIM(sr.request_status)) IN (
                'COMPLETED',
                'CANCELLED'
            )
            ORDER BY
                COALESCE(
                    sr.completed_at,
                    sr.updated_at,
                    sr.created_at
                ) DESC,
                sr.id DESC
            LIMIT 200
            """
        )

        return cur.fetchall()

    finally:
        cur.close()
        conn.close()
        # =====================================
# ПОТВЪРДЕНИ SPA РЕЗЕРВАЦИИ ЗА ДАТА
# =====================================

def get_confirmed_spa_reservations(
    selected_date
):
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                sr.id,
                hr.room_number,
                sr.service_name,
                sr.reservation_date,
                sr.reservation_time,
                sr.duration_minutes,
                sr.request_status
            FROM spa_requests sr
            JOIN hotel_rooms hr
                ON hr.id = sr.room_id
            WHERE sr.reservation_date = %s
              AND UPPER(TRIM(sr.request_status)) = 'CONFIRMED'
            ORDER BY
                sr.reservation_time ASC,
                sr.id ASC
            """,
            (selected_date,)
        )

        return cur.fetchall()

    finally:
        cur.close()
        conn.close()

# =====================================
# БРОЙ НОВИ SPA ЗАЯВКИ
# =====================================

def get_new_spa_request_count():
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM spa_requests
            WHERE UPPER(TRIM(request_status)) = 'NEW'
            """
        )

        result = cur.fetchone()

        return int(
            result[0] or 0
        )

    finally:
        cur.close()
        conn.close()


# =====================================
# ПРОМЯНА НА SPA СТАТУС И РЕЗЕРВАЦИЯ
# =====================================
def update_spa_request_status(
    request_id,
    new_status,
    reservation_date=None,
    reservation_time=None,
    duration_minutes=60,
    total_amount=None
):
    conn = get_connection()
    cur = conn.cursor()

    try:
        normalized_status = str(
            new_status
        ).strip().upper()

        if normalized_status == "CONFIRMED":

            if reservation_date is None:
                raise ValueError(
                    "Изберете дата за резервацията."
                )

            if reservation_time is None:
                raise ValueError(
                    "Изберете час за резервацията."
                )

            if total_amount is None:
                raise ValueError(
                    "Въведете цена на SPA услугата."
                )

            normalized_amount = float(
                total_amount
            )

            if normalized_amount <= 0:
                raise ValueError(
                    "Цената трябва да бъде по-голяма от 0."
                )

            cur.execute(
                """
                SELECT id
                FROM spa_requests
                WHERE reservation_date = %s
                  AND reservation_time = %s
                  AND UPPER(TRIM(request_status)) = 'CONFIRMED'
                  AND id <> %s
                LIMIT 1
                """,
                (
                    reservation_date,
                    reservation_time,
                    request_id
                )
            )

            conflicting_request = cur.fetchone()

            if conflicting_request is not None:
                raise ValueError(
                    "Избраният SPA час вече е резервиран."
                )

            cur.execute(
                """
                UPDATE spa_requests
                SET
                    request_status = 'CONFIRMED',
                    reservation_date = %s,
                    reservation_time = %s,
                    duration_minutes = %s,
                    total_amount = %s,
                    updated_at = CURRENT_TIMESTAMP,
                    completed_at = NULL
                WHERE id = %s
                """,
                (
                    reservation_date,
                    reservation_time,
                    int(duration_minutes),
                    normalized_amount,
                    request_id
                )
            )

        elif normalized_status == "COMPLETED":

            if total_amount is None:
                raise ValueError(
                    "Въведете цена на SPA услугата."
                )

            normalized_amount = float(
                total_amount
            )

            if normalized_amount <= 0:
                raise ValueError(
                    "Цената трябва да бъде по-голяма от 0."
                )

            cur.execute(
                """
                UPDATE spa_requests
                SET
                    request_status = 'COMPLETED',
                    total_amount = %s,
                    updated_at = CURRENT_TIMESTAMP,
                    completed_at = CURRENT_TIMESTAMP
                WHERE id = %s
                """,
                (
                    normalized_amount,
                    request_id
                )
            )

        elif normalized_status == "CANCELLED":

            cur.execute(
                """
                UPDATE spa_requests
                SET
                    request_status = 'CANCELLED',
                    updated_at = CURRENT_TIMESTAMP,
                    completed_at = CURRENT_TIMESTAMP
                WHERE id = %s
                """,
                (request_id,)
            )

            cur.execute(
                """
                UPDATE room_charges
                SET
                    charge_status = 'CANCELLED',
                    updated_at = CURRENT_TIMESTAMP
                WHERE source_key = %s
                  AND charge_status = 'OPEN'
                """,
                (
                    f"SPA:{request_id}",
                )
            )

        else:
            cur.execute(
                """
                UPDATE spa_requests
                SET
                    request_status = %s,
                    updated_at = CURRENT_TIMESTAMP,
                    completed_at = NULL
                WHERE id = %s
                """,
                (
                    normalized_status,
                    request_id
                )
            )

            cur.execute(
                """
                UPDATE room_charges
                SET
                    charge_status = 'CANCELLED',
                    updated_at = CURRENT_TIMESTAMP
                WHERE source_key = %s
                  AND charge_status = 'OPEN'
                """,
                (
                    f"SPA:{request_id}",
                )
            )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()
# =====================================
# ОТВОРЕНИ ФИНАНСОВИ ПОЗИЦИИ ПО СТАИ
# =====================================
def get_open_room_charges():

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                rc.id AS charge_id,
                rc.room_id,
                hr.room_number,
                rc.source_type,
                rc.source_id,
                rc.source_item_id,
                rc.description,
                rc.quantity,
                rc.unit_price,
                rc.total_amount,
                rc.created_at
            FROM room_charges rc
            JOIN hotel_rooms hr
                ON hr.id = rc.room_id
            WHERE rc.charge_status = 'OPEN'
            ORDER BY
                hr.room_number ASC,
                rc.created_at ASC,
                rc.id ASC
            """
        )

        return cur.fetchall()

    finally:
        cur.close()
        conn.close()


# =====================================
# ГРУПИРАНЕ НА СМЕТКИТЕ ПО СТАИ
# =====================================
def build_open_room_bills(rows):

    room_bills = {}

    for row in rows:

        charge_id = row[0]
        room_id = row[1]
        room_number = row[2]
        source_type = row[3]
        source_id = row[4]
        source_item_id = row[5]
        description = row[6]
        quantity = int(row[7] or 1)
        unit_price = float(row[8] or 0)
        total_amount = float(row[9] or 0)
        created_at = row[10]

        if room_id not in room_bills:
            room_bills[room_id] = {
                "room_id": room_id,
                "room_number": room_number,
                "first_charge_at": created_at,
                "items": [],
                "grand_total": 0.0
            }

        room_bill = room_bills[room_id]

        room_bill["items"].append(
            {
                "charge_id": charge_id,
                "source_type": source_type,
                "source_id": source_id,
                "source_item_id": source_item_id,
                "description": description,
                "quantity": quantity,
                "unit_price": unit_price,
                "total_amount": total_amount,
                "created_at": created_at
            }
        )

        room_bill["grand_total"] += total_amount

        if (
            created_at
            and (
                room_bill["first_charge_at"] is None
                or created_at
                < room_bill["first_charge_at"]
            )
        ):
            room_bill["first_charge_at"] = created_at

    return room_bills


# =====================================
# ФИНАЛИЗИРАНЕ НА СМЕТКАТА НА СТАЯТА
# =====================================
def complete_room_bill(room_id):
    """Post the entire active stay and close it in one transaction."""
    checkout_group_id = str(uuid.uuid4())
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('SELECT id FROM hotel_stays WHERE room_id=%s AND ended_at IS NULL FOR UPDATE',(room_id,))
        stay=cur.fetchone()
        if not stay:raise ValueError('Няма активен престой за стаята.')
        sid=stay[0]
        cur.execute("""SELECT COUNT(*) FROM room_service_orders WHERE stay_id=%s
            AND order_status NOT IN ('COMPLETED','CANCELLED')""",(sid,))
        if cur.fetchone()[0]:raise ValueError('Има активни Room Service поръчки.')
        cur.execute("""SELECT COUNT(*) FROM spa_appointments WHERE room_id=%s
            AND status IN ('NEW','CONFIRMED')""",(room_id,))
        if cur.fetchone()[0]:raise ValueError('Има неприключени SPA резервации.')
        cur.execute("""SELECT COUNT(*) FROM spa_requests WHERE room_id=%s
            AND request_status NOT IN ('COMPLETED','CANCELLED')""",(room_id,))
        if cur.fetchone()[0]:raise ValueError('Има неприключени SPA заявки.')
        # Include legacy unassigned charges only when no prior stay is recorded for this room.
        cur.execute("""SELECT COUNT(*) FROM room_charges WHERE room_id=%s
            AND charge_status='OPEN' AND stay_id IS DISTINCT FROM %s""",(room_id,sid))
        if cur.fetchone()[0]:raise ValueError('Има начисления без връзка с текущия престой. Нужна е ръчна проверка.')
        cur.execute("""UPDATE room_charges SET charge_status='POSTED',checkout_group_id=%s,
            posted_at=now(),updated_at=now() WHERE room_id=%s AND stay_id=%s AND charge_status='OPEN'""",
            (checkout_group_id,room_id,sid))
        cur.execute('UPDATE hotel_stays SET ended_at=now() WHERE id=%s',(sid,))
        # Find depleted stock from the new per-stay minibar catalog.
        cur.execute("""SELECT product_id, GREATEST(p.default_qty-stock.quantity,0)
            FROM hotel_minibar_room_stock stock JOIN hotel_minibar_products p ON p.id=stock.product_id
            WHERE stock.stay_id=%s AND stock.quantity<p.default_qty""",(sid,))
        missing=cur.fetchall()
        for pid,qty in missing:
            cur.execute("""INSERT INTO hotel_minibar_turnover_items(stay_id,product_id,missing_qty)
                VALUES(%s,%s,%s) ON CONFLICT(stay_id,product_id)
                DO UPDATE SET missing_qty=EXCLUDED.missing_qty""",(sid,pid,qty))
        state='AWAITING_RESTOCK' if missing else 'READY'
        cur.execute("""INSERT INTO hotel_room_turnover(room_id,state) VALUES(%s,%s)
            ON CONFLICT(room_id) DO UPDATE SET state=EXCLUDED.state,updated_at=now()""",(room_id,state))
        cur.execute('SELECT room_number FROM hotel_rooms WHERE id=%s',(room_id,))
        room=cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM hotel_minibar_requests WHERE stay_id=%s AND status='CONFIRMED'",(sid,))
        used_minibar=cur.fetchone()[0]
        if used_minibar:
            cur.execute("""INSERT INTO hotel_staff_notifications(target_panel,room_id,stay_id,event_key,message)
              VALUES('ADMIN',%s,%s,%s,%s) ON CONFLICT(event_key) DO NOTHING""",
              (room_id,sid,f'MINIBAR_USED:{sid}',f'Стая {room}: използван минибар ({used_minibar} заявки). Провери наличността.'))
        if missing:
            cur.execute("""INSERT INTO hotel_staff_notifications(target_panel,room_id,stay_id,event_key,message)
              VALUES('ADMIN',%s,%s,%s,%s) ON CONFLICT(event_key) DO NOTHING""",
              (room_id,sid,f'MINIBAR_CHECKOUT:{sid}',f'Стая {room}: използван минибар, необходимо е дозареждане.'))
        for target in ('RECEPTION','CASA_BALA'):
            cur.execute("""INSERT INTO hotel_staff_notifications(target_panel,room_id,stay_id,event_key,message)
              VALUES(%s,%s,%s,%s,%s) ON CONFLICT(event_key) DO NOTHING""",
              (target,room_id,sid,f'CHECKOUT:{target}:{sid}',f'Стая {room}: престоят е финализиран.'))
        conn.commit();return checkout_group_id
    except Exception:
        conn.rollback();raise
    finally:cur.close();conn.close()

# =====================================
# ROOM SERVICE КЪМ СМЕТКИТЕ ПО СТАИ
# САМО СЛЕД COMPLETED
# =====================================
def sync_room_service_charges():

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            INSERT INTO room_charges (
                room_id,
                stay_id,
                complimentary,
                source_type,
                source_id,
                source_item_id,
                source_key,
                description,
                quantity,
                unit_price,
                total_amount,
                charge_status,
                created_at,
                updated_at
            )
            SELECT
                rso.room_id,
                rso.stay_id,
                (rso.complimentary OR rsoi.complimentary),
                'ROOM_SERVICE',
                rso.id,
                rsoi.id,
                'ROOM_SERVICE_ITEM:' || rsoi.id::text,
                CASE WHEN rso.complimentary OR rsoi.complimentary THEN '🎁 КОМПЛИМЕНТ · ' || rsoi.item_name ELSE rsoi.item_name END,
                COALESCE(rsoi.quantity, 1),
                COALESCE(rsoi.unit_price, 0),
                CASE WHEN rso.complimentary OR rsoi.complimentary THEN 0 ELSE
                    COALESCE(rsoi.quantity, 1) * COALESCE(rsoi.unit_price, 0) END,
                'OPEN',
                COALESCE(
                    rso.completed_at,
                    rso.created_at,
                    CURRENT_TIMESTAMP
                ),
                CURRENT_TIMESTAMP
            FROM room_service_orders rso
            JOIN room_service_order_items rsoi
                ON rsoi.order_id = rso.id
            WHERE UPPER(
                TRIM(
                    COALESCE(
                        rso.order_status,
                        ''
                    )
                )
            ) = 'COMPLETED'
            ON CONFLICT (source_key)
            DO UPDATE SET
                description = EXCLUDED.description,
                complimentary = EXCLUDED.complimentary,
                quantity = EXCLUDED.quantity,
                unit_price = EXCLUDED.unit_price,
                total_amount = EXCLUDED.total_amount,
                updated_at = CURRENT_TIMESTAMP
                WHERE room_charges.charge_status = 'OPEN'
                """
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()
# =====================================
# SPA КЪМ СМЕТКИТЕ ПО СТАИ
# САМО СЛЕД CONFIRMED ИЛИ COMPLETED
# =====================================
def sync_spa_charges():
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            INSERT INTO room_charges (
                room_id,
                source_type,
                source_id,
                source_item_id,
                source_key,
                description,
                quantity,
                unit_price,
                total_amount,
                charge_status,
                created_at,
                updated_at
            )
            SELECT
                sr.room_id,
                'SPA',
                sr.id,
                NULL,
                'SPA:' || sr.id::text,
                sr.service_name,
                1,
                COALESCE(sr.total_amount, 0),
                COALESCE(sr.total_amount, 0),
                'OPEN',
                COALESCE(
                    sr.created_at,
                    CURRENT_TIMESTAMP
                ),
                CURRENT_TIMESTAMP
            FROM spa_requests sr
            WHERE UPPER(
                TRIM(
                    COALESCE(
                        sr.request_status,
                        ''
                    )
                )
            ) = 'COMPLETED'
              AND COALESCE(
                    sr.total_amount,
                    0
                  ) > 0
            ON CONFLICT (source_key)
            DO UPDATE SET
                description = EXCLUDED.description,
                unit_price = EXCLUDED.unit_price,
                total_amount = EXCLUDED.total_amount,
                charge_status = 'OPEN',
                updated_at = CURRENT_TIMESTAMP
            WHERE room_charges.charge_status IN (
                'OPEN',
                'CANCELLED'
            )
            """
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()


# =====================================
# ACTIVITIES КЪМ СМЕТКИТЕ ПО СТАИ
# САМО СЛЕД CONFIRMED ИЛИ COMPLETED
# =====================================
def sync_activity_charges():
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            INSERT INTO room_charges (
                room_id,
                source_type,
                source_id,
                source_item_id,
                source_key,
                description,
                quantity,
                unit_price,
                total_amount,
                charge_status,
                created_at,
                updated_at
            )
            SELECT
                ar.room_id,
                'ACTIVITY',
                ar.id,
                NULL,
                'ACTIVITY:' || ar.id::text,
                ar.activity_name,
                1,
                COALESCE(ar.total_amount, 0),
                COALESCE(ar.total_amount, 0),
                'OPEN',
                COALESCE(
                    ar.created_at,
                    CURRENT_TIMESTAMP
                ),
                CURRENT_TIMESTAMP
            FROM activity_requests ar
            WHERE UPPER(
                TRIM(
                    COALESCE(
                        ar.request_status,
                        ''
                    )
                )
            ) IN (
                'CONFIRMED',
                'COMPLETED'
            )
              AND COALESCE(
                    ar.total_amount,
                    0
                  ) > 0
            ON CONFLICT (source_key)
            DO UPDATE SET
                description = EXCLUDED.description,
                unit_price = EXCLUDED.unit_price,
                total_amount = EXCLUDED.total_amount,
                charge_status = 'OPEN',
                updated_at = CURRENT_TIMESTAMP
            WHERE room_charges.charge_status IN (
                'OPEN',
                'CANCELLED'
            )
            """
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()

# =====================================
# АВТОМАТИЧНО ОБНОВЯВАНЕ НА РЕЦЕПЦИЯТА
# =====================================


# =====================================
# HAYASHI ROOM / STAY MANAGEMENT
# =====================================
from datetime import date, timedelta
from guest_stays import active_stay

COMPLIMENT_LABELS = {'FITNESS':'🏋️ Фитнес комплимент',
                     'SPA':'💆 СПА зона комплимент', 'RELAX':'🧘 Релакс зона', 'BREAKFAST':'🍳 Закуска комплимент', 'DINNER':'🍽️ Вечеря комплимент'}
MINIBAR_LABELS = {'CHOCOLATE':'🍫 Шоколад','BEER':'🍺 Бира','ALMONDS':'🥜 Бадеми'}

def room_management_panel():
    st.subheader('🏨 Настаняване · управление на стая')
    rooms_conn = get_connection(); rooms_cur = rooms_conn.cursor()
    try:
        rooms_cur.execute('SELECT room_number FROM hotel_rooms WHERE is_active=TRUE ORDER BY room_number')
        rooms = [r[0] for r in rooms_cur.fetchall()]
    finally:
        rooms_cur.close();rooms_conn.close()
    if not rooms:
        st.warning('Няма активни стаи.')
        return
    room_col, action_col = st.columns([3,2])
    room = room_col.selectbox('🛏️ Стая',rooms,key='stay_manage_room')
    if not action_col.button('⚙️ Управление на стая',use_container_width=True):
        if st.session_state.get('managed_room') != room:
            st.info('Избери стая и натисни „Управление на стая“.')
            return
    st.session_state.managed_room = room
    stay=active_stay(room)
    if not stay:
        st.warning('Няма активно настаняване. Нова стая се активира след приключване на предишния престой.')
        if st.button('➕ Нов престой за стаята',type='primary'):
            conn=get_connection();cur=conn.cursor()
            try:
                cur.execute("SELECT state FROM hotel_room_turnover WHERE room_id=%s FOR UPDATE",(get_room_id(room),))
                state=cur.fetchone()
                if state and state[0]!='READY':raise ValueError('Стаята чака дозареждане на минибара.')
                cur.execute('INSERT INTO hotel_stays(room_id) VALUES (%s) RETURNING id',(get_room_id(room),))
                new_id=cur.fetchone()[0]
                cur.execute("INSERT INTO minibar_inventory(stay_id,item_code) VALUES (%s,'CHOCOLATE'),(%s,'BEER'),(%s,'ALMONDS')",(new_id,)*3)
                conn.commit();st.rerun(scope='fragment')
            except Exception as e:conn.rollback();st.error(str(e))
            finally:cur.close();conn.close()
        return
    stay_id=stay[0]
    st.success(f'Активен престой №{stay_id} · стая {room}')
    with st.container(border=True):
        st.markdown('### 🎁 Комплименти по дни')
        start_day=st.date_input('От дата',date.today(),key=f'comp_from_{room}')
        end_day=st.date_input('До дата',date.today(),key=f'comp_to_{room}')
        if (end_day-start_day).days>90 or end_day<start_day:
            st.error('Избери валиден период до 90 дни.')
        else:
            for service,label in COMPLIMENT_LABELS.items():
                enabled=st.checkbox(label,key=f'comp_{service}_{room}')
                if enabled and st.button(f'💾 Добави дни · {label}',key=f'save_{service}_{room}'):
                    conn=get_connection();cur=conn.cursor()
                    try:
                        for offset in range((end_day-start_day).days+1):
                            cur.execute("""INSERT INTO stay_compliments(stay_id,service,service_date)
                               VALUES(%s,%s,%s) ON CONFLICT DO NOTHING""",
                               (stay_id,service,start_day+timedelta(days=offset)))
                        conn.commit();st.success('Дните са записани.');st.rerun(scope='fragment')
                    except Exception as e:conn.rollback();st.error(str(e))
                    finally:cur.close();conn.close()
        conn=get_connection();cur=conn.cursor()
        try:
            cur.execute('SELECT service,service_date FROM stay_compliments WHERE stay_id=%s ORDER BY service_date',(stay_id,))
            for service,day in cur.fetchall():
                a,b=st.columns([5,1]);a.write(f'{COMPLIMENT_LABELS[service]} · {day:%d.%m.%Y}')
                if b.button('❌',key=f'del_{service}_{day}_{stay_id}'):
                    cur.execute('DELETE FROM stay_compliments WHERE stay_id=%s AND service=%s AND service_date=%s',(stay_id,service,day))
                    conn.commit();st.rerun(scope='fragment')
        finally:cur.close();conn.close()
    with st.container(border=True):
        st.markdown('### 🍽️ Room Service комплимент')
        conn=get_connection();cur=conn.cursor()
        try:
            cur.execute('SELECT is_complimentary FROM stay_room_service_policy WHERE stay_id=%s',(stay_id,))
            old=cur.fetchone();enabled=st.checkbox('Безплатен Room Service за текущия престой',value=bool(old and old[0]),key=f'rs_comp_{room}')
            if st.button('💾 Запази Room Service комплимент'):
                cur.execute("""INSERT INTO stay_room_service_policy(stay_id,is_complimentary)
                    VALUES(%s,%s) ON CONFLICT(stay_id) DO UPDATE SET is_complimentary=EXCLUDED.is_complimentary""",(stay_id,enabled))
                conn.commit();st.success('Записано. Новите поръчки ще бъдат маркирани според настройката.')
        except Exception as e:conn.rollback();st.error(str(e))
        finally:cur.close();conn.close()
    st.caption('Престоят се освобождава автоматично след финализиране на цялата сметка. При липсващ минибар стаята чака дозареждане от Admin.')

def get_room_id(number):
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('SELECT id FROM hotel_rooms WHERE room_number=%s::text',(str(number),))
        return cur.fetchone()[0]
    finally:cur.close();conn.close()

def sync_minibar_charges():
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute("""INSERT INTO room_charges(room_id,stay_id,source_type,source_id,source_key,
          description,quantity,unit_price,total_amount,charge_status)
          SELECT s.room_id,s.id,'MINIBAR',s.id,'MINIBAR:'||s.id::text||':'||i.item_code,
                 i.item_code,i.consumed_qty,i.unit_price,i.consumed_qty*i.unit_price,'OPEN'
          FROM minibar_inventory i JOIN hotel_stays s ON s.id=i.stay_id
          WHERE s.ended_at IS NULL AND i.consumed_qty>0
          ON CONFLICT(source_key) DO UPDATE SET quantity=EXCLUDED.quantity,
          unit_price=EXCLUDED.unit_price,total_amount=EXCLUDED.total_amount
          WHERE room_charges.charge_status='OPEN'""")
        conn.commit()
    except Exception:conn.rollback();raise
    finally:cur.close();conn.close()

@st.fragment(run_every="30s")
def reception_live_dashboard():
    from hotel_alerts import bell
    bell('RECEPTION')

    # =====================================
    # МЯСТО ЗА КАМБАНКАТА
    # =====================================

    bell_space, bell_col = st.columns(
        [7, 1],
        vertical_alignment="center"
    )

    with bell_col:
        notification_bell_placeholder = st.empty()

    # =====================================
    # ЗАРЕЖДАНЕ НА ИЗВЕСТИЯТА
    # =====================================

    try:
        (
            new_activity_count,
            new_activity_rooms
        ) = get_new_activity_notifications()

    except Exception:
        new_activity_count = 0
        new_activity_rooms = []

    try:
        new_room_service_count = int(
            get_new_room_service_notifications() or 0
        )

    except Exception:
        new_room_service_count = 0

    try:
        new_spa_count = int(
            get_new_spa_request_count() or 0
        )

    except Exception:
        new_spa_count = 0

    try:
        new_service_count = int(
            get_new_service_request_count() or 0
        )

    except Exception:
        new_service_count = 0

    # =====================================
    # ОБЩ БРОЙ НОВИ ИЗВЕСТИЯ
    # =====================================

    total_new_notifications = (
        new_room_service_count
        + int(new_activity_count or 0)
        + new_spa_count
        + new_service_count
    )

    # =====================================
    # АНИМИРАНА КАМБАНКА С БРОЙ
    # =====================================

    if total_new_notifications > 0:
        notification_bell_placeholder.markdown(
            f"""
            <div class="notification-bell-wrapper">
                <div class="notification-bell">
                    🔔
                    <span class="notification-count">
                        {total_new_notifications}
                    </span>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    else:
        notification_bell_placeholder.empty()

    # =====================================
    # ПОСТОЯННИ ВЪТРЕШНИ ИМЕНА НА ИЗГЛЕДИТЕ
    # =====================================
    
    ACTIVE_VIEW = "ROOM_SERVICE"
    ACTIVITIES_VIEW = "ACTIVITIES"
    SPA_VIEW = "SPA"
    SERVICE_VIEW = "SERVICE"
    ROOM_BILLS_VIEW = "ROOM_BILLS"
    COMPLETED_VIEW = "COMPLETED"
    
    
    view_options = [
        ACTIVITIES_VIEW,
        ACTIVE_VIEW,
        SERVICE_VIEW,
        ROOM_BILLS_VIEW,
        COMPLETED_VIEW
    ]
    
    
    view_labels = {
        ACTIVE_VIEW: (
            f"🍽️ Room Service ({new_room_service_count})"
        ),
        ACTIVITIES_VIEW: (
            "🏨 Настаняване"
        ),
        SPA_VIEW: (
            f"💆 SPA ({new_spa_count})"
        ),
        SERVICE_VIEW: (
            f"🔧 Обслужване ({new_service_count})"
        ),
        ROOM_BILLS_VIEW: "🧾 Сметки по стаи",
        COMPLETED_VIEW: "📜 Приключени"
    }
    
    
    if "reception_view_mode" not in st.session_state:
        st.session_state.reception_view_mode = ACTIVE_VIEW
    
    
    if st.session_state.reception_view_mode not in view_options:
        st.session_state.reception_view_mode = ACTIVE_VIEW
    
    
    # Основни navigation бутони вместо radio selector.
    nav_columns = st.columns(len(view_options))
    for nav_column, option in zip(nav_columns, view_options):
        with nav_column:
            button_type = (
                "primary"
                if st.session_state.reception_view_mode == option
                else "secondary"
            )
            if st.button(
                view_labels[option],
                key=f"reception_nav_{option}",
                type=button_type,
                use_container_width=True
            ):
                st.session_state.reception_view_mode = option
                st.rerun(scope="fragment")

    view_mode = st.session_state.reception_view_mode
    # =====================================
    # ACTIVITIES ИЗГЛЕД
    # =====================================
    if view_mode == ACTIVITIES_VIEW:
        room_management_panel()
        return

    # =====================================
    # ОБСЛУЖВАНЕ
    # =====================================
    if view_mode == SERVICE_VIEW:
    
        try:
            service_rows = get_service_requests()
    
        except Exception as error:
            st.error(
                "Заявките към обслужващия персонал "
                "не могат да бъдат заредени.\n\n"
                f"Причина: {error}"
            )
            return
    
        st.markdown(
            """
            <div style="
                color:#D4AF37;
                font-size:28px;
                font-weight:900;
                margin-bottom:15px;
            ">
                🔧 ЗАЯВКИ КЪМ ОБСЛУЖВАЩ ПЕРСОНАЛ
            </div>
            """,
            unsafe_allow_html=True
        )
    
        if not service_rows:
            st.success(
                "Няма активни заявки."
            )
    
        else:
            for row in service_rows:
    
                request_id = row[0]
                room_number = row[1]
                department = row[2]
                category = row[3]
                request_type = row[4]
                guest_message = row[5]
                priority = row[6]
                request_status = row[7]
                created_at = row[8]
    
                with st.container(border=True):
    
                    st.subheader(
                        f"Заявка #{request_id}"
                    )
    
                    st.markdown(
                        f"### 🏨 Стая №{room_number}"
                    )
    
                    st.write(
                        f"**Тип:** {request_type}"
                    )
    
                    st.write(
                        f"**Статус:** {request_status}"
                    )
    
                    st.write(
                        f"**Приоритет:** {priority}"
                    )
    
                    if department == "MAINTENANCE":
                        st.info(
                            "🛠️ Технически проблем"
                        )
    
                    elif department == "HOUSEKEEPING":
                        st.info(
                            "🧹 Камериерска заявка"
                        )
    
                    if guest_message:
                        st.markdown(
                            "#### Коментар"
                        )
    
                        st.info(
                            guest_message
                        )
    
                    if created_at:
                        st.caption(
                            "Получена: "
                            f"{created_at.strftime('%d.%m.%Y %H:%M')}"
                        )
    
        # Footer само за изглед Обслужване.
        st.divider()
    
        st.caption(
            "Powered by HMITSEVAPPS"
        )
    
        # Спира изпълнението преди Room Service секцията.
        return
    
    
    # =====================================
    # SPA ИЗГЛЕД
    # =====================================
    
    if view_mode == SPA_VIEW:
        with st.expander('📅 SPA календар · масажи',expanded=True):
            day=st.date_input('Ден за SPA',key='reception_spa_calendar_day')
            conn=get_connection();cur=conn.cursor()
            try:
                cur.execute("""SELECT r.room_number,c.name,a.start_time,a.end_time,
                  a.status,a.price_snapshot FROM spa_appointments a
                  JOIN hotel_rooms r ON r.id=a.room_id
                  JOIN spa_service_catalog c ON c.id=a.service_id
                  WHERE a.appointment_date=%s ORDER BY a.start_time""",(day,))
                appointments=cur.fetchall()
                if not appointments:st.info('Няма масажи за тази дата.')
                for room,name,start,end,status,price in appointments:
                    st.write(f'🕒 {start:%H:%M}–{end:%H:%M} · Стая {room} · {name} · {status} · € {price:.2f}')
            except Exception as error:st.error(f'SPA календарът не е достъпен: {error}')
            finally:cur.close();conn.close()
        with st.expander('🧘 Релакс зона · заявки',expanded=True):
            conn=get_connection();cur=conn.cursor()
            try:
                cur.execute("""SELECT r.room_number,d.visit_date,d.status
                    FROM relax_day_reservations d JOIN hotel_rooms r ON r.id=d.room_id
                    ORDER BY d.visit_date DESC LIMIT 100""")
                rows=cur.fetchall()
                if not rows:st.info('Няма заявки за релакс зона.')
                for room,visit,status in rows:st.write(f'Стая {room} · {visit:%d.%m.%Y} · {status}')
            except Exception as error:st.error(f'Релакс заявките не са достъпни: {error}')
            finally:cur.close();conn.close()
    if view_mode == SPA_VIEW:
        st.subheader("💆 SPA и Фитнес · статус от специализирания панел")
        st.caption("Само визуализация. Резервации, цени и приключване се управляват от Спа и Фитнес.")
        try:
            conn = get_connection()
            cur = conn.cursor()
            try:
                cur.execute("""SELECT s.id, r.room_number, s.service_name, s.request_status,
                         s.created_at, s.reservation_date, s.reservation_time,
                         s.total_amount FROM spa_requests s
                         JOIN hotel_rooms r ON r.id=s.room_id
                         WHERE s.request_status NOT IN ('COMPLETED','CANCELLED')
                         ORDER BY s.created_at DESC""")
                spa_rows = cur.fetchall()
            finally:
                cur.close()
                conn.close()
        except Exception as error:
            st.error(f"SPA статусите не могат да се заредят: {error}")
            return
        if not spa_rows:
            st.info("Няма активни SPA/Фитнес заявки.")
        for row in spa_rows:
            with st.container(border=True):
                st.markdown(f"### 🛎️ Стая {row[1]} · {row[2]}")
                st.write(f"Заявка #{row[0]} · **{row[3]}** · € {float(row[7] or 0):.2f}")
                st.caption(f"Създадена: {row[4]} · Резервация: {row[5] or '—'} {row[6] or ''}")
        return

    # =====================================
    # СМЕТКИ ПО СТАИ
    # =====================================
    if view_mode == ROOM_BILLS_VIEW:
    
        st.markdown(
            """
            <div style="
                color:#D4AF37;
                font-size:28px;
                font-weight:900;
                margin-bottom:15px;
            ">
                🧾 ОБЩИ СМЕТКИ ПО СТАИ
            </div>
            """,
            unsafe_allow_html=True
        )
    
        try:
            # Room Service се начислява само при COMPLETED.
            # SPA и Activities се начисляват само при
            # CONFIRMED или COMPLETED и цена над 0.
            sync_room_service_charges()
            sync_spa_charges()
            sync_activity_charges()
            # New minibar requests create room_charges atomically at guest confirmation.
    
            open_charge_rows = get_open_room_charges()
    
            room_bills = build_open_room_bills(
                open_charge_rows
            )
    
        except Exception as error:
            st.error(
                "Сметките по стаи не могат да бъдат "
                "заредени.\n\n"
                f"Причина: {error}"
            )
            return
    
        if not room_bills:
            st.success(
                "Няма отворени сметки по стаи."
            )
        else:
            total_open_value = sum(
                room_bill["grand_total"]
                for room_bill in room_bills.values()
            )
    
            metric_col1, metric_col2 = st.columns(2)
    
            with metric_col1:
                st.metric(
                    "Стаи с отворена сметка",
                    len(room_bills)
                )
    
            with metric_col2:
                st.metric(
                    "Обща стойност",
                    f"€ {total_open_value:.2f}"
                )
    
            st.caption(
                "Тук се събират всички платими услуги "
                "и поръчки, натрупани по стаи."
            )
    
            st.divider()
    
            for room_id, room_bill in room_bills.items():
    
                room_number = room_bill["room_number"]
                items = room_bill["items"]
                grand_total = room_bill["grand_total"]
                first_charge_at = room_bill["first_charge_at"]
    
                with st.container(border=True):
    
                    header_col, total_col = st.columns(
                        [5, 2],
                        vertical_alignment="center"
                    )
    
                    with header_col:
                        st.markdown(
                            f"""
                            <div style="
                                color:#D4AF37;
                                font-size:32px;
                                font-weight:900;
                            ">
                                🛎️ Стая № {room_number}
                            </div>
                            """,
                            unsafe_allow_html=True
                        )
    
                        if first_charge_at:
                            st.caption(
                                "Сметката се натрупва от: "
                                f"{first_charge_at.strftime('%d.%m.%Y %H:%M')}"
                            )
    
                    with total_col:
                        st.metric(
                            "Общо за стаята",
                            f"€ {grand_total:.2f}"
                        )
    
                    st.markdown(
                        "#### Натрупани позиции"
                    )
    
                    source_labels = {
                        "ROOM_SERVICE": "🍽️ Room Service",
                        "SPA": "💆 SPA",
                        "ACTIVITY": "🎿 Activity",
                        "SERVICE": "🔧 Допълнителна услуга",
                        "MANUAL": "➕ Добавена от рецепция",
                        "MINIBAR": "🧺 Мини бар"
                    }
    
                    for item in items:
    
                        item_col, quantity_col, price_col = (
                            st.columns(
                                [6, 1, 2],
                                vertical_alignment="center"
                            )
                        )
    
                        with item_col:
                            source_label = source_labels.get(
                                item["source_type"],
                                item["source_type"]
                            )
    
                            st.write(
                                f"**{source_label}**"
                            )
    
                            st.write(
                                item["description"]
                            )
    
                            if item["created_at"]:
                                st.caption(
                                    item["created_at"].strftime(
                                        "%d.%m.%Y %H:%M"
                                    )
                                )
    
                        with quantity_col:
                            st.write(
                                f"x{item['quantity']}"
                            )
    
                        with price_col:
                            st.write(
                                f"€ {item['total_amount']:.2f}"
                            )
    
                    st.divider()
    
                    st.info(
                        "След като сумата бъде добавена към "
                        "хотелската система, потвърдете и "
                        "финализирайте сметката."
                    )
    
                    confirm_transfer = st.checkbox(
                        "Потвърждавам, че сумата е добавена "
                        "към хотелската/PMS система",
                        key=f"confirm_room_bill_{room_id}"
                    )
    
                    if st.button(
                        f"✅ Финализирай сметката на "
                        f"Стая № {room_number}",
                        key=f"complete_room_bill_{room_id}",
                        type="primary",
                        use_container_width=True,
                        disabled=not confirm_transfer
                    ):
                        try:
                            complete_room_bill(
                                room_id
                            )
    
                            st.success(
                                f"Сметката на Стая № "
                                f"{room_number} е финализирана."
                            )
    
                            st.rerun(scope="fragment")
    
                        except Exception as error:
                            st.error(
                                "Сметката не беше финализирана."
                                "\n\n"
                                f"Причина: {error}"
                            )
    
        st.divider()
    
        st.caption(
            "Powered by HMITSEVAPPS"
        )
    
        return
    if view_mode == COMPLETED_VIEW:
        archive_mode = st.radio('📜 Приключени', ['Room Service'],horizontal=True)
        if archive_mode == 'МИНИ БАР':
            st.subheader('🧺 Мини бар · справка по стаи')
            conn=get_connection();cur=conn.cursor()
            try:
                cur.execute("""SELECT r.room_number,i.item_code,i.initial_qty,i.consumed_qty,i.unit_price
                  FROM minibar_inventory i JOIN hotel_stays s ON s.id=i.stay_id
                  JOIN hotel_rooms r ON r.id=s.room_id WHERE s.ended_at IS NULL
                  ORDER BY r.room_number,i.item_code""")
                for room,code,initial,used,price in cur.fetchall():
                    st.write(f'Стая {room} · {MINIBAR_LABELS[code]} · налични {initial-used} · използвани {used} · € {used*price:.2f}')
            except Exception as e:st.error(str(e))
            finally:cur.close();conn.close()
            st.caption('Редакцията на количествата е в Настаняване → Управление на стая.')
            return

    # =====================================
    # ЗАРЕЖДАНЕ НА ROOM SERVICE ДАННИТЕ
    # =====================================
    
    try:
        if view_mode == ACTIVE_VIEW:
            rows = get_room_service_orders()
    
        elif view_mode == COMPLETED_VIEW:
            rows = get_completed_room_service_orders()
    
        else:
            rows = []
    
    except Exception as error:
        st.error(
            "Поръчките не могат да бъдат заредени."
            "\n\n"
            f"Причина: {error}"
        )
    
        return
    
    # =====================================
    # ГРУПИРАНЕ ПО ПОРЪЧКА
    # =====================================
    
    orders = {}
    
    for row in rows:
        order_id = row[0]
    
        if order_id not in orders:
            orders[order_id] = {
                "room_number": row[1],
                "created_at": row[2],
                "order_status": row[3],
                "total_amount": row[4],
                "items": []
            }
    
        orders[order_id]["items"].append(
            {
                "order_item_id": row[5],
                "item_id": row[6],
                "item_name": row[7],
                "quantity": row[8],
                "unit_price": row[9],
                "notes": row[10],
                "item_status": row[11]
            }
        )
    
    
    # =====================================
    # ОБОБЩЕНИЕ
    # =====================================
    
    active_order_count = len(orders)
    
    metric_col1, metric_col2 = st.columns(2)
    
    with metric_col1:
    
        st.markdown(
            """
            <h3 style="
                color:#D4AF37;
                font-weight:900;
                text-align:center;
            ">
                ROOM SERVICE ПОРЪЧКИ
            </h3>
            """,
            unsafe_allow_html=True
        )
    
        st.metric(
            "",
            active_order_count
        )
    
    with metric_col2:
        total_value = sum(
            float(order["total_amount"] or 0)
            for order in orders.values()
        )
    
        st.metric(
            "Обща стойност",
            f"€ {total_value:.2f}"
        )
    
    st.divider()
    
    
    # =====================================
    # ПОКАЗВАНЕ НА ПОРЪЧКИТЕ
    # =====================================
    
    if not orders:
        st.success(
            "Няма поръчки в този изглед."
        )
    
    else:
        for order_id, order_data in orders.items():
    
            room_number = order_data["room_number"]
            created_at = order_data["created_at"]
            order_status = order_data["order_status"]
    
            total_amount = float(
                order_data["total_amount"] or 0
            )
    
            with st.container(border=True):
    
                title_col, time_col, total_col = st.columns(
                    [4, 2, 2]
                )
    
                with title_col:
    
                    st.subheader(
                        f"🍽️ Room Service Order #{order_id}"
                    )
    
                    st.markdown(
                        f"### 🛎️ Стая №{room_number}"
                    )
    
                with time_col:
    
                    if created_at:
                        st.caption(
                            "Получена: "
                            f"{created_at.strftime('%d.%m.%Y %H:%M')}"
                        )
    
                    status_colors = {
                        "NEW": "🔴 NEW",
                        "PREPARING": "🟡 PREPARING",
                        "READY": "🟢 READY",
                        "DELIVERING": "🚚 DELIVERING",
                        "COMPLETED": "✅ COMPLETED"
                    }
    
                    st.write(
                        f"Статус: "
                        f"{status_colors.get(order_status, order_status)}"
                    )
    
                with total_col:
    
                    st.metric(
                        "Общо",
                        f"€ {total_amount:.2f}"
                    )
    
                st.markdown(
                    "#### Артикули"
                )
    
                for item in order_data["items"]:
    
                    item_col, qty_col, price_col = st.columns(
                        [6, 1, 2]
                    )
    
                    with item_col:
    
                        st.write(
                            f"**{item['item_name']}**"
                        )
    
                        if item["notes"]:
                            st.caption(
                                f"📝 {item['notes']}"
                            )
    
                    with qty_col:
    
                        st.write(
                            f"x{item['quantity']}"
                        )
    
                    with price_col:
    
                        item_total = (
                            float(item["unit_price"])
                            * int(item["quantity"])
                        )
    
                        st.write(
                            f"€ {item_total:.2f}"
                        )
    
                # =====================================
                # ROOM SERVICE СТАТУС
                # =====================================
    
                if view_mode == ACTIVE_VIEW:
    
                    room_service_statuses = ["DELIVERING", "COMPLETED"]
                    if order_status not in ("READY", "DELIVERING"):
                        st.info("Статусът се управлява от Kitchen & Lobby. Изчакайте READY.")
                        continue
                    with st.form(
                        key=f"room_service_status_form_{order_id}",
                        clear_on_submit=False
                    ):
    
                        status_col, action_col = st.columns(
                            [2, 3]
                        )
    
                        with status_col:
    
                            selected_status = st.selectbox(
                                "Статус",
                                room_service_statuses,
                                index=(
                                    room_service_statuses.index(
                                        order_status
                                    )
                                    if order_status
                                    in room_service_statuses
                                    else 0
                                ),
                                key=f"room_service_status_{order_id}"
                            )
    
                        with action_col:
    
                            save_status = (
                                st.form_submit_button(
                                    "💾 Запази статуса",
                                    type="primary",
                                    use_container_width=True
                                )
                            )
    
                            if save_status:
    
                                try:
        
                                    update_room_service_order_status(
                                        order_id=order_id,
                                        new_status=selected_status
                                    )
        
                                    st.rerun(scope="fragment")
        
                                except Exception as error:
        
                                    st.error(
                                        "Статусът не беше обновен."
                                        "\n\n"
                                        f"Причина: {error}"
                                    )
            
    
    
    # =====================================
    # БРАНДИРАНЕ
    # =====================================
    
    st.caption(
        "Powered by HMITSEVAPPS"
    )
# =====================================
# СТАРТИРАНЕ НА LIVE RECEPTION DASHBOARD
# =====================================

reception_live_dashboard()
