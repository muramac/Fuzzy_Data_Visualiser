begin;
do $$
declare k int;
begin
 insert into fuzzy_variables(var_name,x_min,x_max) values('test4',0,10) returning var_id into k;
 insert into fuzzy_terms(var_id,term_name,mf_type,p1,p2)
 select k,'т'||i,'gaussian',i,1 from generate_series(1,4) i;
 call fuzzy_mf_materialize('test4',1);
 if (select count(*) from fuzzy_mf_values where var_name='test4')<>44 then raise exception '4 terms'; end if;
 update fuzzy_terms set p1=3 where var_id=k;
 if exists(select from fuzzy_mf_values where var_name='test4') then raise exception 'stale'; end if;
 delete from fuzzy_variables where var_id=k;
end $$;
select 'V2_OK';
rollback;
