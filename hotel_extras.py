"""Transactional HAYASHI extras. Prices and complimentary decisions are snapshotted."""
from datetime import date
from decimal import Decimal
from database.db import get_connection

DAY_PRICES={'FITNESS':Decimal('10.00'),'RELAX':Decimal('40.00')}

def stay_for_room(room_number):
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('''SELECT s.id,s.room_id FROM hotel_stays s JOIN hotel_rooms r ON r.id=s.room_id
            WHERE r.room_number=%s::text AND r.is_active=TRUE AND s.ended_at IS NULL''',(str(room_number),))
        return cur.fetchone()
    finally:cur.close();conn.close()

def included_days(stay_id,service):
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('SELECT service_date FROM stay_compliments WHERE stay_id=%s AND service=%s ORDER BY service_date',(stay_id,service))
        return [r[0] for r in cur.fetchall()]
    finally:cur.close();conn.close()

def day_visit(room_number,service,day):
    if service not in DAY_PRICES or not isinstance(day,date) or day<date.today():
        raise ValueError('Невалидна услуга или дата.')
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('''SELECT s.id,s.room_id FROM hotel_stays s JOIN hotel_rooms r ON r.id=s.room_id
             WHERE r.room_number=%s::text AND s.ended_at IS NULL FOR UPDATE OF s''',(str(room_number),))
        stay=cur.fetchone()
        if not stay:raise ValueError('Няма активно настаняване.')
        sid,rid=stay
        cur.execute('SELECT 1 FROM stay_compliments WHERE stay_id=%s AND service=%s AND service_date=%s',(sid,service,day))
        gift=cur.fetchone() is not None
        if service=='RELAX' and not gift:
            cur.execute("SELECT 1 FROM stay_compliments WHERE stay_id=%s AND service='SPA' AND service_date=%s",(sid,day))
            gift=cur.fetchone() is not None
        price=Decimal('0') if gift else DAY_PRICES[service]
        cur.execute('''INSERT INTO hotel_day_visits(stay_id,room_id,service,visit_date,price_eur,complimentary)
            VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT(stay_id,service,visit_date) DO NOTHING RETURNING id''',
            (sid,rid,service,day,price,gift))
        row=cur.fetchone()
        if not row:raise ValueError('Вече има записано посещение за този ден.')
        vid=row[0]
        if service=='RELAX':
            cur.execute('''INSERT INTO relax_day_reservations(room_id,visit_date)
                VALUES(%s,%s) ON CONFLICT(room_id,visit_date) DO NOTHING''',(rid,day))
        if service=='FITNESS':
            cur.execute('''INSERT INTO fitness_day_reservations(stay_id,service_date)
                VALUES(%s,%s) ON CONFLICT(stay_id,service_date) DO NOTHING''',(sid,day))
        cur.execute('''INSERT INTO room_charges(room_id,stay_id,complimentary,source_type,source_id,
             source_key,description,quantity,unit_price,total_amount,charge_status)
             VALUES(%s,%s,%s,'ACTIVITY',%s,%s,%s,1,%s,%s,'OPEN')''',
             (rid,sid,gift,vid,f'DAYVISIT:{vid}',f'{service} · {day:%d.%m.%Y}' + (' · КОМПЛИМЕНТ' if gift else ''),
              DAY_PRICES[service],price))
        conn.commit();return price,gift
    except Exception:conn.rollback();raise
    finally:cur.close();conn.close()

def minibar_for_room(room_number):
    stay=stay_for_room(room_number)
    if not stay:return None,[]
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('''SELECT p.id,p.name,s.quantity,s.price FROM hotel_minibar_room_stock s
            JOIN hotel_minibar_products p ON p.id=s.product_id
            WHERE s.stay_id=%s AND p.active=TRUE ORDER BY p.name''',(stay[0],))
        return stay[0],cur.fetchall()
    finally:cur.close();conn.close()

def confirm_minibar(room_number,product_id,quantity):
    if not isinstance(quantity,int) or quantity<1 or quantity>50:raise ValueError('Невалидно количество.')
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('''SELECT s.id,s.room_id FROM hotel_stays s JOIN hotel_rooms r ON r.id=s.room_id
            WHERE r.room_number=%s::text AND s.ended_at IS NULL FOR UPDATE OF s''',(str(room_number),))
        stay=cur.fetchone()
        if not stay:raise ValueError('Стаята няма активно настаняване.')
        sid,rid=stay
        cur.execute('''SELECT quantity,price FROM hotel_minibar_room_stock
            WHERE stay_id=%s AND product_id=%s FOR UPDATE''',(sid,product_id))
        stock=cur.fetchone()
        if not stock or stock[0]<quantity:raise ValueError('Недостатъчна наличност.')
        price=stock[1]
        if price<=0:raise ValueError('Цената не е зададена от администратора.')
        cur.execute('UPDATE hotel_minibar_room_stock SET quantity=quantity-%s WHERE stay_id=%s AND product_id=%s',
                    (quantity,sid,product_id))
        cur.execute('''INSERT INTO hotel_minibar_requests(stay_id,room_id,product_id,quantity,unit_price)
            VALUES(%s,%s,%s,%s,%s) RETURNING id''',(sid,rid,product_id,quantity,price))
        request_id=cur.fetchone()[0]
        cur.execute('SELECT name FROM hotel_minibar_products WHERE id=%s',(product_id,))
        name=cur.fetchone()[0]
        cur.execute('''INSERT INTO room_charges(room_id,stay_id,source_type,source_id,source_key,
           description,quantity,unit_price,total_amount,charge_status)
           VALUES(%s,%s,'MINIBAR',%s,%s,%s,%s,%s,%s,'OPEN')''',
           (rid,sid,request_id,f'MINIBAR_REQUEST:{request_id}',name,quantity,price,quantity*price))
        conn.commit();return request_id
    except Exception:conn.rollback();raise
    finally:cur.close();conn.close()
