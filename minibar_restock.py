"""Minibar restock requests, separate from billable minibar consumption."""
from database.db import get_connection

def run(sql, params=(), fetch=True):
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute(sql,params)
        result=cur.fetchall() if fetch else None
        if not fetch:conn.commit()
        return result
    except Exception:
        conn.rollback();raise
    finally:cur.close();conn.close()

def catalog():
    return run('SELECT id,name,default_price FROM hotel_minibar_products WHERE active=TRUE ORDER BY name')

def request(room_number, items):
    if not items or any(int(q)<1 or int(q)>30 for _,q in items):raise ValueError('Избери валидни количества.')
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('''SELECT r.id,s.id FROM hotel_rooms r JOIN hotel_stays s ON s.room_id=r.id
                       WHERE r.room_number=%s AND s.ended_at IS NULL ORDER BY s.id DESC LIMIT 1 FOR UPDATE OF s''',(str(room_number),))
        stay=cur.fetchone()
        if not stay:raise ValueError('Няма активен престой за тази стая.')
        room_id,stay_id=stay
        for product_id,qty in items:
            cur.execute('SELECT name FROM hotel_minibar_products WHERE id=%s AND active=TRUE',(product_id,))
            p=cur.fetchone()
            if not p:raise ValueError('Артикулът не е наличен в каталога.')
            cur.execute('''INSERT INTO hotel_minibar_restock_requests(room_id,stay_id,product_id,quantity,status)
                           VALUES(%s,%s,%s,%s,'NEW') RETURNING id''',(room_id,stay_id,product_id,int(qty)))
            rid=cur.fetchone()[0]
            for target in ('RECEPTION','ADMIN'):
                cur.execute('''INSERT INTO hotel_staff_notifications(target_panel,room_id,stay_id,event_key,message)
                               VALUES(%s,%s,%s,%s,%s) ON CONFLICT(event_key) DO NOTHING''',
                            (target,room_id,stay_id,f'MINIBAR_RESTOCK:{target}:{rid}',f'Стая {room_number}: желае {qty} бр. {p[0]} за минибара.'))
        conn.commit()
    except Exception:
        conn.rollback();raise
    finally:cur.close();conn.close()

def pending():
    return run('''SELECT q.id,r.room_number,p.name,q.quantity,q.status,q.created_at,q.stay_id,q.product_id
                  FROM hotel_minibar_restock_requests q JOIN hotel_rooms r ON r.id=q.room_id
                  JOIN hotel_minibar_products p ON p.id=q.product_id
                  WHERE q.status NOT IN ('DONE','CANCELLED') ORDER BY q.created_at,q.id''')

def update(rid,action):
    if action not in ('ACCEPTED','DELIVERED','DONE','CANCELLED'):raise ValueError('Невалиден статус')
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('''SELECT q.stay_id,q.product_id,q.quantity,q.status,s.ended_at
                       FROM hotel_minibar_restock_requests q JOIN hotel_stays s ON s.id=q.stay_id
                       WHERE q.id=%s FOR UPDATE OF q''',(rid,))
        row=cur.fetchone()
        if not row:raise ValueError('Заявката не е намерена.')
        sid,pid,qty,old,ended=row
        if ended is not None:raise ValueError('Престоят вече е приключен.')
        allowed={'NEW':('ACCEPTED','CANCELLED'),'ACCEPTED':('DELIVERED','CANCELLED'),'DELIVERED':('DONE',)}
        if action not in allowed.get(old,()):raise ValueError('Заявката вече е обработена или стъпката е невалидна.')
        if action=='DONE':
            cur.execute('''UPDATE hotel_minibar_room_stock SET quantity=quantity+%s
                           WHERE stay_id=%s AND product_id=%s''',(qty,sid,pid))
            if cur.rowcount!=1:raise ValueError('Липсва запис за наличност на този артикул в стаята. Добави го през управлението на стаи преди потвърждение.')
        cur.execute('UPDATE hotel_minibar_restock_requests SET status=%s,updated_at=now() WHERE id=%s',(action,rid))
        if action in ('DONE','CANCELLED'):
            cur.execute('''UPDATE hotel_staff_notifications SET resolved_at=now()
                           WHERE event_key IN (%s,%s)''',(f'MINIBAR_RESTOCK:ADMIN:{rid}',f'MINIBAR_RESTOCK:RECEPTION:{rid}'))
        conn.commit()
    except Exception:conn.rollback();raise
    finally:cur.close();conn.close()

def panel(role):
    import streamlit as st
    st.subheader('Заявки за допълнително зареждане на минибар')
    st.caption('Рецепция приема и изпълнява доставката. Админ потвърждава добавянето към наличността след реално зареждане. Не се начислява автоматична продажба.')
    try: rows=pending()
    except Exception as e:st.error(f'Заявките не могат да се заредят: {e}');return
    if not rows:st.info('Няма чакащи заявки.');return
    for rid,room,name,qty,status,created,sid,pid in rows:
        with st.container(border=True):
            st.write(f'Стая {room} · {name} · {qty} бр. · {status}')
            st.caption(f'Заявка #{rid} · {created}')
            choices=({'NEW':('ACCEPTED','Приеми заявката'),'ACCEPTED':('DELIVERED','Потвърди реална доставка')} if role=='RECEPTION' else {'DELIVERED':('DONE','Добави към наличността на стаята')})
            if status in choices:
                action,label=choices[status]
                if st.button(label,key=f'mb_{role}_{rid}'):
                    try:update(rid,action);st.success('Статусът е обновен.');st.rerun(scope='fragment')
                    except Exception as e:st.error(str(e))
            if role=='ADMIN' and status=='DELIVERED':st.caption('Тази стъпка увеличава количеството точно веднъж.')
