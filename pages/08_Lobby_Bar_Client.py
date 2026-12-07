"""Hayashi SPA & Fitness staff calendar and booking operations."""
import os
from datetime import date, time
from pathlib import Path
import base64
import streamlit as st
from database.db import get_connection

st.set_page_config(page_title='Спа и Фитнес',page_icon='💆',layout='wide')
background=Path('assets/спа.фитнес.jpg')
if background.is_file():
    bg=base64.b64encode(background.read_bytes()).decode('ascii')
    st.markdown(f'''<style>.stApp {{background:linear-gradient(rgba(5,8,13,.65),rgba(5,8,13,.82)),url("data:image/jpeg;base64,{bg}") center / cover fixed no-repeat;}}
    [data-testid="stVerticalBlockBorderWrapper"] {{background:rgba(9,16,24,.86);border:1px solid #a88b56;border-radius:12px;}}
    h1,h2,h3,p,label {{color:#f4e4c1!important}}</style>''',unsafe_allow_html=True)
if not st.session_state.get('spa_staff_auth',False):
    st.title('💆 SPA и Фитнес · Вход')
    pwd=st.text_input('Парола',type='password')
    if st.button('Вход'):
        if pwd==os.environ.get('SPA_STAFF_PASSWORD','spa2026'):
            st.session_state.spa_staff_auth=True;st.rerun()
        st.error('Невалидна парола')
    st.stop()

def read(query,params=()):
    conn=get_connection();cur=conn.cursor()
    try:cur.execute(query,params);return cur.fetchall()
    finally:cur.close();conn.close()

def change_appointment(appointment_id,new_status):
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('''SELECT spa_request_id,status FROM spa_appointments WHERE id=%s FOR UPDATE''',(appointment_id,))
        row=cur.fetchone()
        if not row:raise ValueError('Липсва резервация.')
        request_id,old=row
        allowed={'NEW':('CONFIRMED','CANCELLED'),'CONFIRMED':('COMPLETED','CANCELLED')}
        if new_status not in allowed.get(old,()):raise ValueError('Невалиден преход на статус.')
        cur.execute('''UPDATE spa_appointments SET status=%s,updated_at=now() WHERE id=%s''',(new_status,appointment_id))
        if request_id:
            cur.execute('''UPDATE spa_requests SET request_status=%s,updated_at=now(),
               completed_at=CASE WHEN %s='COMPLETED' THEN now() ELSE NULL END
               WHERE id=%s''',(new_status,new_status,request_id))
            if new_status=='COMPLETED':
                cur.execute('''INSERT INTO room_charges
                 (room_id,source_type,source_id,source_key,description,quantity,unit_price,total_amount,charge_status)
                 SELECT room_id,'SPA',id,'SPA:'||id::text,service_name,1,total_amount,total_amount,'OPEN'
                 FROM spa_requests WHERE id=%s
                 ON CONFLICT(source_key) DO NOTHING''',(request_id,))
        conn.commit()
    except Exception:conn.rollback();raise
    finally:cur.close();conn.close()

st.title('💆 HAYASHI · Спа и Фитнес')
from hotel_alerts import bell
bell('SPA')
if st.button('🚪 Изход'):
    st.session_state.spa_staff_auth=False;st.rerun()
tab_calendar,tab_requests,tab_relax,tab_archive,tab_bills=st.tabs(['📅 Масажи · календар','📋 SPA заявки','🧘 Релакс и фитнес','✅ Приключени','🧾 Напускане Сметка по стаи'])
with tab_calendar:
    day=st.date_input('Избери ден',date.today(),key='spa_staff_calendar_day')
    try:
        rows=read('''SELECT a.id,r.room_number,c.name,a.start_time,a.end_time,a.status,a.price_snapshot
          FROM spa_appointments a JOIN hotel_rooms r ON r.id=a.room_id
          JOIN spa_service_catalog c ON c.id=a.service_id
          WHERE a.appointment_date=%s ORDER BY a.start_time''',(day,))
        if not rows:st.info('Няма масажи за този ден.')
        for aid,room,name,start,end,status,price in rows:
            with st.container(border=True):
                st.subheader(f'🕒 {start:%H:%M}–{end:%H:%M} · Стая {room}')
                st.write(f'{name} · €{price:.2f} · **{status}**')
                if status=='NEW' and st.button('✅ Потвърди',key=f'confirm_{aid}'):
                    change_appointment(aid,'CONFIRMED');st.rerun()
                if status=='CONFIRMED':
                    a,b=st.columns(2)
                    if a.button('✅ Процедурата е приключена',key=f'finish_{aid}'):
                        change_appointment(aid,'COMPLETED');st.rerun()
                    if b.button('❌ Откажи',key=f'cancel_{aid}'):
                        change_appointment(aid,'CANCELLED');st.rerun()
    except Exception as e:st.error(str(e))
