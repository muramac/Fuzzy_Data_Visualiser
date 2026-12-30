begin;
do $$
declare vals float8[]; prices numeric[]; i int; cmd text; msg text;
begin
    if gaussian_membership(1,0,1e-310::float8) is distinct from 0::float8
        or gaussian_membership(1e-200,0,1) is distinct from 1::float8
        or triangular_membership(0,-1e308,1e308,1.1e308) is distinct from 0.5::float8
        or trapezoidal_membership(0,-1e308,1e308,1.1e308,1.2e308) is distinct from 0.5::float8
        or abs(gaussian_membership(1e308,-1e308,1e308)-exp(-2::float8))>1e-9
    then raise exception 'extreme values failed'; end if;

    if triangular_membership(5,0,10,20)<>0.5
        or triangular_membership(10,0,10,20)<>1
        or triangular_membership(0,0,10,20)<>0
        or triangular_membership(20,0,10,20)<>0
        or triangular_membership(15,0,10,20)<>0.5
        or trapezoidal_membership(-10,-10,-10,5,20)<>1
        or trapezoidal_membership(-11,-10,-10,5,20)<>0
        or trapezoidal_membership(40,20,35,40,40)<>1
        or gaussian_membership(null,20,5) is not null
        or gaussian_membership(20,20,5)<>1
        or gaussian_membership(220,20,5)<>0
    then raise exception 'scalar tests failed'; end if;

    select array_agg(mu order by term collate "C") into vals
    from fuzzy_membership('температура',25);
    if array_position(vals,null) is not null or cardinality(vals) is distinct from 3 or abs(vals[1]-1.0/3)>1e-9
       or abs(vals[2]-exp(-0.5::float8))>1e-9 or vals[3]<>0
    then raise exception 'wrapper failed %',vals; end if;
    select array_agg(price order by price) into prices from products
    cross join lateral fuzzy_membership('цена',price::float8)
    where term='умеренно дорогой' and mu>=0.5;
    if prices is distinct from array[3000,4000,5000]::numeric[]
    then raise exception 'price selection failed'; end if;

    for i in 1..2 loop
        call fuzzy_mf_materialize('температура',0.5);
        if (select count(*) from fuzzy_mf_values where var_name='температура')<>303
        or exists (select from fuzzy_mf_values where mu is null or mu not between 0 and 1)
        then raise exception 'materialization failed'; end if;
    end loop;
    if (select count(*) from fuzzy_mf_generate('температура',0,1,0.3))<>12
    then raise exception 'grid failed'; end if;

    begin
        call fuzzy_mf_materialize('температура',-1);
        raise exception 'missing grid error';
    exception when raise_exception then
        if sqlerrm<>'invalid grid' then raise; end if;
    end;
    if (select count(*) from fuzzy_mf_values where var_name='температура')<>303
    then raise exception 'rollback failed'; end if;
    begin
        insert into fuzzy_variables(var_name,x_min,x_max) values ('check_invalid',0,'NaN');
        raise exception 'NaN not rejected';
    exception when check_violation then null;
    end;
    for cmd,msg in select * from (values
        ('select triangular_membership(5,0,0,10)','invalid triangle'),
        ('select trapezoidal_membership(2,1,4,3,6)','invalid trapezoid'),
        ('select gaussian_membership(5,0,0)','invalid sigma'),
        ('select gaussian_membership(5,0,''NaN'')','invalid sigma'),
        ('select * from fuzzy_mf_generate(''температура'',0,10,0)','invalid grid'),
        ('select * from fuzzy_mf_generate(''температура'',10,0,1)','invalid grid'),
        ('select * from fuzzy_membership(''ошибка'',5)','unknown variable')
    ) cases(sql_text,expected) loop
        begin
            execute cmd;
            raise exception 'expected error missing %',msg;
        exception when raise_exception then
            if sqlerrm<>msg then raise; end if;
        end;
    end loop;
end $$;
select 'SQL_OK' as result;
rollback;
