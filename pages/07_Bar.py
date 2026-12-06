"""Casa Bala read-only finance and operations dashboard for Hayashi Room Service.

The kitchen and reception own order status changes. This dashboard never writes orders.
"""
from datetime import datetime, timedelta, time, date
from io import BytesIO
from zoneinfo import ZoneInfo
from html import escape
import calendar

import pandas as pd
import streamlit as st
from database.db import get_connection

st.set_page_config(page_title="Admin · Casa Bala", page_icon="📊", layout="wide")
st.markdown("""
<style>
.stApp {background: radial-gradient(circle at top,#231c13 0%,#090d14 58%,#05070b 100%);color:#f4e4bf}
[data-testid="stHeader"]{background:transparent}
.block-container{max-width:1450px;padding-top:1rem}
h1,h2,h3{color:#f6d778!important}
[data-testid="stMetric"], [data-testid="stVerticalBlockBorderWrapper"]{
 background:rgba(16,24,36,.88);border:1px solid rgba(212,175,55,.35);border-radius:14px;padding:10px}
.cb-active{border-left:6px solid #ffba54;background:#332718;padding:12px;border-radius:10px;margin:8px 0}
.cb-ready{border-left:6px solid #42cc86;background:#103c30;padding:12px;border-radius:10px;margin:8px 0}
.cb-room{font-size:24px;font-weight:850;color:#f7d16e}
</style>
""", unsafe_allow_html=True)

# Keep the existing bar-panel password and independent session login.
BAR_PASSWORD = "bar2026"
if "bar_auth" not in st.session_state:
    st.session_state.bar_auth = False
if not st.session_state.bar_auth:
    st.title("🔐 Admin · Casa Bala")
    password = st.text_input("Парола", type="password", key="cb_password")
    if st.button("Вход", type="primary"):
        if password == BAR_PASSWORD:
            st.session_state.bar_auth = True
            st.rerun()
        else:
            st.error("Невалидна парола.")
    st.stop()

SOFIA = ZoneInfo("Europe/Sofia")
UTC = ZoneInfo("UTC")
STATUS_BG = {
    "NEW": "🔴 Нова", "PREPARING": "🟡 В подготовка",
    "READY": "🟢 Готова от Casa Bala", "DELIVERING": "🚚 Доставя се",
    "COMPLETED": "✅ Приключена", "CANCELLED": "❌ Отказана",
}


def local_dt(value):
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(SOFIA)


def fmt_dt(value):
    converted = local_dt(value)
    return converted.strftime("%d.%m.%Y %H:%M") if converted else ""


def get_orders():
    """Read the full order history. Never use 24h cutoff for archived records."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT o.id, r.room_number, o.created_at, o.updated_at,
                   o.completed_at, COALESCE(o.order_status,'NEW'),
                   COALESCE(o.total_amount,0),
                   i.id, i.item_name, COALESCE(i.quantity,0),
                   COALESCE(i.unit_price,0), COALESCE(i.item_status,'NEW'),
                   COALESCE(i.notes,'')
            FROM room_service_orders o
            JOIN hotel_rooms r ON r.id = o.room_id
            LEFT JOIN room_service_order_items i ON i.order_id = o.id
            ORDER BY o.created_at DESC, o.id DESC, i.id
        """)
        rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    orders = {}
    for row in rows:
        oid = row[0]
        if oid not in orders:
            orders[oid] = dict(id=oid, room=str(row[1]), created=row[2],
                               updated=row[3], completed=row[4],
                               status=str(row[5]).upper(), total=float(row[6]), items=[])
        if row[7] is not None:
            orders[oid]['items'].append(dict(id=row[7], name=row[8],
                qty=int(row[9]), price=float(row[10]), status=str(row[11]).upper(),
                notes=row[12]))
    return list(orders.values())


def status_label(status):
    return STATUS_BG.get(status, status)


