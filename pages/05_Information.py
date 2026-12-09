"""Public guest information, published from the admin CMS."""
import base64
import html
import streamlit as st
from hotel_content import content, promotions, services

st.set_page_config(page_title='Hayashi Residence | Information',layout='wide',initial_sidebar_state='collapsed')
if 'lang' not in st.session_state: st.session_state.lang='bg'
bg=st.session_state.lang=='bg'
st.markdown('''<style>.stApp{background:linear-gradient(145deg,#090d12,#1a2024 65%,#101216);color:#f5e6c8}.block-container{max-width:1050px;padding-top:1.4rem;padding-bottom:3rem}h1,h2,h3,p{color:#f5e6c8}.info-card{border:1px solid rgba(212,175,55,.42);border-radius:15px;padding:19px 21px;margin:12px 0;background:#161b1f}.info-card h3{color:#f5d77b;margin:0 0 9px}.info-card p{white-space:pre-wrap;line-height:1.6}div[data-testid="stButton"] button{border:1px solid #d4af37;color:#f5d77b;background:#171b20;border-radius:10px}</style>''',unsafe_allow_html=True)
a,b=st.columns([5,1]);a.title('Информация за гостите' if bg else 'Guest information')
if b.button('English' if bg else 'Български'):
    st.session_state.lang='en' if bg else 'bg';st.rerun()
if st.button('Назад' if bg else 'Back'):st.switch_page('app.py')
try:
    sv=services()
    if not sv.get('information',{'enabled':True})['enabled']:
        st.info('Разделът временно не е достъпен.' if bg else 'This section is temporarily unavailable.');st.stop()
    sections=content();ads=promotions()
except Exception as e:
    st.error('Информацията не може да бъде заредена. Проверете връзката с Neon.' if bg else 'Information is unavailable. Please check the Neon connection.')
    st.stop()
if ads:
    st.subheader('Специални предложения' if bg else 'Special offers')
    for r in ads:
        title,body=(r[1],r[3]) if bg else (r[2],r[4])
        if r[5]:st.image(bytes(r[5]),use_container_width=True)
        st.markdown(f'<div class="info-card"><h3>{html.escape(title)}</h3><p>{html.escape(body)}</p></div>',unsafe_allow_html=True)
        label=r[7] if bg else r[8]
        if label and r[9]:st.link_button(label,r[9])
for key,item in sorted(sections.items(),key=lambda x:x[1]['sort_order']):
    if not item['published']:continue
    title=item['title_bg'] if bg else item['title_en']
    body=item['body_bg'] if bg else item['body_en']
    st.markdown(f'<div class="info-card"><h3>{html.escape(title)}</h3><p>{html.escape(body)}</p></div>',unsafe_allow_html=True)
if not ads and not any(i['published'] for i in sections.values()):
    st.info('Информацията се подготвя от хотела.' if bg else 'Hotel information is being prepared.')
