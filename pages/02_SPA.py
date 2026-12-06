import streamlit as st
import base64
from pathlib import Path
from datetime import date
from database.db import get_connection
from spa_calendar import services, slots, book_massage, reserve_relax_day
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
            WHERE room_number = %s::text
              AND is_active = TRUE
            LIMIT 1
            """,
            (str(room_number),)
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
# ФИТНЕС ЗАЯВКА - СЪЩАТА ЛОГИКА КАТО В ДЕЙНОСТИ
# =====================================
def create_fitness_request(room_number, guest_message):
    clean_message = str(guest_message).strip()
    if not clean_message:
        raise ValueError("Моля, въведете съобщение.")
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""SELECT id FROM hotel_rooms
                       WHERE room_number = %s::text AND is_active = TRUE LIMIT 1""",
                    (str(room_number),))
        room = cur.fetchone()
        if room is None:
            raise ValueError(f"Стая №{room_number} не е намерена или не е активна.")
        cur.execute("""INSERT INTO activity_requests
                       (room_id, activity_name, guest_message, request_status)
                       VALUES (%s, 'FITNESS', %s, 'NEW') RETURNING id""",
                    (room[0], clean_message))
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
    page_title="СПА и Фитнес",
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
# СПА И ФИТНЕС - ДВЕ КАРТИ ЕДНА ДО ДРУГА
# =====================================
if "fitness_request_success" not in st.session_state:
    st.session_state.fitness_request_success = None
if st.session_state.fitness_request_success is not None:
    st.success((f"✅ Фитнес заявка №{st.session_state.fitness_request_success} е изпратена. "
                "Екипът ще се свърже с Вас."
                if st.session_state.lang == "bg" else
                f"✅ Fitness request #{st.session_state.fitness_request_success} submitted. "
                "Our team will contact you."))
    st.session_state.fitness_request_success = None

spa_col, fitness_col = st.columns(2, gap="medium")
with spa_col:
    with st.container(border=True):
        st.subheader('💆 SPA · Масажи и релакс зона')
        tab_massage, tab_relax = st.tabs(['💆 Масаж','🧘 Релакс зона'])
        with tab_massage:
            try:
                catalog=services()
            except Exception as error:
                st.error(f'Каталогът не може да се зареди: {error}')
                catalog=[]
            if not catalog:
                st.info('Каталогът очаква проверените масажи, продължителности и цени от SHIMA Wellness. Засега не се приемат резервации за масаж.')
            else:
                categories=['Тяло','Лице','Премиум ритуали']
                categories += sorted({row[4] for row in catalog if row[4] not in categories})
                category=st.radio('Категория',categories,horizontal=True,key='spa_category')
                selected_catalog=[row for row in catalog if row[4]==category]
                if not selected_catalog:
                    st.info('Няма процедури в тази категория.')
                    st.stop()
                selected_id=st.selectbox('Избери масаж',[row[0] for row in selected_catalog],
                    format_func=lambda i:next(f'{name} · {mins} мин · €{float(price):.2f}' for sid,name,mins,price,category,description in catalog if sid==i))
                chosen=next(row for row in catalog if row[0]==selected_id)
                if chosen[5]:
                    with st.expander('ℹ️ Описание на процедурата'):
                        st.write(chosen[5])
                visit_date=st.date_input('Ден за масаж',min_value=date.today(),key='spa_massage_date')
                try:
                    availability=slots(visit_date,chosen[2])
                except Exception as error:
                    st.error(f'Заетостта не може да се зареди: {error}')
                    availability=[]
                st.caption('🟢 Свободен · 🔴 Зает. Резервациите се проверяват отново при запис.')
                selected_time=None
                for index in range(0,len(availability),4):
                    cols=st.columns(4)
                    for col,(begin,finish,free) in zip(cols,availability[index:index+4]):
                        if free:
                            if col.button('🟢 '+begin.strftime('%H:%M'),key=f'spa_slot_{visit_date}_{begin}'):
                                st.session_state.selected_spa_time=begin
                                st.session_state.selected_spa_day=visit_date
                                st.session_state.selected_spa_service=selected_id
                        else:
                            col.button('🔴 '+begin.strftime('%H:%M'),disabled=True,key=f'busy_spa_{visit_date}_{begin}')
                if (st.session_state.get('selected_spa_day')==visit_date and
                    st.session_state.get('selected_spa_service')==selected_id):
                    selected_time=st.session_state.get('selected_spa_time')
                if selected_time:
                    st.success(f'Избран час: {visit_date:%d.%m.%Y} · {selected_time:%H:%M}')
                    message=st.text_area('Коментар (незадължителен)',key='spa_booking_note')
                    if st.button('✅ Изпрати резервация за масаж',type='primary',key='spa_book_confirm'):
                        try:
                            booking=book_massage(room_number,selected_id,visit_date,selected_time,message)
                            st.session_state.pop('selected_spa_time',None)
                            st.success(f'Заявка №{booking} е записана. Очаква потвърждение от SPA.')
                        except Exception as error:
                            st.error(f'Часът не е записан: {error}. Обнови свободните часове.')
        with tab_relax:
            st.write('Достъпът до релакс зоната се резервира само по ден, без конкретен час.')
            relax_date=st.date_input('Ден за релакс зона',min_value=date.today(),key='relax_day')
            if st.button('✅ Заяви релакс зона',key='reserve_relax'):
                try:
                    reserve_relax_day(room_number,relax_date)
                    st.success(f'Записан ден: {relax_date:%d.%m.%Y}.')
                except Exception as error:st.error(str(error))
with fitness_col:
    with st.container(border=True):
        st.subheader("🏋️ Фитнес" if st.session_state.lang == "bg" else "🏋️ Fitness")
        st.write("Изпратете запитване за достъп до фитнес залата или предпочитан час."
                 if st.session_state.lang == "bg" else
                 "Request fitness access or a preferred time.")
        st.info("Екипът ще потвърди възможностите и условията."
                if st.session_state.lang == "bg" else
                "Our team will confirm availability and terms.")
        with st.popover(t["information_booking"], use_container_width=True):
            st.markdown("### 🏋️ Фитнес резервация" if st.session_state.lang == "bg" else "### 🏋️ Fitness booking")
            st.write(t["activity_instruction"])
            fitness_text = st.text_area(
                t["your_message"],
                placeholder=("Например: Фитнес за двама утре в 10:00 ч."
                             if st.session_state.lang == "bg" else
                             "Example: Fitness for two tomorrow at 10:00."),
                key="fitness_reservation_message", height=130)
            st.caption(t["activity_reception_message"])
            if st.button(t["send_request"], key="send_fitness_request", type="primary", use_container_width=True):
                if not fitness_text.strip():
                    st.warning(t["empty_message"])
                else:
                    try:
                        request_id = create_fitness_request(room_number, fitness_text)
                        st.session_state.fitness_request_success = request_id
                        st.rerun()
                    except Exception as error:
                        st.error(f"{t['request_error']}: {error}")
# =====================================
# БРАНДИРАНЕ
# =====================================

st.divider()

st.caption(
    t["footer"]
)
