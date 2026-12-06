from datetime import date
from database.db import get_connection

def active_stay(room_number):
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('''SELECT s.id,r.id FROM hotel_stays s JOIN hotel_rooms r ON r.id=s.room_id
                       WHERE r.room_number=%s::text AND s.ended_at IS NULL''',(str(room_number),))
        return cur.fetchone()
    finally:cur.close();conn.close()

def entitlements(room_number):
    stay=active_stay(room_number)
    if not stay:return None,{},False
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('SELECT service,service_date FROM stay_compliments WHERE stay_id=%s ORDER BY service_date',(stay[0],))
        days={key:[] for key in ('FITNESS','SPA','RELAX')}
        for service,day in cur.fetchall():days[service].append(day)
        cur.execute('SELECT is_complimentary FROM stay_room_service_policy WHERE stay_id=%s',(stay[0],))
        row=cur.fetchone()
        return stay[0],days,bool(row and row[0])
    finally:cur.close();conn.close()

def reserve_fitness(stay_id,day):
    if not isinstance(day,date):raise ValueError('Невалидна дата')
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('''INSERT INTO fitness_day_reservations(stay_id,service_date)
           SELECT %s,%s WHERE EXISTS(SELECT 1 FROM stay_compliments
             WHERE stay_id=%s AND service='FITNESS' AND service_date=%s)
           ON CONFLICT DO NOTHING RETURNING id''',(stay_id,day,stay_id,day))
        if cur.rowcount==0:
            cur.execute('SELECT id FROM fitness_day_reservations WHERE stay_id=%s AND service_date=%s',(stay_id,day))
            if not cur.fetchone():raise ValueError('Денят не е включен в пакета.')
        conn.commit()
    except Exception:conn.rollback();raise
    finally:cur.close();conn.close()
