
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
            "NEW",
            "PREPARING",
            "READY",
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
            """,
            (
                normalized_status,
                normalized_status,
                order_id
            )
        )

        if cur.rowcount == 0:
            raise ValueError(
                "Room Service поръчката не е намерена."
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
            WHERE UPPER(TRIM(order_status)) = 'NEW'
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

    checkout_group_id = str(uuid.uuid4())

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT id
            FROM room_charges
            WHERE room_id = %s
              AND charge_status = 'OPEN'
            FOR UPDATE
            """,
            (room_id,)
        )

        charge_rows = cur.fetchall()

        charge_ids = [
            row[0]
            for row in charge_rows
        ]

        if not charge_ids:
            raise ValueError(
                "Няма отворени позиции за тази стая."
            )

        cur.execute(
            """
            UPDATE room_charges
            SET
                charge_status = 'POSTED',
                checkout_group_id = %s,
                posted_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ANY(%s)
            """,
            (
                checkout_group_id,
                charge_ids
            )
        )

        conn.commit()

        return checkout_group_id

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()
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
                'ROOM_SERVICE',
                rso.id,
                rsoi.id,
                'ROOM_SERVICE_ITEM:' || rsoi.id::text,
                rsoi.item_name,
                COALESCE(rsoi.quantity, 1),
                COALESCE(rsoi.unit_price, 0),
                (
                    COALESCE(rsoi.quantity, 1)
                    * COALESCE(rsoi.unit_price, 0)
                ),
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
            ) IN (
                'CONFIRMED',
                'COMPLETED'
            )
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

