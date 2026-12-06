"""Dedicated Spa & Fitness operations; replaces the unused Lobby Bar client page."""
from datetime import datetime, timedelta, date, time
from zoneinfo import ZoneInfo
from html import escape
from pathlib import Path
import base64
import mimetypes
import streamlit as st
import os
from database.db import get_connection

st.set_page_config(page_title='Спа и Фитнес',page_icon='💆',layout='wide',initial_sidebar_state='collapsed')
SPA_BACKGROUND = Path('assets') / 'спа.фитнес.jpg'
spa_bg = base64.b64encode(SPA_BACKGROUND.read_bytes()).decode('ascii') if SPA_BACKGROUND.is_file() else ''
if not spa_bg:
    st.warning('Липсва фонът assets/спа.фитнес.jpg')
st.markdown(f'''<style>
.stApp{{background:linear-gradient(rgba(4,6,10,.57),rgba(4,6,10,.75)),url("data:image/jpeg;base64,{spa_bg}") center center / cover fixed no-repeat;background-color:#080b10;color:#f4e7cb}}
h1,h2,h3{{color:#f5d37b!important}}
[data-testid="stVerticalBlockBorderWrapper"],[data-testid="stMetric"]{{background:rgba(13,21,33,.85);border:1px solid #8b703e;border-radius:14px;padding:10px}}
@keyframes spaBell{{0%,100%{{transform:rotate(0)}}20%{{transform:rotate(18deg)}}40%{{transform:rotate(-16deg)}}60%{{transform:rotate(10deg)}}}}
.spa-bell{{font-size:44px;display:inline-block;animation:spaBell .85s infinite}}
</style>''',unsafe_allow_html=True)

# Independent staff access; change to environment secret before public production use.
SPA_PASSWORD=os.environ.get('SPA_STAFF_PASSWORD','spa2026')
if not st.session_state.get('spa_staff_auth',False):
    st.title('💆 Спа и Фитнес · Вход')
    pwd=st.text_input('Парола',type='password')
    if st.button('Вход',type='primary'):
        if pwd == SPA_PASSWORD:
            st.session_state.spa_staff_auth=True
            st.rerun()
        else:
            st.error('Невалидна парола.')
    st.stop()

TZ=ZoneInfo('Europe/Sofia')
def fmt(dt):
    if dt is None:return '—'
    if dt.tzinfo is not None:dt=dt.astimezone(TZ)
    return dt.strftime('%d.%m.%Y %H:%M')

def read_requests():
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('''SELECT s.id, s.room_id, r.room_number, s.service_name,
          s.guest_message, s.request_status, s.created_at, s.reservation_date,
          s.reservation_time, s.duration_minutes, s.total_amount, s.completed_at
          FROM spa_requests s JOIN hotel_rooms r ON r.id=s.room_id
          ORDER BY s.created_at DESC,s.id DESC''')
        return [dict(zip(('id','room_id','room','service','message','status','created',
              'date','time','duration','amount','completed'),row)) for row in cur.fetchall()]
    finally:cur.close();conn.close()

def save_request(req, status, when_date, when_time, duration, amount):
    allowed=('NEW','CONTACTED','CONFIRMED','COMPLETED','CANCELLED')
    if status not in allowed:raise ValueError('Невалиден статус')
    if status in ('CONFIRMED','COMPLETED') and amount<=0:
        raise ValueError('Въведете положителна цена за потвърждение/приключване.')
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('SELECT request_status FROM spa_requests WHERE id=%s FOR UPDATE',(req['id'],))
        row=cur.fetchone()
        if not row:raise ValueError('Заявката не съществува.')
        if row[0] in ('COMPLETED','CANCELLED'):
            raise ValueError('Приключена или отказана заявка не може да се редактира.')
        if status=='CONFIRMED':
            cur.execute('''SELECT id FROM spa_requests WHERE reservation_date=%s
                AND reservation_time=%s AND request_status='CONFIRMED' AND id<>%s LIMIT 1''',
                (when_date,when_time,req['id']))
            if cur.fetchone():raise ValueError('Избраният час вече е резервиран.')
        cur.execute('''UPDATE spa_requests SET request_status=%s, reservation_date=%s,
           reservation_time=%s,duration_minutes=%s,total_amount=%s,
           completed_at=CASE WHEN %s='COMPLETED' THEN CURRENT_TIMESTAMP ELSE NULL END,
           updated_at=CURRENT_TIMESTAMP WHERE id=%s''',
           (status,when_date,when_time,duration,amount,status,req['id']))
        if status=='COMPLETED':
            # The charge is created once, at completion, and never reopens a posted bill.
            cur.execute('''INSERT INTO room_charges
              (room_id,source_type,source_id,source_item_id,source_key,description,
               quantity,unit_price,total_amount,charge_status,created_at,updated_at)
              VALUES (%s,'SPA',%s,NULL,%s,%s,1,%s,%s,'OPEN',CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)
              ON CONFLICT (source_key) DO UPDATE SET
                description=EXCLUDED.description,unit_price=EXCLUDED.unit_price,
                total_amount=EXCLUDED.total_amount,updated_at=CURRENT_TIMESTAMP
              WHERE room_charges.charge_status='OPEN' ''',
              (req['room_id'],req['id'],f'SPA:{req["id"]}',req['service'],amount,amount))
        if status=='CANCELLED':
            cur.execute('''UPDATE room_charges SET charge_status='CANCELLED',updated_at=now()
                WHERE source_key=%s AND charge_status='OPEN' ''',(f'SPA:{req["id"]}',))
        conn.commit()
    except Exception:
        conn.rollback();raise
    finally:cur.close();conn.close()


