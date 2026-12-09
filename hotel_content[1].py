"""Neon-backed hotel CMS; SQL migration must be applied first."""
from database.db import get_connection

SERVICES = [('information','Информация'),('room_service','Room Service'),('minibar','Минибар'),('spa','СПА'),('fitness','Фитнес'),('technical','Технически заявки'),('housekeeping','Камериерски заявки'),('activities','Активности')]
SECTIONS = [('about','За хотела','About the hotel'),('restaurant','Ресторант','Restaurant'),('spa','СПА и фитнес','SPA & Fitness'),('useful','Полезна информация','Useful information'),('contacts','Контакти','Contacts')]

def query(sql, params=(), fetch=True):
    conn=get_connection(); cur=conn.cursor()
    try:
        cur.execute(sql,params)
        result=cur.fetchall() if fetch else None
        if not fetch: conn.commit()
        return result
    except Exception:
        conn.rollback();raise
    finally:
        cur.close();conn.close()

def services():
    return {r[0]:{'enabled':r[1],'visible':r[2]} for r in query('SELECT service_key,enabled,visible FROM hotel_cms_services')}

def content():
    return {r[0]:{'title_bg':r[1], 'title_en':r[2], 'body_bg':r[3], 'body_en':r[4], 'published':r[5], 'sort_order':r[6]} for r in query('SELECT section_key,title_bg,title_en,body_bg,body_en,published,sort_order FROM hotel_cms_sections ORDER BY sort_order')}

def promotions(all_rows=False):
    sql='SELECT id,title_bg,title_en,body_bg,body_en,image_bytes,image_mime,button_label_bg,button_label_en,button_url,starts_at,ends_at,published,sort_order FROM hotel_cms_promotions'
    if not all_rows: sql+=' WHERE published=TRUE AND (starts_at IS NULL OR starts_at<=now()) AND (ends_at IS NULL OR ends_at>=now())'
    return query(sql+' ORDER BY sort_order,id DESC')
