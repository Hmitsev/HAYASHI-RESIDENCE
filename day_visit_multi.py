"""Per-person paid or complimentary fitness/relax bookings, atomic with room charges."""
from datetime import date
from decimal import Decimal
from database.db import get_connection
PRICES={'FITNESS':Decimal('10.00'),'RELAX':Decimal('40.00')}
def day_visit(room_number,service,day,people_count=1):
    if service not in PRICES or not isinstance(day,date) or day<date.today() or not isinstance(people_count,int) or not 1<=people_count<=20:
        raise ValueError('Невалидна дата, услуга или брой посетители.')
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('''SELECT s.id,s.room_id FROM hotel_stays s JOIN hotel_rooms r ON r.id=s.room_id
            WHERE r.room_number=%s::text AND s.ended_at IS NULL FOR UPDATE OF s''',(str(room_number),))
        stay=cur.fetchone()
        if not stay:raise ValueError('Няма активно настаняване.')
        sid,rid=stay
        cur.execute('''SELECT 1 FROM stay_compliments WHERE stay_id=%s AND service=ANY(%s) AND service_date=%s''',
                    (sid,['RELAX','SPA'] if service=='RELAX' else ['FITNESS'],day))
        gift=cur.fetchone() is not None
        total=Decimal('0') if gift else PRICES[service]*people_count
        cur.execute('''INSERT INTO hotel_day_visits(stay_id,room_id,service,visit_date,price_eur,complimentary,people_count)
            VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(stay_id,service,visit_date) DO NOTHING RETURNING id''',
            (sid,rid,service,day,total,gift,people_count))
        result=cur.fetchone()
        if not result:raise ValueError('За този ден вече има резервация.')
        vid=result[0]
        if service=='RELAX':
            cur.execute('''INSERT INTO relax_day_reservations(room_id,visit_date) VALUES(%s,%s)
                ON CONFLICT(room_id,visit_date) DO NOTHING''',(rid,day))
        else:
            cur.execute('''INSERT INTO fitness_day_reservations(stay_id,service_date) VALUES(%s,%s)
                ON CONFLICT(stay_id,service_date) DO NOTHING''',(sid,day))
        cur.execute('''INSERT INTO room_charges(room_id,stay_id,complimentary,source_type,source_id,
            source_key,description,quantity,unit_price,total_amount,charge_status)
            VALUES(%s,%s,%s,'ACTIVITY',%s,%s,%s,%s,%s,%s,'OPEN')''',
            (rid,sid,gift,vid,f'DAYVISIT:{vid}',f'{service} · {day:%d.%m.%Y} · {people_count} човека'+(' · КОМПЛИМЕНТ' if gift else ''),people_count,PRICES[service],total))
        conn.commit();return total,gift
    except Exception:conn.rollback();raise
    finally:cur.close();conn.close()
