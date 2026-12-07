"""HAYASHI staff notifications: explicit read action, no implicit acknowledgement."""
import streamlit as st
from database.db import get_connection

@st.fragment(run_every='25s')
def bell(panel):
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('''SELECT id,message,created_at FROM hotel_staff_notifications
            WHERE target_panel=%s AND resolved_at IS NULL ORDER BY created_at DESC LIMIT 50''',(panel,))
        rows=cur.fetchall()
    except Exception as error:
        st.caption(f'🔔 Известията не са достъпни: {error}')
        return
    finally:cur.close();conn.close()
    if not rows:
        st.caption('🔕 Няма непрочетени известия')
        return
    st.markdown('''<style>@keyframes hayashiBellShake{0%,100%{transform:rotate(0)}20%{transform:rotate(17deg)}40%{transform:rotate(-14deg)}60%{transform:rotate(8deg)}}
      .hayashi-bell{display:inline-block;animation:hayashiBellShake .9s infinite;font-size:30px}</style>''',unsafe_allow_html=True)
    with st.popover(f'🔔 {len(rows)} нови'):
        st.markdown(f'<span class="hayashi-bell">🔔</span> **{len(rows)} непрочетени**',unsafe_allow_html=True)
        for notification_id,message,created in rows:
            a,b=st.columns([5,1],vertical_alignment='center')
            a.write(f'{message} · {created:%d.%m %H:%M}')
            if b.button('✓ Прочети',key=f'notice_read_{panel}_{notification_id}'):
                connection=get_connection();cursor=connection.cursor()
                try:
                    cursor.execute('''UPDATE hotel_staff_notifications SET resolved_at=now()
                        WHERE id=%s AND target_panel=%s AND resolved_at IS NULL''',(notification_id,panel))
                    connection.commit()
                    st.rerun(scope='fragment')
                except Exception as error:
                    connection.rollback();st.error(f'Неуспешно отбелязване: {error}')
                finally:cursor.close();connection.close()
