import streamlit as st
from minibar_restock import catalog,request
st.set_page_config(page_title='Hayashi Residence | Minibar',layout='wide',initial_sidebar_state='collapsed')
from pathlib import Path
import base64

# The background image is loaded from the repository assets folder.
background_file = Path(__file__).resolve().parent.parent / "assets" / "минибар.jpg"
if background_file.is_file():
    background_data = base64.b64encode(background_file.read_bytes()).decode("ascii")
    st.markdown(f"""<style>
    .stApp {{
        background-image:
            linear-gradient(rgba(7, 9, 12, .73), rgba(7, 9, 12, .83)),
            url('data:image/jpeg;base64,{background_data}');
        background-size: cover;
        background-position: center center;
        background-attachment: fixed;
        background-repeat: no-repeat;
        background-color: #0b0d10;
    }}
    [data-testid="stMainBlockContainer"] {{max-width: 1080px;}}
    [data-testid="stVerticalBlockBorderWrapper"] > div {{
        background-color: rgba(13, 17, 23, .82);
        border-radius: 12px;
    }}
    [data-testid="stMain"] h1, [data-testid="stMain"] h2,
    [data-testid="stMain"] h3, [data-testid="stMain"] p {{
        text-shadow: 0 1px 3px rgba(0,0,0,.65);
    }}
    @media (max-width: 700px) {{
        .stApp {{background-attachment: scroll; background-position: 62% center;}}
    }}
    </style>""", unsafe_allow_html=True)

bg=st.session_state.get('lang','bg')=='bg'
st.title('Минибар' if bg else 'Minibar')
if st.button('Назад' if bg else 'Back'):st.switch_page('app.py')
room=st.query_params.get('room', st.session_state.get('room_number'))
if room: st.session_state.room_number=str(room)
if not room:
    st.warning('Отворете приложението през QR кода на стаята.' if bg else 'Open the app using your room QR code.')
    st.stop()
st.write(('Стая ' if bg else 'Room ')+str(room))
st.divider()
st.subheader('Консумация от минибара' if bg else 'Minibar consumption')
# =====================================
# МИНИ БАР · ВИЗУАЛИЗАЦИЯ ПО СТАЯ
# =====================================
st.markdown('''<style>
[data-testid="stExpander"] {border:1px solid #d4af37;}
</style>''',unsafe_allow_html=True)
from hotel_extras import minibar_for_room, confirm_minibar
try:
    stay_id, products=minibar_for_room(str(room))
    if not stay_id:
        st.info('Няма активно настаняване за стаята.')
    elif not products:
        st.info('Няма налични продукти.')
    else:
        for product_id,name,stock,price in products:
            if stock<=0:continue
            with st.container(border=True):
                st.write(f'**{name}** · €{price:.2f} · налични {stock} бр.')
                qty=st.number_input('Количество',min_value=1,max_value=int(stock),value=1,key=f'mb_qty_{product_id}')
                if st.button('Избери',key=f'mb_choose_{product_id}'):
                    st.session_state.mb_pending=(product_id,name,int(qty),float(price))
        pending=st.session_state.get('mb_pending')
        if pending:
            pid,name,qty,price=pending
            st.warning(f'Моля, потвърдете, че желаете {qty} × {name} от минибара. Общо €{qty*price:.2f} ще бъде добавено към сметката на стаята.')
            a,b=st.columns(2)
            if a.button('✅ Потвърждавам заявката',key='mb_confirm',type='primary'):
                try:
                    request_id=confirm_minibar(str(room),pid,qty)
                    st.session_state.pop('mb_pending',None)
                    st.success(f'Заявка №{request_id} е записана към сметката на стаята.')
                    st.rerun()
                except Exception as error:st.error(str(error))
            if b.button('Откажи',key='mb_cancel'):
                st.session_state.pop('mb_pending',None);st.rerun()
except Exception as error:st.error(f'Минибарът не може да се зареди: {error}')




st.divider()
st.subheader('Допълнително зареждане' if bg else 'Additional restocking')
if st.checkbox('Желая допълнително зареждане' if bg else 'I would like additional minibar items', key='show_minibar_restock'):
    st.caption('Отбележете само продуктите, които желаете. Началното количество е 1 бр.' if bg else 'Select only the products you want. Initial quantity is 1.')
    try:
        available_products = catalog()
    except Exception as error:
        st.error(f'Каталогът не е достъпен: {error}')
        available_products = []
    if not available_products:
        st.info('Няма продукти за заявка.' if bg else 'No products available.')
    else:
        with st.form('minibar_restock'):
            chosen = []
            for pid, name, price in available_products:
                selected_col, quantity_col = st.columns([3, 1])
                selected = selected_col.checkbox(str(name), value=False, key=f'restock_select_{pid}')
                qty = quantity_col.number_input('Брой' if bg else 'Qty', min_value=1, max_value=30, value=1, step=1, key=f'restock_{pid}')
                if selected:
                    chosen.append((pid, int(qty)))
            submitted = st.form_submit_button('Изпрати заявка за зареждане' if bg else 'Send restock request', type='primary')
            if submitted:
                if not chosen:
                    st.warning('Изберете поне един продукт.' if bg else 'Select at least one product.')
                else:
                    try:
                        request(room, chosen)
                        st.success('Заявката е изпратена до рецепция.' if bg else 'Request sent to reception.')
                    except Exception as error:
                        st.error(str(error))
