"""Atomic booking of distinct massage times for several people."""
from datetime import datetime,timedelta,time,date
from database.db import get_connection

def book_group_massage(room_number,selections):
    if not 2<=len(selections)<=6:raise ValueError('Избери от 2 до 6 души.')
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('SELECT id FROM hotel_rooms WHERE room_number=%s::text AND is_active=TRUE',(str(room_number),))
        room=cur.fetchone()
        if not room:raise ValueError('Стаята не е активна.')
        room_id=room[0]
        cur.execute('INSERT INTO spa_booking_groups(room_id) VALUES(%s) RETURNING id',(room_id,))
        group_id=cur.fetchone()[0]
        intervals=[];bookings=[]
        for index,(service_id,day,start) in enumerate(selections):
            if not isinstance(day,date) or not isinstance(start,time):raise ValueError('Невалидни дата или час.')
            cur.execute('SELECT name,duration_minutes,price_eur FROM spa_service_catalog WHERE id=%s AND active=TRUE',(service_id,))
            service=cur.fetchone()
            if not service:raise ValueError('Невалиден масаж.')
            name,duration,price=service
            begin=datetime.combine(day,start);end=begin+timedelta(minutes=duration)
            if begin<=datetime.now() or end.date()!=day or end.time()>time(19,0) or start<time(9,0):
                raise ValueError('Часът е извън работното време.')
            if any(begin<other_end and end>other_start for other_start,other_end in intervals):
                raise ValueError('Избраните часове на посетителите се застъпват.')
            intervals.append((begin,end))
            cur.execute('''INSERT INTO spa_requests(room_id,service_name,guest_message,request_status,
                reservation_date,reservation_time,duration_minutes,total_amount)
                VALUES(%s,%s,%s,'NEW',%s,%s,%s,%s) RETURNING id''',
                (room_id,name,f'Група #{group_id} · посетител {index+1}',day,start,duration,price))
            req_id=cur.fetchone()[0]
            cur.execute('''INSERT INTO spa_appointments(room_id,service_id,appointment_date,start_time,end_time,
                guest_message,price_snapshot,spa_request_id,booking_group_id)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id''',
                (room_id,service_id,day,start,end.time(),f'Група #{group_id} · посетител {index+1}',price,req_id,group_id))
            bookings.append(cur.fetchone()[0])
        conn.commit();return bookings
    except Exception:
        conn.rollback();raise
    finally:cur.close();conn.close()
