import streamlit as st
import base64
from pathlib import Path
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from database.db import get_connection
from spa_calendar import services, slots, book_massage, reserve_relax_day
from hotel_extras import stay_for_room, included_days, DAY_PRICES
from day_visit_multi import day_visit
if "spa_request_success" not in st.session_state:
    st.session_state.spa_request_success = False
from translations import get_translations    

# =====================================
# НОМЕР НА СТАЯТА
# =====================================

room_number = str(st.query_params.get("room", st.session_state.get("room_number", 204)))
if str(st.session_state.get("room_number", "")) != room_number:
    st.session_state.room_number = room_number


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
# Малък премиум стил за превключвателите.
st.markdown("""<style>
[data-testid="stSegmentedControl"] button {border-radius:12px!important; padding:0.32rem 0.72rem!important;
  border:1px solid rgba(212,175,55,.45)!important; background:rgba(18,20,23,.86)!important;
  color:#f5e6c8!important; font-weight:600!important;}
[data-testid="stSegmentedControl"] button[aria-checked="true"],
[data-testid="stSegmentedControl"] button[aria-pressed="true"] {
  background:linear-gradient(120deg,#76552b,#b18b55)!important;color:white!important;}
</style>""",unsafe_allow_html=True)

# Дните за резервация се извеждат от действителния престой, а не от комплиментите.
# При непозната схема не показваме произволен пълен календар.
def stay_booking_days(room):
    conn = get_connection(); cur = conn.cursor()
    try:
        cur.execute("""SELECT column_name FROM information_schema.columns
            WHERE table_schema=current_schema() AND table_name='hotel_stays'""")
        cols = {r[0] for r in cur.fetchall()}
        start_col = next((c for c in ('check_in_date','arrival_date','start_date','started_at') if c in cols),None)
        end_col = next((c for c in ('planned_checkout_date','planned_check_out','checkout_date',
                   'check_out_date','departure_date','end_date','expected_checkout','expected_checkout_date') if c in cols),None)
        if not start_col or not end_col:
            return [], 'Няма достъпни начална и крайна дата на планирания престой.'
        cur.execute(f"""SELECT s.{start_col}::date,s.{end_col}::date FROM hotel_stays s
            JOIN hotel_rooms r ON r.id=s.room_id
            WHERE r.room_number=%s::text AND s.ended_at IS NULL
            ORDER BY s.id DESC LIMIT 1""",(str(room),))
        row=cur.fetchone()
        if not row or not row[0] or not row[1]:
            return [], 'Рецепцията трябва да зададе периода на престоя.'
        begin,end=row
        if end<begin or (end-begin).days>366:
            return [], 'Невалиден период на престоя.'
        today=datetime.now(ZoneInfo('Europe/Sofia')).date()
        return [begin+timedelta(days=i) for i in range((end-begin).days+1)
                if begin+timedelta(days=i)>=today],None
    except Exception as exc:
        return [],f'Не може да се зареди периодът на престоя: {exc}'
    finally:
        cur.close();conn.close()

def stay_day_selector(label,room,key):
    options,error=stay_booking_days(room)
    if error:
        st.warning(error)
    if not options:
        return None
    # Запазваме избора само докато датата остава в периода.
    if st.session_state.get(key) not in options:
        st.session_state[key]=options[0]
    return st.selectbox(label,options,format_func=lambda d:d.strftime('%d.%m.%Y'),key=key)

# =====================================
# НАВИГАЦИЯ
# =====================================

nav_col1, nav_col2 = st.columns([1, 2])

with nav_col1:
    if st.button(
        t["back"],
        use_container_width=True
    ):
        st.switch_page("app.py")

with nav_col2:
    st.link_button(
        "🗓️ SPA резервационен календар ↗",
        "https://book.shimawellness.bg/reservations/start?site=1",
        use_container_width=True,
    )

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

