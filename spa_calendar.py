"""Hayashi SPA booking helper. Catalog rows include category and description."""
from datetime import date, datetime, time, timedelta
from database.db import get_connection


def services():
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT id, name, duration_minutes, price_eur,
                   COALESCE(category, 'Други'), COALESCE(description, '')
            FROM spa_service_catalog
            WHERE active = TRUE
            ORDER BY category, name
        """)
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()


def slots(day, minutes):
    if day < date.today():
        return []
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT start_time, end_time FROM spa_appointments
            WHERE appointment_date = %s
              AND status IN ('NEW', 'CONFIRMED', 'COMPLETED')
        """, (day,))
        booked = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    start = datetime.combine(day, time(9, 0))
    closing = datetime.combine(day, time(19, 0))
    available = []
    while start + timedelta(minutes=minutes) <= closing:
        end = start + timedelta(minutes=minutes)
        occupied = any(start < datetime.combine(day, finish) and
                       end > datetime.combine(day, begin)
                       for begin, finish in booked)
        if day == date.today() and start <= datetime.now():
            occupied = True
        available.append((start.time(), end.time(), not occupied))
        start += timedelta(minutes=30)
    return available


def book_massage(room_number, service_id, day, start, guest_message=''):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id FROM hotel_rooms WHERE room_number=%s::text AND is_active=TRUE",
                    (str(room_number),))
        room = cur.fetchone()
        if not room:
            raise ValueError('Невалидна или неактивна стая.')
        cur.execute("SELECT name,duration_minutes,price_eur FROM spa_service_catalog WHERE id=%s AND active=TRUE",
                    (service_id,))
        svc = cur.fetchone()
        if not svc:
            raise ValueError('Услугата вече не е налична.')
        name, minutes, price = svc
        begin = datetime.combine(day, start)
        end = begin + timedelta(minutes=minutes)
        if begin <= datetime.now() or end.date() != day or end.time() > time(19, 0):
            raise ValueError('Избери бъдещ час в работното време.')
        cur.execute("""
            INSERT INTO spa_requests(room_id,service_name,guest_message,request_status,
                                     reservation_date,reservation_time,duration_minutes,total_amount)
            VALUES (%s,%s,%s,'NEW',%s,%s,%s,%s) RETURNING id
        """, (room[0], name, guest_message, day, start, minutes, price))
        request_id = cur.fetchone()[0]
        cur.execute("""
            INSERT INTO spa_appointments(room_id,service_id,appointment_date,start_time,
                                         end_time,guest_message,price_snapshot,spa_request_id)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id
        """, (room[0], service_id, day, start, end.time(), guest_message, price, request_id))
        booking_id = cur.fetchone()[0]
        conn.commit()
        return booking_id
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def reserve_relax_day(room_number, day):
    if day < date.today():
        raise ValueError('Избери днешна или бъдеща дата.')
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO relax_day_reservations(room_id,visit_date)
            SELECT id,%s FROM hotel_rooms WHERE room_number=%s::text AND is_active=TRUE
            ON CONFLICT(room_id,visit_date) DO NOTHING RETURNING id
        """, (day, str(room_number)))
        if cur.rowcount == 0:
            cur.execute("SELECT id FROM hotel_rooms WHERE room_number=%s::text AND is_active=TRUE",
                        (str(room_number),))
            if not cur.fetchone():
                raise ValueError('Невалидна стая.')
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()