def order_card(order, show_items=True):
    with st.container(border=True):
        left, right = st.columns([4, 2])
        with left:
            st.markdown(f'<div class="cb-room">🛎️ Стая {escape(order["room"])} · Поръчка #{order["id"]}</div>', unsafe_allow_html=True)
            st.caption(f'Постъпила: {fmt_dt(order["created"])}')
        with right:
            st.metric("Стойност", f'€ {order["total"]:,.2f}')
            st.write(status_label(order['status']))
        if show_items:
            for item in order['items']:
                st.write(f'• {item["name"]} × {item["qty"]} · € {item["price"] * item["qty"]:.2f} · {status_label(item["status"])}')
                if item['notes']:
                    st.caption(f'📝 {item["notes"]}')
        if order['status'] == 'READY':
            st.success('Casa Bala е приключила подготовката. Очаква доставка/приключване от рецепция.')


def last_month(today):
    first_this = today.replace(day=1)
    end_prev = first_this - timedelta(days=1)
    return end_prev.replace(day=1), end_prev


def excel_data(orders):
    """Exactly the filtered orders and their items, with financial subtotal."""
    order_rows = []
    item_rows = []
    for order in orders:
        order_rows.append({"Поръчка №":order['id'], "Стая":order['room'],
            "Дата и час":fmt_dt(order['created']), "Статус":status_label(order['status']),
            "Приключена на":fmt_dt(order['completed']), "Сума EUR":order['total']})
        for item in order['items']:
            item_rows.append({"Поръчка №":order['id'],"Стая":order['room'],
                "Дата и час":fmt_dt(order['created']),"Артикул":item['name'],
                "Количество":item['qty'],"Ед. цена EUR":item['price'],
                "Общо EUR":item['qty']*item['price'],"Статус":status_label(item['status']),
                "Бележки":item['notes']})
    order_rows.append({"Поръчка №":"СУБТОТАЛ", "Сума EUR":sum(o['total'] for o in orders)})
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        pd.DataFrame(order_rows,columns=["Поръчка №","Стая","Дата и час","Статус","Приключена на","Сума EUR"]).to_excel(writer,index=False,sheet_name="Поръчки")
        pd.DataFrame(item_rows,columns=["Поръчка №","Стая","Дата и час","Артикул","Количество","Ед. цена EUR","Общо EUR","Статус","Бележки"]).to_excel(writer,index=False,sheet_name="Артикули")
        for sheet in writer.book:
            sheet.freeze_panes = 'A2'
            sheet.auto_filter.ref = sheet.dimensions
            for col in sheet.columns:
                letter = col[0].column_letter
                sheet.column_dimensions[letter].width = min(42,max(14,max(len(str(cell.value or '')) for cell in col)+2))
    return output.getvalue()


header, exit_col = st.columns([7,1])
header.title('📊 Admin · Casa Bala')
from hotel_alerts import bell
bell('CASA_BALA')
header.caption('Hayashi Residence · Room Service · оперативни статуси и финансови справки')
if exit_col.button('🚪 Изход'):
    st.session_state.bar_auth = False
    st.rerun()

@st.fragment(run_every='30s')
def live_overview():
    try:
        orders = get_orders()
    except Exception as error:
        st.error(f'Грешка при четене от Neon: {error}')
        return
    active = [o for o in orders if o['status'] in ('NEW','PREPARING')]
    ready = [o for o in orders if o['status'] == 'READY']
    completed = [o for o in orders if o['status'] == 'COMPLETED']
    a,b,c,d = st.columns(4)
    a.metric('🔴 Активни',len(active))
    b.metric('🟢 Готови от Casa Bala',len(ready))
    c.metric('✅ Приключени',len(completed))
    d.metric('💶 Приключен оборот',f'€ {sum(o["total"] for o in completed):,.2f}')
    st.caption('Оборотът тук е стойността на приключените поръчки, не потвърдено плащане.')
    st.markdown('### 🔴 Активни поръчки · само наблюдение')
    if not active:
        st.info('Няма активни поръчки.')
    for order in active:
        order_card(order)
    st.markdown('### 🟢 Готови от Casa Bala · чакат доставяне')
    if not ready:
        st.info('Няма поръчки със статус READY.')
    for order in ready:
        order_card(order)


view = st.radio('Раздел', ['📡 Жив статус','🧾 Сметки по стаи · 24 часа','📚 Постоянен архив и оборот'],horizontal=True)
if view == '📡 Жив статус':
    live_overview()