# Refresh day-specific complimentary access without reloading the whole page
# unless Reception changed an entitlement, a stay, or the Sofia calendar day.
def _spa_entitlement_snapshot():
    today = datetime.now(ZoneInfo("Europe/Sofia")).date()
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""SELECT s.id FROM hotel_stays s
            JOIN hotel_rooms r ON r.id=s.room_id
            WHERE r.room_number=%s::text AND s.ended_at IS NULL""",(room_number,))
        row = cur.fetchone()
        stay_id = row[0] if row else None
        records = []
        if stay_id is not None:
            cur.execute("""SELECT service,service_date FROM stay_compliments
                WHERE stay_id=%s AND service IN ('SPA','RELAX','FITNESS')
                ORDER BY service,service_date""",(stay_id,))
            records = cur.fetchall()
        return (today,stay_id,tuple(records))
    finally:
        cur.close()
        conn.close()

_spa_snapshot_key = f"spa_entitlement_snapshot_{room_number}"
try:
    if _spa_snapshot_key not in st.session_state:
        st.session_state[_spa_snapshot_key] = _spa_entitlement_snapshot()
except Exception as error:
    st.warning(f"Пакетът не може да бъде проверен: {error}")

@st.fragment(run_every="60s")
def _watch_spa_entitlements():
    try:
        fresh = _spa_entitlement_snapshot()
        old = st.session_state.get(_spa_snapshot_key)
        if old is None:
            st.session_state[_spa_snapshot_key] = fresh
        elif fresh != old:
            st.session_state[_spa_snapshot_key] = fresh
            # Preserve selected dates and visitor counts. Only entitlement display refreshes.
            st.rerun()
    except Exception as error:
        st.caption(f"Неуспешна проверка на комплиментите: {error}")

_watch_spa_entitlements()

spa_col, fitness_col = st.columns(2, gap="medium")
with spa_col:
    with st.container(border=True):
        st.subheader('💆 SPA · Масажи и релакс зона')
        spa_mode=st.segmented_control('SPA услуга',['🧘 Релакс зона','💆 Масажи'],
            default='🧘 Релакс зона',key='spa_mode',label_visibility='collapsed')
        if spa_mode=='💆 Масажи':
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
                category=st.segmented_control('Категория',categories,default=categories[0],key='spa_category')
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
                with st.expander('🗓️ Избери дата и свободен час',expanded=False):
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
            with st.expander('👥 Масаж за повече хора · отделни часове'):
                from spa_group_booking import book_group_massage
                people=st.number_input('Брой хора за масаж',min_value=2,max_value=6,value=2,step=1,key='massage_people')
                st.caption('За всеки човек се избира самостоятелен час. Заетите часове не могат да се резервират повторно.')
                selections=[]
                for person in range(int(people)):
                    with st.container(border=True):
                        st.write(f'**Посетител {person+1}**')
                        service_id=st.selectbox('Масаж',[r[0] for r in catalog],
                            format_func=lambda i:next(f'{r[1]} · €{r[3]:.2f}' for r in catalog if r[0]==i),key=f'group_service_{person}')
                        svc=next(r for r in catalog if r[0]==service_id)
                        d=st.date_input('Дата',min_value=date.today(),key=f'group_date_{person}')
                        try: options=[slot[0] for slot in slots(d,svc[2]) if slot[2]]
                        except Exception as error:
                            st.error(str(error));options=[]
                        if options:
                            tm=st.selectbox('Начален час',options,format_func=lambda t:t.strftime('%H:%M'),key=f'group_time_{person}')
                            selections.append((service_id,d,tm))
                        else:st.warning('Няма свободни часове.')
                if len(selections)==int(people):
                    total=sum(float(next(r[3] for r in catalog if r[0]==sid)) for sid,_,_ in selections)
                    st.info(f'Обща стойност за {people} масажа: €{total:.2f}')
                    if st.button('✅ Резервирай всички масажи',key='group_massage_confirm'):
                        try:
                            ids=book_group_massage(room_number,selections)
                            st.success(f'Записани са {len(ids)} отделни масажа. Група #{ids[0]}.')
                        except Exception as error:st.error(f'Резервациите не са записани: {error}')
        if spa_mode=='🧘 Релакс зона':
            st.subheader('🧘 Релакс зона')
            stay=stay_for_room(room_number)
            days=sorted(set(included_days(stay[0],'RELAX') + included_days(stay[0],'SPA'))) if stay else []
            if days:
                st.success('🎁 Комплимент от HAYASHI RESIDENCE! Заповядайте в релакс зоната в посочените дни: '+', '.join(d.strftime('%d.%m.%Y') for d in days))
            else:
                st.info('Релакс зона · €40.00 на човек за ден.')
            day=stay_day_selector('Ден за посещение',room_number,'relax_visit_day')
            complimentary=day in days
            st.caption('🎁 Включено в престоя · €0.00' if complimentary else 'Цена за избрания ден: €40.00') if day else None
            if st.button('✅ Потвърди релакс посещение',key='relax_visit_confirm',disabled=day is None):
                try:
                    amount,gift=day_visit(room_number,'RELAX',day)
                    st.success(f'Посещението е записано. За плащане: €{amount:.2f}.')
                except Exception as error:st.error(str(error))
with fitness_col:
    with st.container(border=True):
        st.subheader('🏋️ Фитнес')
        stay=stay_for_room(room_number)
        days=included_days(stay[0],'FITNESS') if stay else []
        if days:
            st.success('🎁 Комплимент от HAYASHI RESIDENCE! Можете да посетите фитнеса в посочените дни: '+', '.join(d.strftime('%d.%m.%Y') for d in days))
        else:
            st.info('Фитнес · €10.00 на човек за ден.')
        day=stay_day_selector('Ден за фитнес',room_number,'fitness_visit_day')
        st.caption('🎁 Включено в престоя · €0.00' if day in days else 'Цена за избрания ден: €10.00') if day else None
        if st.button('✅ Потвърди фитнес посещение',key='fitness_visit_confirm',type='primary',use_container_width=True,disabled=day is None):
            try:
                amount,gift=day_visit(room_number,'FITNESS',day)
                st.success(f'Посещението е записано. За плащане: €{amount:.2f}.')
            except Exception as error:st.error(str(error))
# =====================================
# БРАНДИРАНЕ
# =====================================

st.divider()

st.caption(
    t["footer"]
)