def request_card(r, editable=False):
    with st.container(border=True):
        a,b=st.columns([4,2]);a.subheader(f'🛎️ Стая {r["room"]} · #{r["id"]}')
        a.write(f'**{r["service"]}**');a.caption(f'Създадена: {fmt(r["created"])}')
        b.write(f'**Статус:** {r["status"]}');b.metric('Цена',f'€ {float(r["amount"] or 0):.2f}')
        if r['message']:st.info(r['message'])
        st.caption(f'Резервация: {r["date"] or "—"} {r["time"] or ""} · {r["duration"] or 60} мин.')
        if editable:
            with st.form(f'spa_manage_{r["id"]}'):
                statuses=['NEW','CONTACTED','CONFIRMED','COMPLETED','CANCELLED']
                status=st.selectbox('Статус',statuses,index=statuses.index(r['status']) if r['status'] in statuses else 0)
                c1,c2,c3=st.columns(3)
                dt=c1.date_input('Дата',value=r['date'] or date.today())
                options=[time(h,0) for h in range(9,20)]
                tm=c2.selectbox('Час',options,index=options.index(r['time']) if r['time'] in options else 0,format_func=lambda v:v.strftime('%H:%M'))
                duration=c3.selectbox('Продължителност', [30,60,90,120],index=[30,60,90,120].index(r['duration']) if r['duration'] in (30,60,90,120) else 1)
                amount=st.number_input('Цена €',min_value=0.0,value=float(r['amount'] or 0),step=1.0,format='%.2f')
                if st.form_submit_button('💾 Запази заявката',type='primary'):
                    try:
                        save_request(r,status,dt,tm,duration,amount)
                        st.success('Статусът е записан. При COMPLETED сумата влиза в сметките по стаи.')
                        st.rerun()
                    except Exception as e:st.error(str(e))

header,exit_col=st.columns([6,1]);header.title('💆 Спа и Фитнес')
if exit_col.button('🚪 Изход'):
    st.session_state.spa_staff_auth=False;st.rerun()
try:rows=read_requests()
except Exception as e:
    st.error(f'Грешка при зареждане от Neon: {e}');st.stop()
active=[r for r in rows if r['status'] not in ('COMPLETED','CANCELLED')]
completed=[r for r in rows if r['status']=='COMPLETED']
new_count=sum(r['status']=='NEW' for r in active)
a,b,c=st.columns(3);a.metric('Активни заявки',len(active));b.metric('Приключени',len(completed));c.metric('Сума приключени',f'€ {sum(float(r["amount"] or 0) for r in completed):.2f}')
if new_count:st.markdown(f'<span class="spa-bell">🔔</span> **{new_count} нови заявки**',unsafe_allow_html=True)
view=st.radio('Раздел',['📋 Активни заявки','📅 SPA календар','🧾 Сметки по стаи','✅ Приключени · архив'],horizontal=True)
if view=='📋 Активни заявки':
    if not active:st.info('Няма активни заявки.')
    for r in active:request_card(r,editable=True)
elif view=='📅 SPA календар':
    chosen=st.date_input('Дата',date.today())
    booked=[r for r in active if r['date']==chosen and r['status']=='CONFIRMED']
    if not booked:st.success('Няма потвърдени резервации за датата.')
    for r in sorted(booked,key=lambda x:x['time'] or time.min):request_card(r)
elif view=='🧾 Сметки по стаи':
    st.caption('Визуализация на SPA/Фитнес заявки и начисления. Потвърждаването на хотелската сметка остава в Reception.')
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('''SELECT r.room_number,c.source_id,c.description,c.total_amount,c.charge_status,c.created_at
          FROM room_charges c JOIN hotel_rooms r ON r.id=c.room_id
          WHERE c.source_type='SPA' ORDER BY r.room_number,c.created_at DESC''')
        charges=cur.fetchall()
    finally:cur.close();conn.close()
    by_room={}
    for row in charges:by_room.setdefault(str(row[0]),[]).append(row)
    if not by_room:st.info('Няма начислени SPA услуги.')
    for room,group in by_room.items():
        with st.expander(f'🏨 Стая {room} · € {sum(float(x[3] or 0) for x in group):.2f}',expanded=True):
            for row in group:st.write(f'#{row[1]} · {row[2]} · € {float(row[3] or 0):.2f} · {row[4]} · {fmt(row[5])}')
else:
    search=st.text_input('🔎 Търси стая, заявка или процедура').casefold().strip()
    archived=[r for r in rows if r['status'] in ('COMPLETED','CANCELLED') and
              (not search or search in f'{r["room"]} {r["id"]} {r["service"]}'.casefold())]
    st.metric('Архивирани заявки',len(archived))
    if not archived:st.info('Няма съвпадения.')
    for r in archived:request_card(r)
st.caption('Powered by HMITSEVAPPS')
