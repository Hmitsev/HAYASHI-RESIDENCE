"""Guest information page. Static starter content, ready for future admin CMS."""
import base64
from pathlib import Path
import streamlit as st

st.set_page_config(page_title="Hayashi Residence | Information", layout="wide", initial_sidebar_state="collapsed")
if "lang" not in st.session_state:
    st.session_state.lang = "bg"
lang = st.session_state.lang
bg = lang == "bg"

st.markdown("""<style>
.stApp {background:linear-gradient(145deg,#090d12,#1a2024 65%,#101216);color:#f5e6c8}
.block-container {max-width:1050px;padding-top:1.4rem;padding-bottom:3rem}
h1,h2,h3,p {color:#f5e6c8}
[data-testid="stHeader"] {background:transparent}
div[data-testid="stButton"] button {border-radius:10px;border:1px solid #d4af37;background:#171b20;color:#f5d77b}
.info-card {border:1px solid rgba(212,175,55,.42);border-radius:15px;padding:19px 21px;margin:12px 0;background:rgba(22,27,31,.94)}
.info-card h3 {color:#f5d77b;margin:0 0 9px 0;font-size:1.18rem}
.info-card p {margin:0;line-height:1.6}
.info-muted {color:#c7c0b1!important;font-size:.92rem}
.info-tag {color:#d4af37;letter-spacing:.15em;font-size:.8rem}
</style>""",unsafe_allow_html=True)

left,right=st.columns([5,1])
with left:
    st.markdown('<div class="info-tag">HAYASHI RESIDENCE</div>',unsafe_allow_html=True)
    st.title("Информация за гостите" if bg else "Guest information")
with right:
    if st.button("English" if bg else "Български",use_container_width=True):
        st.session_state.lang = "en" if bg else "bg"
        st.rerun()

if st.button("Назад към началото" if bg else "Back to home"):
    st.switch_page("app.py")

st.caption("Информацията ще бъде допълнена и актуализирана от хотела." if bg else "Information will be completed and updated by the hotel.")

sections = [
    ("За хотела", "About the hotel", "Представяне на хотела и удобствата. Очаква се официален текст от хотела.", "Hotel introduction and facilities. Official hotel text is pending."),
    ("Ресторант", "Restaurant", "Работно време, меню и актуални предложения ще бъдат публикувани тук.", "Opening hours, menus and current offers will be published here."),
    ("СПА и фитнес", "SPA & Fitness", "Информация за услуги, работно време и условия за ползване ще бъде добавена тук.", "Services, opening hours and usage information will be added here."),
    ("Специални предложения", "Special offers", "Тук ще се показват актуални предложения, реклами и събития.", "Current offers, promotions and events will appear here."),
    ("Полезна информация", "Useful information", "Часове за настаняване и напускане, Wi-Fi и правила на хотела ще бъдат публикувани след потвърждение.", "Check-in/out times, Wi-Fi and hotel policies will be published once confirmed."),
    ("Контакти", "Contacts", "Телефоните и начините за връзка с рецепцията ще бъдат добавени след потвърждение.", "Reception phone numbers and contact details will be added once confirmed."),
]
for title_bg,title_en,text_bg,text_en in sections:
    title,text=(title_bg,text_bg) if bg else (title_en,text_en)
    st.markdown(f'<div class="info-card"><h3>{title}</h3><p>{text}</p></div>',unsafe_allow_html=True)

st.markdown('<p class="info-muted">Hayashi Residence</p>',unsafe_allow_html=True)
