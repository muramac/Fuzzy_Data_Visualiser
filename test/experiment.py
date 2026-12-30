"""Run in a dedicated demo DB with the default temperature terms. All changes roll back."""
import csv, statistics, time, os
import psycopg
db = psycopg.connect(os.getenv('DATABASE_URL',''))
def query(s):
    return db.execute(s).fetchone()[0]
def measure(s):
    return query('explain (analyze, timing off, format json) '+s)[0]['Execution Time']
def series(tag,n,sql):
    vals=[measure(sql) for _ in range(3)]
    rec(tag,n,*vals,statistics.median(vals))
with open('measurements.csv','w',encoding='utf8',newline='') as file:
    def rec(*args):
        csv.writer(file).writerow(args)
        file.flush()
        print(*args,flush=True)
    rec('metric','size','run1','run2','run3','median_or_value')
    try:
        db.execute('set local max_parallel_workers_per_gather=0; set local enable_memoize=off; set local jit=off')
        if query("select count(*) from fuzzy_terms join fuzzy_variables using(var_id) where var_name='температура'")!=3:
            raise ValueError('Нужны исходные три терма температуры')
        for h in [1,0.5,0.1,0.01,0.005]:
            db.execute("delete from fuzzy_mf_values where var_name='температура'")
            start=time.perf_counter()
            db.execute("call fuzzy_mf_materialize('температура',%s::numeric)",(h,))
            elapsed=1000*(time.perf_counter()-start)
            rec('build_ms',h,'','','',round(elapsed,3))
            rec('rows',h,'','','',query("select count(*) from fuzzy_mf_values where var_name='температура'"))
            rec('bytes',h,'','','',query("select sum(pg_column_size(t)) from fuzzy_mf_values t where var_name='температура'"))
            rec('max_error',h,'','','',query(f"""select max(abs(t.mu-gaussian_membership(s::float8,20,5)))
                from generate_series(-10,40,0.0005) s join fuzzy_mf_values t on
                t.var_name='температура' and t.term='тепло' and t.x=round(s/{h}::numeric)*{h}"""))
        db.execute("analyze fuzzy_mf_values")
        for n in (1000,10000,100000,1000000):
            base=f" from (select ((i%10001)*0.005-10) x from generate_series(1,{n}) i) a "
            series('direct_ms',n,'select sum(gaussian_membership(x::float8,20,5))'+base)
            series('wrapper_ms',n,'select sum(f.mu)'+base+"cross join lateral fuzzy_membership('температура',a.x::float8) f where f.term='тепло'")
            series('saved_ms',n,'select sum(t.mu)'+base+"join fuzzy_mf_values t on t.x=a.x and t.var_name='температура' and t.term='тепло'")
        lookup="select mu from fuzzy_mf_values where var_name='температура' and term='тепло' and x=25"
        series('index_ms',30003,lookup)
        db.execute('set local enable_indexscan=off; set local enable_indexonlyscan=off; set local enable_bitmapscan=off')
        series('scan_ms',30003,lookup)
        db.execute('set local enable_indexscan=on; set local enable_indexonlyscan=on; set local enable_bitmapscan=on')
        db.execute("insert into fuzzy_variables(var_name,x_min,x_max) values ('__bench',0,100)")
        for n in (1,3,10,30):
            db.execute("insert into fuzzy_terms(var_id,term_name,mf_type,p1,p2) select var_id,'t'||j,'gaussian',j,5 from fuzzy_variables,generate_series(1,%s) j where var_name='__bench' on conflict do nothing",(n,))
            series('terms_ms',n,"select sum(mu) from fuzzy_mf_generate('__bench',0,100,0.1)")
    finally:
        db.rollback()
        db.close()
