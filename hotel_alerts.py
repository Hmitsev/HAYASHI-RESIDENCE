"""Read-only bell; each panel uses its own independent notification audience."""
import streamlit as st
from database.db import get_connection

@st.fragment(run_every='25s')
def bell(panel):
    conn=get_connection();cur=conn.cursor()
    try:
        cur.execute('''SELECT id,message,created_at FROM hotel_staff_notifications
          WHERE target_panel=%s AND resolved_at IS NULL ORDER BY created_at DESC LIMIT 30''',(panel,))
        rows=cur.fetchall()
    except Exception as error:
        st.caption(f'🔔 Известията не са достъпни: {error}')
        return
    finally:cur.close();conn.close()
    if rows:
        st.markdown('''<style>@keyframes hayashiBellShake {0%,100%{transform:rotate(0)}
          20%{transform:rotate(16deg)}40%{transform:rotate(-14deg)}60%{transform:rotate(9deg)}}
          .hayashi-bell {display:inline-block;animation:hayashiBellShake .9s infinite;font-size:32px}</style>''',unsafe_allow_html=True)
        with st.popover(f'🔔 {len(rows)} известия'):
            st.markdown(f'<span class="hayashi-bell">🔔</span> **{len(rows)} активни известия**',unsafe_allow_html=True)
            for _,message,created in rows:st.write(f'{message} · {created:%d.%m %H:%M}')
    else:st.caption('🔕 Няма нови известия')
