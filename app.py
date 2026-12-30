import os
from decimal import Decimal
from time import perf_counter
import pandas as pd
import plotly.express as px
import psycopg
import streamlit as st

st.set_page_config(page_title="Функции принадлежности",layout="wide")
st.markdown("""<style>.block-container{padding-top:2.8rem;max-width:1360px}
h1{font-size:2rem!important;letter-spacing:-.03em}
[data-testid="stMetricValue"]{color:#006d65;font-size:1.55rem}
</style>""",unsafe_allow_html=True)

def rows(sql,*args):
    return db.execute(sql,args).fetchall()

def change(sql,*args):
    db.execute(sql,args)
    db.commit()
    st.session_state.notice="Изменения сохранены"
    st.rerun()

def download(df,name):
    st.download_button("Скачать CSV",df.to_csv(index=False).encode("utf-8-sig"),name,"text/csv")

def vector(name,x):
    return rows("select term,mu from fuzzy_membership(%s,%s) order by mu desc,term",name,x)

def graph():
    st.title("Функции принадлежности")
    a,b=st.columns([1,2])
    name=a.selectbox("Переменная",variables)
    _,lo,hi=variables[name]
    if float(lo)>=float(hi):
        st.warning("Для просмотра расширьте диапазон.")
        return
    x=b.slider("Значение",float(lo),float(hi),float(lo+(hi-lo)*Decimal('.7')),
               float((hi-lo)/500),format="%.4f",key=f"x{name}{lo}{hi}")
    data=vector(name,x)
    if not data:
        st.info("Добавьте термы в справочнике.")
        return
    st.caption("Точные оценки в выбранной точке • в порядке убывания")
    for start in range(0,len(data),4):
        for col,(label,degree) in zip(st.columns(min(4,len(data))),data[start:start+4]):
            col.metric(label,f"{degree:.6f}")

    points=rows("""with xs as (
        select %s::numeric + i*(%s::numeric-%s::numeric)/400 x from generate_series(0,400) i
        union select %s::numeric
        union select p::numeric from fuzzy_terms join fuzzy_variables using(var_id),
        lateral unnest(case when mf_type='gaussian' then array[p1,p1-2*p2,p1+2*p2]
                       else array[p1,p2,p3,p4] end) p
        where var_name=%s and p between x_min and x_max)
        select term,x::float8,mu from xs cross join lateral fuzzy_membership(%s,x::float8)
        order by term,x""",lo,hi,lo,x,name,name)
    df=pd.DataFrame(points,columns=['Терм','x','μ'])
    fig=px.line(df,render_mode='svg',x='x',y='μ',color='Терм',labels={'x':name.capitalize(),'μ':'Степень принадлежности'},
        color_discrete_sequence=['#cb532b','#215eaa','#008776','#8056b2','#bf882b']+px.colors.qualitative.Dark24)
    fig.add_vline(x=x,line_dash='dot',line_color='#163b51')
    fig.update_traces(line_width=3)
    fig.update_layout(height=390,hovermode='x unified',legend_orientation='h',legend_y=1.18,
        yaxis_range=[-0.04,1.04],margin=dict(l=20,r=25,t=35,b=20))
    st.plotly_chart(fig,theme=None)
    download(df,'curves.csv')

