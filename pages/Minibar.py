import streamlit as st
from minibar_restock import catalog,request
st.set_page_config(page_title='Hayashi Residence | Minibar',layout='wide',initial_sidebar_state='collapsed')
bg=st.session_state.get('lang','bg')=='bg'
st.title('Минибар' if bg else 'Minibar')
if st.button('Назад' if bg else 'Back'):st.switch_page('app.py')
st.caption('Допълнително зареждане на минибара' if bg else 'Request additional minibar stock')
try: products=catalog()
except Exception as e:st.error(f'Каталогът не е достъпен: {e}');st.stop()
room=st.query_params.get('room', st.session_state.get('room_number'))
if room: st.session_state.room_number=str(room)
if not room:st.warning('Отворете приложението през QR кода на стаята.' if bg else 'Open the app using your room QR code.');st.stop()
st.write(('Стая ' if bg else 'Room ')+str(room))
with st.form('minibar_restock'):
    chosen=[]
    for pid,name,price in products:
        qty=st.number_input(name,min_value=0,max_value=30,value=0,step=1,key=f'restock_{pid}')
        if qty:chosen.append((pid,qty))
    if st.form_submit_button('Изпрати заявка за зареждане' if bg else 'Send restock request',type='primary'):
        try:
            request(room,chosen)
            st.success('Заявката е изпратена до рецепция.' if bg else 'Request sent to reception.')
        except Exception as e:st.error(str(e))
st.divider()
st.subheader('Консумация от минибара' if bg else 'Minibar consumption')
# =====================================
# МИНИ БАР · ВИЗУАЛИЗАЦИЯ ПО СТАЯ
# =====================================
st.markdown('''<style>
[data-testid="stExpander"] {border:1px solid #d4af37;}
</style>''',unsafe_allow_html=True)
with st.expander('Консумация от минибара',expanded=True):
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