with tab_requests:
    try:
        rows=read('''SELECT s.id,r.room_number,s.service_name,s.request_status,s.reservation_date,s.reservation_time,s.total_amount
           FROM spa_requests s JOIN hotel_rooms r ON r.id=s.room_id
           WHERE s.request_status NOT IN ('COMPLETED','CANCELLED') ORDER BY s.created_at DESC''')
        for rid,room,name,status,day,hour,price in rows:
            st.write(f'Стая {room} · #{rid} · {name} · {day or "—"} {hour or ""} · €{price or 0} · {status}')
        if not rows:st.info('Няма активни SPA заявки.')
        st.caption('Промяната на статусите за календарните резервации е в раздел „Масажи · календар“.')
    except Exception as e:st.error(str(e))
with tab_relax:
    day=st.date_input('Дата на посещенията',date.today(),key='relax_staff_day')
    try:
        rows=read('''SELECT d.id,r.room_number,d.status FROM relax_day_reservations d
          JOIN hotel_rooms r ON r.id=d.room_id WHERE d.visit_date=%s ORDER BY r.room_number''',(day,))
        for rid,room,status in rows:
            st.write(f'🧘 Стая {room} · {status}')
            if status=='NEW' and st.button('✅ Потвърди релакс',key=f'relax_{rid}'):
                conn=get_connection();cur=conn.cursor()
                try:
                    cur.execute("UPDATE relax_day_reservations SET status='CONFIRMED' WHERE id=%s AND status='NEW'",(rid,));conn.commit()
                except Exception:conn.rollback();raise
                finally:cur.close();conn.close()
                st.rerun()
        if not rows:st.info('Няма релакс заявки.')
    except Exception as e:st.error(str(e))
    st.markdown('#### 🏋️ Фитнес · потвърдени дни')
    try:
        rows=read('''SELECT r.room_number,f.service_date FROM fitness_day_reservations f
          JOIN hotel_stays s ON s.id=f.stay_id JOIN hotel_rooms r ON r.id=s.room_id
          WHERE s.ended_at IS NULL AND f.service_date=%s ORDER BY r.room_number''',(day,))
        for room,visit in rows:st.write(f'Стая {room} · {visit:%d.%m.%Y}')
        if not rows:st.info('Няма потвърдени фитнес посещения.')
    except Exception:st.caption('Фитнес комплиментите ще се показват след активиране на модула „Настаняване“.')
with tab_archive:
    try:
        rows=read('''SELECT r.room_number,s.service_name,s.completed_at,s.total_amount,s.request_status
         FROM spa_requests s JOIN hotel_rooms r ON r.id=s.room_id
         WHERE s.request_status IN ('COMPLETED','CANCELLED') ORDER BY s.created_at DESC LIMIT 500''')
        for room,name,finished,price,status in rows:st.write(f'Стая {room} · {name} · {status} · €{price or 0} · {finished or "—"}')
        if not rows:st.info('Няма приключени процедури.')
    except Exception as e:st.error(str(e))
with tab_bills:
    try:
        rows=read('''SELECT r.room_number,c.description,c.total_amount,c.charge_status
           FROM room_charges c JOIN hotel_rooms r ON r.id=c.room_id
           WHERE c.source_type='SPA' ORDER BY c.created_at DESC LIMIT 500''')
        for room,name,price,status in rows:st.write(f'Стая {room} · {name} · €{price or 0} · {status}')
        if not rows:st.info('Няма SPA начисления.')
    except Exception as e:st.error(str(e))