def catalog():
    st.title('Справочник переменных')
    name=st.selectbox('Переменная',[0,*variables],format_func=lambda x:x or '＋ Создать переменную',index=int(bool(variables)))
    vid,lo,hi=variables.get(name,(None,0,100))
    with st.form('variable'+str(vid)):
        a,b,c=st.columns([2,1,1])
        title=a.text_input('Название',name or '').strip()
        l=b.number_input('Минимум',value=float(lo),format='%.6f')
        u=c.number_input('Максимум',value=float(hi),format='%.6f')
        if st.form_submit_button("Сохранить переменную"):
            if not title or l>=u:
                st.error('Задайте имя и возрастающие границы.')
            elif vid:
                change('update fuzzy_variables set var_name=%s,x_min=%s,x_max=%s where var_id=%s',title,l,u,vid)
            else:
                change('insert into fuzzy_variables(var_name,x_min,x_max) values(%s,%s,%s)',title,l,u)
    if not vid:
        return
    terms=rows('select term_id,term_name,mf_type,p1,p2,p3,p4 from fuzzy_terms where var_id=%s order by term_id',vid)
    st.subheader('Термы')
    st.dataframe(pd.DataFrame([t[1:] for t in terms],columns=['Терм','Форма','p1','p2','p3','p4']),hide_index=True)
    byname={t[1]:t for t in terms}
    label=st.selectbox('Редактирование',[0,*byname],format_func=lambda x:x or '＋ Добавить терм',key=f"edit{vid}")
    tid,_,kind,*params=byname.get(label,(None,'','triangular',float(lo),float((lo+hi)/2),float(hi),float(hi)))
    forms={'triangular':'a b c','trapezoidal':'a b c d','gaussian':'mean sigma'}
    key=f'{vid}-{tid}'
    a,b=st.columns(2)
    word=a.text_input('Имя терма',label or '',key='word'+key).strip()
    form=b.selectbox('Тип функции',list(forms),index=list(forms).index(kind),key='kind'+key)
    fields=forms[form].split()
    vals=[c.number_input(f,value=params[i] if params[i] is not None else float(hi),
          format='%.6f',key=f'{key}{form}{i}') for i,(c,f) in enumerate(zip(st.columns(len(fields)),fields))]
    st.caption('Треугольник: a < b < c. Трапеция: a ≤ b ≤ c ≤ d и a < d. Для Гаусса sigma > 0. Изменение термов очищает сохранённую сетку.')
    if st.button('Сохранить терм',type='primary'):
        values=[word,form,*vals,*([None]*(4-len(vals)))]
        if tid:
            change('update fuzzy_terms set term_name=%s,mf_type=%s,p1=%s,p2=%s,p3=%s,p4=%s where term_id=%s',*values,tid)
        else:
            change('insert into fuzzy_terms(term_name,mf_type,p1,p2,p3,p4,var_id) values(%s,%s,%s,%s,%s,%s,%s)',*values,vid)
    with st.expander("Удаление"):
        st.caption("При удалении переменной удалятся её термы и сетка.")
        if st.checkbox('Подтверждаю удаление',key='del'+key):
            if tid and st.button('Удалить терм'):
                change('delete from fuzzy_terms where term_id=%s',tid)
            if st.button('Удалить переменную'):
                change('delete from fuzzy_variables where var_id=%s',vid)

def generate():
    st.title('Генерация значений')
    a,b=st.columns(2)
    name=a.selectbox('Переменная',list(variables))
    vid,lo,hi=variables[name]
    h=Decimal(str(b.number_input('Шаг',value=float((hi-lo)/100),format='%.8f',key='step'+str(vid))))
    count=rows('select count(*) from fuzzy_terms where var_id=%s',vid)[0][0]
    if h<=0 or not count:
        st.warning('Нужны положительный шаг и хотя бы один терм.')
        return
    total=(int((hi-lo)/h)+1)*count
    st.write(f'Диапазон от {lo} до {hi}  ·  Термов: {count}  ·  Ожидается строк: {total}')
    if total>250000:
        st.warning('Увеличьте шаг. Лимит веб-интерфейса — 250 000 строк за запуск.')
    elif st.button('Сформировать и сохранить',type='primary'):
        t=perf_counter()
        db.execute('call fuzzy_mf_materialize(%s,%s)',(name,h))
        db.commit()
        st.success(f'Сетка обновлена за {(perf_counter()-t)*1000:.2f} мс с учётом фиксации.')
    df=pd.DataFrame(rows('select term,x,mu from fuzzy_mf_values where var_name=%s order by x,term',name),columns=['term','x','mu'])
    st.subheader(f'Строк в базе · {len(df)}')
    if not df.empty:
        st.dataframe(df,hide_index=True)
        download(df,'grid.csv')

st.sidebar.title('Нечёткая логика')
pages={'Графики':graph,'Справочник':catalog,'Генерация':generate}
page=st.sidebar.radio('Раздел',list(pages))
with st.sidebar.expander('Подключение',expanded=False):
    conn=os.getenv('DATABASE_URL','')
    config={}
    if not conn:
        config=dict(host=st.text_input('Сервер','127.0.0.1'),port=st.number_input('Порт',1,65535,5432),
                    dbname=st.text_input('База','fuzzy_course_v2'),user=st.text_input('Роль','postgres'),
                    password=st.text_input('Пароль',type='password'))
        st.button('Подключиться')
    else:
        st.caption('Используется DATABASE_URL')
try:
    with psycopg.connect(conn,connect_timeout=4,**config) as db:
        variables={v:(k,lo,hi) for k,v,lo,hi in rows('select * from fuzzy_variables order by var_id')}
        st.sidebar.caption(f'PostgreSQL  ·  {db.info.dbname}')
        if 'notice' in st.session_state:
            st.success(st.session_state.pop('notice'))
        pages[page]()
except psycopg.OperationalError:
    st.warning('Откройте «Подключение» слева. Проверьте сервер, порт, имя базы, роль и пароль.')
except psycopg.errors.ForeignKeyViolation:
    st.error('Запись связана с другими данными. Изменения отменены.')
except psycopg.errors.UniqueViolation:
    st.error('Такое имя уже используется.')
except psycopg.errors.CheckViolation:
    st.error('Проверьте название, границы и порядок параметров функции.')
except psycopg.Error as error:
    st.error('Проверьте установку module.sql и extension.sql. '+str(error.diag.message_primary))
