import streamlit as st
import base64
from pathlib import Path
from database.db import get_connection
if "spa_request_success" not in st.session_state:
    st.session_state.spa_request_success = False
from translations import get_translations    

# =====================================
# НОМЕР НА СТАЯТА
# =====================================

room_number = st.session_state.get(
    "room_number",
    204
)


# =====================================
# ЗАПИС НА SPA ЗАЯВКА
# =====================================

def create_spa_request(
    room_number,
    service_name,
    guest_message
):
    clean_message = str(
        guest_message
    ).strip()

    if not clean_message:
        raise ValueError(
            "Моля, въведете съобщение."
        )

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT id
            FROM hotel_rooms
            WHERE room_number = %s
              AND is_active = TRUE
            LIMIT 1
            """,
            (int(room_number),)
        )

        room_result = cur.fetchone()

        if room_result is None:
            raise ValueError(
                f"Стая №{room_number} не е намерена "
                "или не е активна."
            )

        room_id = room_result[0]

        cur.execute(
            """
            INSERT INTO spa_requests
            (
                room_id,
                service_name,
                guest_message,
                request_status
            )
            VALUES
            (
                %s,
                %s,
                %s,
                'NEW'
            )
            RETURNING id
            """,
            (
                room_id,
                str(service_name).strip(),
                clean_message
            )
        )

        request_id = cur.fetchone()[0]

        conn.commit()

        return request_id

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()
# =====================================
# НАСТРОЙКИ НА СТРАНИЦАТА
# =====================================

st.set_page_config(
    page_title="SPA",
    page_icon="🧘🏻‍♀️",
    layout="wide"
)
if "lang" not in st.session_state:
    st.session_state.lang = "bg"

t = get_translations()
if "spa_request_success" not in st.session_state:
    st.session_state.spa_request_success = False

if "spa_success_service_name" not in st.session_state:
    st.session_state.spa_success_service_name = ""

if "spa_success_service_price" not in st.session_state:
    st.session_state.spa_success_service_price = 0
# =====================================
# SPA УСЛУГА
# =====================================

SPA_SERVICE_NAME = t["relaxing_massage"]
SPA_SERVICE_PRICE = 50
SPA_CURRENCY = "€"
# =====================================
# SPA CLIENT FULLSCREEN BACKGROUND
# =====================================
spa_photo = Path('assets') / 'клиент.спа.jpg'
if spa_photo.is_file():
    spa_encoded = base64.b64encode(spa_photo.read_bytes()).decode('ascii')
    st.markdown(f"""<style>
    .stApp {{background:linear-gradient(rgba(3,5,9,.50),rgba(3,5,9,.72)),
        url('data:image/jpeg;base64,{spa_encoded}') center center / cover fixed no-repeat;
        background-color:#080b10;color:#F5E6C8;}}
    [data-testid="stVerticalBlockBorderWrapper"] {{background:rgba(9,13,20,.78);
        border:1px solid rgba(212,175,55,.38);border-radius:15px;}}
    h1,h2,h3,p,label {{color:#F5E6C8;}}
    @media(max-width:768px) {{.stApp {{background-attachment:scroll;background-size:cover;}}}}
    </style>""",unsafe_allow_html=True)
else:
    st.warning('Липсва фонът assets/клиент.спа.jpg')
# =====================================
# НАВИГАЦИЯ
# =====================================

nav_col1, nav_col2 = st.columns([1, 5])

with nav_col1:
    if st.button(
        t["back"],
        use_container_width=True
    ):
        st.switch_page("app.py")

# =====================================
# УСПЕШНО ИЗПРАТЕНА ЗАЯВКА
# =====================================

if st.session_state.spa_request_success:

    st.success(
        f"""
✅ {t["request_success"]}

🧘🏻‍♀️ Услуга: {SPA_SERVICE_NAME}

💶 Цена: {SPA_SERVICE_PRICE} €

📞 Рецепцията ще се свърже с Вас за потвърждение.

🏨 След потвърждение сумата ще бъде добавена към сметката на Вашата стая.
"""
    )

    st.session_state.spa_request_success = False
# =====================================
# SPA КАРТА
# =====================================

with st.container(border=True):

    activity_col, info_col = st.columns(
        [5.5, 2.5],
        vertical_alignment="center"
    )

    with activity_col:

        st.subheader(
            f"🧘🏻‍♀️ {SPA_SERVICE_NAME} • {SPA_SERVICE_PRICE:.2f} {SPA_CURRENCY}"
        )

        st.write(
            t["relaxing_massage_description"]
        )

        st.info(
            t["room_charge_information"]
        )

    with info_col:

        with st.popover(
            t["information_booking"],
            use_container_width=True
        ):

            st.markdown(
                f"""
### {t["reservation"]}

**🧘🏻‍♀️ {SPA_SERVICE_NAME}**

**💶 {t["price"]}: {SPA_SERVICE_PRICE:.2f} {SPA_CURRENCY}**

{t["spa_instruction"]}

{t["reception_contact"]}

---

ℹ️ {t["room_charge_information"]}
"""
            )

            reservation_text = st.text_area(
                t["your_message"],
                placeholder=t["spa_placeholder"],
                key="massage_request_text",
                height=130
            )

            if st.button(
                t["send_request"],
                key="massage_request",
                type="primary",
                use_container_width=True
            ):

                if not reservation_text.strip():

                    st.warning(
                        t["empty_message"]
                    )

                else:

                    try:

                        request_id = create_spa_request(
                            room_number=room_number,
                            service_name=f"{SPA_SERVICE_NAME} - {SPA_SERVICE_PRICE:.2f} {SPA_CURRENCY}",
                            guest_message=reservation_text
                        )

                        st.session_state.spa_success_service_name = SPA_SERVICE_NAME
                        st.session_state.spa_success_service_price = SPA_SERVICE_PRICE
                        st.session_state.spa_request_success = True

                        st.rerun()

                    except Exception as error:

                        st.error(
                            f"{t['request_error']}: {error}"
                        )
# =====================================
# БРАНДИРАНЕ
# =====================================

st.divider()

st.caption(
    t["footer"]
)