@st.fragment(run_every="30s")
def reception_live_dashboard():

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
        ACTIVE_VIEW,
        ACTIVITIES_VIEW,
        SPA_VIEW,
        SERVICE_VIEW,
        ROOM_BILLS_VIEW,
        COMPLETED_VIEW
    ]
    
    
    view_labels = {
        ACTIVE_VIEW: (
            f"🍽️ Room Service ({new_room_service_count})"
        ),
        ACTIVITIES_VIEW: (
            f"🎿 Activities ({new_activity_count})"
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
    
        try:
            activity_rows = get_activity_requests()
    
        except Exception as error:
            st.error(
                "Activities заявките не могат "
                "да бъдат заредени.\n\n"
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
                🎿 ACTIVITIES ЗАЯВКИ
            </div>
            """,
            unsafe_allow_html=True
        )
    
        activity_col1, activity_col2 = st.columns(2)
    
        with activity_col1:
            st.metric(
                "Активни заявки",
                len(activity_rows)
            )
    
        with activity_col2:
            displayed_new_activity_count = sum(
                1
                for row in activity_rows
                if str(
                    row[4] or ""
                ).strip().upper() == "NEW"
            )
    
            st.metric(
                "Нови заявки",
                displayed_new_activity_count
            )
    
        st.divider()
    
        if not activity_rows:
            st.success(
                "Няма активни Activities заявки."
            )
    
        else:
            activity_statuses = [
                "NEW",
                "CONTACTED",
                "CONFIRMED",
                "COMPLETED",
                "CANCELLED"
            ]
    
            activity_status_labels = {
                "NEW": "🔴 NEW",
                "CONTACTED": "🟡 CONTACTED",
                "CONFIRMED": "🟢 CONFIRMED",
                "COMPLETED": "✅ COMPLETED",
                "CANCELLED": "❌ CANCELLED"
            }
    
            for activity_row in activity_rows:
    
                request_id = activity_row[0]
                room_number = activity_row[1]
                activity_name = activity_row[2]
                guest_message = activity_row[3]
    
                request_status = str(
                    activity_row[4] or "NEW"
                ).strip().upper()
    
                created_at = activity_row[5]
    
                saved_activity_amount = float(
                    activity_row[6] or 0
                )
    
                with st.container(border=True):
    
                    title_col, status_col = st.columns(
                        [5, 2]
                    )
    
                    with title_col:
                        st.subheader(
                            f"🎿 Activities заявка #{request_id}"
                        )
    
                        st.markdown(
                            f"### 🛎️ Стая №{room_number}"
                        )
    
                        st.write(
                            f"**Дейност:** {activity_name}"
                        )
    
                    with status_col:
                        st.write(
                            "Статус: "
                            f"{activity_status_labels.get(
                                request_status,
                                request_status
                            )}"
                        )
    
                        if created_at:
                            st.caption(
                                "Получена: "
                                f"{created_at.strftime(
                                    '%d.%m.%Y %H:%M'
                                )}"
                            )
    
                    st.markdown(
                        "#### Съобщение от госта"
                    )
    
                    if guest_message:
                        st.info(
                            guest_message
                        )
                    else:
                        st.caption(
                            "Няма допълнително съобщение."
                        )
    
                    # =====================================
                    # ФОРМА ЗА ACTIVITY СТАТУС И ЦЕНА
                    # =====================================
                    with st.form(
                        key=(
                            f"activity_status_form_"
                            f"{request_id}"
                        ),
                        clear_on_submit=False
                    ):
    
                        status_select_col, price_col = st.columns(
                            [2, 2],
                            vertical_alignment="bottom"
                        )
    
                        with status_select_col:
                            selected_activity_status = (
                                st.selectbox(
                                    "Статус",
                                    activity_statuses,
                                    index=(
                                        activity_statuses.index(
                                            request_status
                                        )
                                        if request_status
                                        in activity_statuses
                                        else 0
                                    ),
                                    key=(
                                        f"activity_status_select_"
                                        f"{request_id}"
                                    )
                                )
                            )
    
                        with price_col:
                            activity_total_amount = (
                                st.number_input(
                                    "Цена на услугата (€)",
                                    min_value=0.00,
                                    value=saved_activity_amount,
                                    step=1.00,
                                    format="%.2f",
                                    key=(
                                        f"activity_total_amount_"
                                        f"{request_id}"
                                    ),
                                    help=(
                                        "Цената се начислява "
                                        "само при CONFIRMED "
                                        "или COMPLETED."
                                    )
                                )
                            )
    
                        save_activity_status = (
                            st.form_submit_button(
                                "💾 Запази статуса",
                                type="primary",
                                use_container_width=True
                            )
                        )
    
                        if save_activity_status:
                            try:
                                update_activity_request_status(
                                    request_id=request_id,
                                    new_status=(
                                        selected_activity_status
                                    ),
                                    total_amount=(
                                        activity_total_amount
                                    )
                                )
    
                                st.rerun(scope="fragment")
    
                            except Exception as error:
                                st.error(
                                    "Статусът не беше обновен."
                                    "\n\n"
                                    f"Причина: {error}"
                                )
    
        st.divider()
    
        st.caption(
            "Powered by HMITSEVAPPS"
        )
    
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
    
        spa_view_options = [
            "📋 Активни заявки",
            "📅 SPA календар",
            "🗄️ Архив"
        ]
    
        if "spa_subview" not in st.session_state:
            st.session_state.spa_subview = "📋 Активни заявки"
    
        if st.session_state.spa_subview not in spa_view_options:
            st.session_state.spa_subview = "📋 Активни заявки"
    
        spa_subview = st.radio(
            "SPA изглед",
            spa_view_options,
            horizontal=True,
            label_visibility="collapsed",
            key="spa_subview"
        )
    
        st.divider()
    
        # =====================================
        # АКТИВНИ SPA ЗАЯВКИ
        # =====================================
    
        if spa_subview == "📋 Активни заявки":
    
            try:
                spa_rows = get_spa_requests()
    
            except Exception as error:
                st.error(
                    "SPA заявките не могат да бъдат заредени."
                    "\n\n"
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
                    🧘 SPA ЗАЯВКИ
                </div>
                """,
                unsafe_allow_html=True
            )
    
            spa_col1, spa_col2 = st.columns(2)
    
            with spa_col1:
                st.metric(
                    "Активни SPA заявки",
                    len(spa_rows)
                )
    
            with spa_col2:
                displayed_new_spa_count = sum(
                    1
                    for row in spa_rows
                    if str(row[4] or "").strip().upper() == "NEW"
                )
    
                st.metric(
                    "Нови SPA заявки",
                    displayed_new_spa_count
                )
    
            st.divider()
    
            if not spa_rows:
                st.success(
                    "Няма активни SPA заявки."
                )
    
            else:
                spa_statuses = [
                    "NEW",
                    "CONTACTED",
                    "CONFIRMED",
                    "COMPLETED",
                    "CANCELLED"
                ]
    
                spa_status_labels = {
                    "NEW": "🔴 NEW",
                    "CONTACTED": "🟡 CONTACTED",
                    "CONFIRMED": "🟢 CONFIRMED",
                    "COMPLETED": "✅ COMPLETED",
                    "CANCELLED": "❌ CANCELLED"
                }
    
                spa_time_options = [
                    "09:00",
                    "10:00",
                    "11:00",
                    "12:00",
                    "13:00",
                    "14:00",
                    "15:00",
                    "16:00",
                    "17:00",
                    "18:00",
                    "19:00"
                ]
    
                for spa_row in spa_rows:
    
                    request_id = spa_row[0]
                    room_number = spa_row[1]
                    service_name = spa_row[2]
                    guest_message = spa_row[3]
    
                    request_status = str(
                        spa_row[4] or "NEW"
                    ).strip().upper()
    
                    created_at = spa_row[5]
                    saved_date = spa_row[6]
                    saved_time = spa_row[7]
                    saved_duration = spa_row[8] or 60
                    saved_total_amount = float(
                        spa_row[9] or 0
                    )
    
                    with st.container(border=True):
    
                        title_col, status_col = st.columns(
                            [5, 2]
                        )
    
                        with title_col:
                            st.subheader(
                                f"🧘 SPA заявка #{request_id}"
                            )
    
                            st.markdown(
                                f"### 🛎️ Стая №{room_number}"
                            )
    
                            st.write(
                                f"**Услуга:** {service_name}"
                            )
    
                        with status_col:
                            st.write(
                                "Статус: "
                                f"{spa_status_labels.get(
                                    request_status,
                                    request_status
                                )}"
                            )
    
                            if created_at:
                                st.caption(
                                    "Получена: "
                                    f"{created_at.strftime('%d.%m.%Y %H:%M')}"
                                )
    
                        st.markdown(
                            "#### Съобщение от госта"
                        )
    
                        st.info(guest_message)
    
                        with st.form(
                            key=f"spa_status_form_{request_id}",
                            clear_on_submit=False
                        ):
    
                            selected_spa_status = st.selectbox(
                                "Статус",
                                spa_statuses,
                                index=(
                                    spa_statuses.index(request_status)
                                    if request_status in spa_statuses
                                    else 0
                                ),
                                key=f"spa_status_select_{request_id}"
                            )
    
                            reservation_col1, reservation_col2 = (
                                st.columns(2)
                            )
    
                            with reservation_col1:
                                selected_reservation_date = (
                                    st.date_input(
                                        "Дата на резервацията",
                                        value=(
                                            saved_date
                                            if saved_date is not None
                                            else "today"
                                        ),
                                        key=f"spa_date_{request_id}"
                                    )
                                )
    
                            current_time = (
                                saved_time.strftime("%H:%M")
                                if saved_time is not None
                                else "09:00"
                            )
    
                            with reservation_col2:
                                selected_time_text = st.selectbox(
                                    "Час",
                                    spa_time_options,
                                    index=(
                                        spa_time_options.index(
                                            current_time
                                        )
                                        if current_time
                                        in spa_time_options
                                        else 0
                                    ),
                                    key=f"spa_time_{request_id}"
                                )
    
                            duration_options = [
                                30,
                                60,
                                90,
                                120
                            ]
    
                            duration_minutes = st.selectbox(
                                "Продължителност",
                                duration_options,
                                index=(
                                    duration_options.index(
                                        saved_duration
                                    )
                                    if saved_duration
                                    in duration_options
                                    else 1
                                ),
                                format_func=lambda value: (
                                    f"{value} минути"
                                ),
                                key=f"spa_duration_{request_id}"
                            )
                            spa_total_amount = st.number_input(
                                "Цена на SPA услугата (€)",
                                min_value=0.00,
                                value=saved_total_amount,
                                step=1.00,
                                format="%.2f",
                                key=f"spa_total_amount_{request_id}",
                                help=(
                                    "Цената се добавя към стаята само при "
                                    "CONFIRMED или COMPLETED."
                                )
                           )
    
                            save_spa_status = (
                                st.form_submit_button(
                                    "💾 Запази статуса и резервацията",
                                    type="primary",
                                    use_container_width=True
                                )
                            )
                            if save_spa_status:
                                try:
                                    from datetime import time
    
                                    (
                                        selected_hour,
                                        selected_minute
                                    ) = map(
                                        int,
                                        selected_time_text.split(":")
                                    )
    
                                    selected_reservation_time = time(
                                        selected_hour,
                                        selected_minute
                                    )
    
                                    update_spa_request_status(
                                        request_id=request_id,
                                        new_status=selected_spa_status,
                                        reservation_date=(
                                            selected_reservation_date
                                        ),
                                        reservation_time=(
                                            selected_reservation_time
                                        ),
                                        duration_minutes=duration_minutes,
                                        total_amount=spa_total_amount
                                    )
    
                                    st.rerun(scope="fragment")
    
                                except Exception as error:
                                    st.error(
                                        "SPA заявката не беше "
                                        "обновена.\n\n"
                                        f"Причина: {error}"
                                    )
    
        # =====================================
        # SPA КАЛЕНДАР    
        # =====================================
    
        elif spa_subview == "📅 SPA календар":
    
            from datetime import date
    
            st.markdown(
                """
                <div style="
                    color:#D4AF37;
                    font-size:28px;
                    font-weight:900;
                    margin-bottom:15px;
                ">
                    📅 SPA КАЛЕНДАР
                </div>
                """,
                unsafe_allow_html=True
            )
    
            calendar_date = st.date_input(
                "Изберете дата",
                value=date.today(),
                key="spa_calendar_date"
            )
    
            try:
                calendar_reservations = (
                    get_confirmed_spa_reservations(
                        calendar_date
                    )
                )
    
            except Exception as error:
                st.error(
                    "SPA календарът не може да бъде зареден."
                    "\n\n"
                    f"Причина: {error}"
                )
                return
    
            reserved_by_time = {
                row[4].strftime("%H:%M"): row
                for row in calendar_reservations
                if row[4] is not None
            }
    
            spa_time_options = [
                "09:00",
                "10:00",
                "11:00",
                "12:00",
                "13:00",
                "14:00",
                "15:00",
                "16:00",
                "17:00",
                "18:00",
                "19:00"
            ]
    
            st.caption(
                f"График за "
                f"{calendar_date.strftime('%d.%m.%Y')}"
            )
    
            for row_start in range(
                0,
                len(spa_time_options),
                4
            ):
                time_columns = st.columns(4)
    
                row_times = spa_time_options[
                    row_start:row_start + 4
                ]
    
                for column, time_text in zip(
                    time_columns,
                    row_times
                ):
                    with column:
                        reservation = reserved_by_time.get(
                            time_text
                        )
    
                        if reservation is None:
                            st.success(
                                f"🟢 {time_text}\n\nСвободно"
                            )
    
                        else:
                            reservation_id = reservation[0]
                            room_number = reservation[1]
                            service_name = reservation[2]
    
                            st.error(
                                f"🔴 {time_text}\n\n"
                                f"Стая {room_number}\n\n"
                                f"{service_name}\n\n"
                                f"Заявка #{reservation_id}"
                            )
    
        # =====================================
        # SPA АРХИВ
        # =====================================
    
        elif spa_subview == "🗄️ Архив":
    
            st.markdown(
                """
                <div style="
                    color:#D4AF37;
                    font-size:28px;
                    font-weight:900;
                    margin-bottom:15px;
                ">
                    🗄️ SPA АРХИВ
                </div>
                """,
                unsafe_allow_html=True
            )
    
            try:
                archived_spa_rows = (
                    get_archived_spa_requests()
                )
    
            except Exception as error:
                st.error(
                    "SPA архивът не може да бъде зареден."
                    "\n\n"
                    f"Причина: {error}"
                )
                return
    
            if not archived_spa_rows:
                st.info(
                    "Все още няма архивирани SPA заявки."
                )
    
            else:
                for archive_row in archived_spa_rows:
    
                    request_id = archive_row[0]
                    room_number = archive_row[1]
                    service_name = archive_row[2]
                    guest_message = archive_row[3]
    
                    request_status = str(
                        archive_row[4] or ""
                    ).strip().upper()
    
                    reservation_date = archive_row[6]
                    reservation_time = archive_row[7]
                    duration_minutes = archive_row[8]
                    completed_at = archive_row[9]
    
                    status_label = (
                        "✅ Приключена"
                        if request_status == "COMPLETED"
                        else "❌ Отказана"
                    )
    
                    with st.container(border=True):
    
                        archive_col1, archive_col2 = (
                            st.columns([5, 2])
                        )
    
                        with archive_col1:
                            st.subheader(
                                f"SPA заявка #{request_id}"
                            )
    
                            st.markdown(
                                f"### 🛎️ Стая №{room_number}"
                            )
    
                            st.write(
                                f"**Услуга:** {service_name}"
                            )
    
                            if guest_message:
                                st.info(guest_message)
    
                        with archive_col2:
                            st.write(
                                f"**Статус:** {status_label}"
                            )
    
                            if reservation_date:
                                st.write(
                                    "**Дата:** "
                                    f"{reservation_date.strftime('%d.%m.%Y')}"
                                )
    
                            if reservation_time:
                                st.write(
                                    "**Час:** "
                                    f"{reservation_time.strftime('%H:%M')}"
                                )
    
                            if duration_minutes:
                                st.write(
                                    "**Продължителност:** "
                                    f"{duration_minutes} минути"
                                )
    
                            if completed_at:
                                st.caption(
                                    "Архивирана: "
                                    f"{completed_at.strftime('%d.%m.%Y %H:%M')}"
                                )
    
        # =====================================
        # КРАЙ НА SPA ИЗГЛЕДА
        # =====================================
        st.divider()
    
        st.caption(
            "Powered by HMITSEVAPPS"
        )
    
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
                        "MANUAL": "➕ Добавена от рецепция"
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
    
                    room_service_statuses = [
                        "NEW",
                        "PREPARING",
                        "READY",
                        "DELIVERING",
                        "COMPLETED"
                    ]
    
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
