import streamlit as st
from datetime import datetime, time
from zoneinfo import ZoneInfo
from hotel_content import SERVICES,SECTIONS,services,content,promotions,query

TZ=ZoneInfo('Europe/Sofia')
def save(sql,values):
    try:
        query(sql,values,False);st.success('Записано в Neon.');st.rerun()
    except Exception as e: st.error(f'Неуспешен запис: {e}')

def render():
    st.subheader('Управление на хотелското съдържание')
    tab1,tab2,tab3=st.tabs(['Услуги и видимост','Информационни раздели','Реклами и промоции'])
    with tab1:
        st.caption('Видимостта управлява началния екран. Изключването на услуга не изтрива заявки. За пълно блокиране на нови заявки всеки обслужващ модул трябва също да проверява настройката.')
        values=services()
        with st.form('cms_services'):
            edits={}
            for key,label in SERVICES:
                row=values.get(key,{'enabled':True,'visible':True})
                a,b,c=st.columns([3,1,1]);a.write(label)
                enabled=b.checkbox('Активна',value=row['enabled'],key=f'en_{key}')
                visible=c.checkbox('Видима',value=row['visible'],key=f'vis_{key}')
                edits[key]=(enabled,visible)
            if st.form_submit_button('Запази услугите',type='primary'):
                try:
                    conn=None
                    from database.db import get_connection
                    conn=get_connection();cur=conn.cursor()
                    for key,(en,vis) in edits.items():
                        cur.execute('INSERT INTO hotel_cms_services(service_key,enabled,visible) VALUES(%s,%s,%s) ON CONFLICT(service_key) DO UPDATE SET enabled=EXCLUDED.enabled,visible=EXCLUDED.visible,updated_at=now()', (key,en,vis))
                    conn.commit();st.success('Услугите са записани.')
                except Exception as e:
                    if conn:conn.rollback()
                    st.error(f'Грешка: {e}')
                finally:
                    if conn:conn.close()
    with tab2:
        rows=content()
        for key,default_bg,default_en in SECTIONS:
            item=rows.get(key,{})
            with st.expander(item.get('title_bg') or default_bg):
                with st.form(f'section_{key}'):
                    bg=st.text_input('Заглавие BG',value=item.get('title_bg') or default_bg)
                    en=st.text_input('Title EN',value=item.get('title_en') or default_en)
                    body_bg=st.text_area('Съдържание BG',value=item.get('body_bg') or '',height=130)
                    body_en=st.text_area('Content EN',value=item.get('body_en') or '',height=130)
                    order=st.number_input('Подредба',value=int(item.get('sort_order',0)),step=1)
                    published=st.checkbox('Публикувано',value=item.get('published',False))
                    st.caption('Публикувай само след като текстовете са проверени.')
                    if st.form_submit_button('Запази раздела'):
                        if published and (not body_bg.strip() or not body_en.strip()):st.error('За публикуване попълни текст на двата езика.')
                        else:save('INSERT INTO hotel_cms_sections(section_key,title_bg,title_en,body_bg,body_en,published,sort_order) VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(section_key) DO UPDATE SET title_bg=EXCLUDED.title_bg,title_en=EXCLUDED.title_en,body_bg=EXCLUDED.body_bg,body_en=EXCLUDED.body_en,published=EXCLUDED.published,sort_order=EXCLUDED.sort_order,updated_at=now()', (key,bg,en,body_bg,body_en,published,int(order)))
    with tab3:
        st.caption('Поддържа чернови, дублиране, архивиране чрез скриване, периоди, снимки и бутони.')
        rows=promotions(True)
        options={'Нова реклама':None}
        options.update({f'#{r[0]} {r[1]}':r for r in rows})
        selected=st.selectbox('Избери реклама',list(options))
        row=options[selected]
        if row:
            a,b=st.columns(2)
            if a.button('Дублирай като чернова'):
                save('INSERT INTO hotel_cms_promotions(title_bg,title_en,body_bg,body_en,image_bytes,image_mime,button_label_bg,button_label_en,button_url,sort_order,published) SELECT title_bg,title_en,body_bg,body_en,image_bytes,image_mime,button_label_bg,button_label_en,button_url,sort_order,FALSE FROM hotel_cms_promotions WHERE id=%s',(row[0],))
            if b.button('Архивирай / скрий'):
                save('UPDATE hotel_cms_promotions SET published=FALSE,updated_at=now() WHERE id=%s',(row[0],))
        with st.form('cms_promo_editor'):
            title_bg=st.text_input('Заглавие BG',value=row[1] if row else '')
            title_en=st.text_input('Title EN',value=row[2] if row else '')
            body_bg=st.text_area('Описание BG',value=row[3] if row else '')
            body_en=st.text_area('Description EN',value=row[4] if row else '')
            upload=st.file_uploader('Снимка JPG/PNG/WebP (до 2 MB)',type=['jpg','jpeg','png','webp'])
            button_bg=st.text_input('Бутон BG',value=row[7] if row else '')
            button_en=st.text_input('Button EN',value=row[8] if row else '')
            url=st.text_input('Линк (https://)',value=row[9] if row else '')
            start=st.date_input('Начало',value=row[10].astimezone(TZ).date() if row and row[10] else None)
            end=st.date_input('Край',value=row[11].astimezone(TZ).date() if row and row[11] else None)
            order=st.number_input('Подредба',value=int(row[13]) if row else 0,step=1)
            published=st.checkbox('Публикувай',value=bool(row[12]) if row else False)
            if st.form_submit_button('Запази рекламата',type='primary'):
                if not title_bg.strip() or (published and not title_en.strip()):st.error('Попълни заглавията.')
                elif url and not url.startswith('https://'):st.error('Линкът трябва да започва с https://')
                elif start and end and start>end:st.error('Краят трябва да е след началото.')
                elif upload and upload.size>2_000_000:st.error('Снимката надвишава 2 MB.')
                else:
                    image=upload.getvalue() if upload else (bytes(row[5]) if row and row[5] else None)
                    mime=upload.type if upload else (row[6] if row else None)
                    starts=datetime.combine(start,time.min,TZ) if start else None
                    ends=datetime.combine(end,time.max,TZ) if end else None
                    vals=(title_bg,title_en,body_bg,body_en,image,mime,button_bg,button_en,url,starts,ends,published,int(order))
                    if row:save('UPDATE hotel_cms_promotions SET title_bg=%s,title_en=%s,body_bg=%s,body_en=%s,image_bytes=%s,image_mime=%s,button_label_bg=%s,button_label_en=%s,button_url=%s,starts_at=%s,ends_at=%s,published=%s,sort_order=%s,updated_at=now() WHERE id=%s',vals+(row[0],))
                    else:save('INSERT INTO hotel_cms_promotions(title_bg,title_en,body_bg,body_en,image_bytes,image_mime,button_label_bg,button_label_en,button_url,starts_at,ends_at,published,sort_order) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',vals)