else:
    try:
        orders = get_orders()
    except Exception as error:
        st.error(f'Грешка при четене от Neon: {error}')
        st.stop()
    now = datetime.now(SOFIA)
    if view == '🧾 Сметки по стаи · 24 часа':
        st.subheader('🧾 Сметки по стаи · последните 24 часа')
        st.caption('24-часовият прозорец важи само за този изглед. Данните не се изтриват от Neon.')
        recent = [o for o in orders if local_dt(o['created']) and local_dt(o['created']) >= now-timedelta(hours=24)]
        rooms = sorted(set(o['room'] for o in recent))
        if not rooms:
            st.info('Няма поръчки през последните 24 часа.')
        for room in rooms:
            group = [o for o in recent if o['room'] == room]
            with st.expander(f'🏨 Стая {room} · {len(group)} поръчки · € {sum(o["total"] for o in group):,.2f}',expanded=True):
                for order in group:
                    order_card(order)
    else:
        st.subheader('📚 Постоянен архив · история и финансови справки')
        st.caption('Историята се чете от Neon без ограничение от 24 часа. Няма автоматично изтриване.')
        today = now.date()
        prev_start, prev_end = last_month(today)
        period = st.selectbox('Период',['Текущ месец','Изминал месец','Последни 7 дни','Последни 30 дни','Цялата история','По избор'])
        if period == 'Текущ месец':
            start,end = today.replace(day=1),today
        elif period == 'Изминал месец':
            start,end = prev_start,prev_end
        elif period == 'Последни 7 дни':
            start,end = today-timedelta(days=6),today
        elif period == 'Последни 30 дни':
            start,end = today-timedelta(days=29),today
        elif period == 'Цялата история':
            start,end = date.min,date.max
        else:
            start,end = st.date_input('От дата',today.replace(day=1)),st.date_input('До дата',today)
        if start > end:
            st.warning('Началната дата трябва да е преди крайната.')
            st.stop()
        c1,c2,c3 = st.columns([2,2,3])
        rooms = sorted({o['room'] for o in orders})
        chosen_rooms = c1.multiselect('Стаи',rooms,default=[])
        chosen_statuses = c2.multiselect('Статус',list(STATUS_BG),default=[] ,format_func=status_label)
        query = c3.text_input('🔎 Търси номер на поръчка, стая или артикул').strip().casefold()
        filtered = []
        for order in orders:
            created = local_dt(order['created'])
            if not created or not (start <= created.date() <= end):
                continue
            if chosen_rooms and order['room'] not in chosen_rooms:
                continue
            if chosen_statuses and order['status'] not in chosen_statuses:
                continue
            haystack = ' '.join([str(order['id']),order['room']]+[i['name'] for i in order['items']]).casefold()
            if query and query not in haystack:
                continue
            filtered.append(order)
        subtotal = sum(o['total'] for o in filtered)
        finalized = sum(o['total'] for o in filtered if o['status'] == 'COMPLETED')
        x,y,z = st.columns(3)
        x.metric('Поръчки в справката',len(filtered))
        y.metric('Субтотал · всички избрани',f'€ {subtotal:,.2f}')
        z.metric('Приключен оборот · избрани',f'€ {finalized:,.2f}')
        st.caption('Субтоталът включва всички избрани статуси, включително неприключени или отказани. За финансов оборот използвай „Приключен оборот“. Това не е отчет за получени плащания.')
        display = pd.DataFrame([{
            '№':o['id'],'Дата и час':fmt_dt(o['created']), 'Стая':o['room'],
            'Статус':status_label(o['status']), 'Сума €':round(o['total'],2),
            'Артикули':', '.join(f'{i["name"]} ×{i["qty"]}' for i in o['items'])
        } for o in filtered],columns=['№','Дата и час','Стая','Статус','Сума €','Артикули'])
        st.dataframe(display,hide_index=True,use_container_width=True)
        if filtered:
            try:
                st.download_button('📥 Изтегли филтрираната справка в Excel',
                    data=excel_data(filtered),file_name='Casa_Bala_Room_Service_report.xlsx',
                    mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                    type='primary',use_container_width=True)
            except ImportError:
                st.error('За Excel експорта добави openpyxl в requirements.txt.')
            with st.expander('🔍 Детайли на поръчките'):
                for order in filtered:
                    order_card(order)
        else:
            st.info('Няма поръчки по избраните филтри.')

st.caption('Powered by HMITSEVAPPS')
