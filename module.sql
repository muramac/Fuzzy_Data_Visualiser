begin;

create function triangular_membership(x float8,a float8,b float8,c float8)
returns float8
language plpgsql strict immutable parallel safe as $$
begin
if not (abs(x)<'Infinity'::float8 and a>'-Infinity'::float8 and c<'Infinity'::float8 and a<b and b<c) then raise exception 'invalid triangle'; end if;

return case
    when x<=a or x>=c then 0
    when x<=b then case
        when a < -1e306::float8 and b > 1e306::float8
            then ((case when abs(x)<1 then 0 else x/2 end)-a/2)/(b/2-a/2)
        when b-a > 1 and (x-a) < 1e-14::float8
            then 0
        else (x-a)/(b-a)
    end 
    else case
        when b < -1e306::float8 and c > 1e306::float8
            then (c/2-(case when abs(x)<1 then 0 else x/2 end))/(c/2-b/2)
        when c-b > 1 and (c-x) < 1e-14::float8
            then 0
        else (c-x)/(c-b)
    end end;
end $$;

create function trapezoidal_membership(x float8,a float8,b float8,c float8,d float8)
returns float8
language plpgsql strict immutable parallel safe as $$
begin
if not (abs(x)<'Infinity'::float8 and a>'-Infinity'::float8 and d<'Infinity'::float8 and a<=b and b<=c and c<=d and a<d) then raise exception 'invalid trapezoid'; end if;

return case
    when x<a or x>d then 0
    when x between b and c then 1
    when x<b then case
        when a < -1e306::float8 and b > 1e306::float8
            then ((case when abs(x)<1 then 0 else x/2 end)-a/2)/(b/2-a/2)
        when b-a > 1 and (x-a) < 1e-14::float8
            then 0
        else (x-a)/(b-a)
    end 
    else case
        when c < -1e306::float8 and d > 1e306::float8
            then (d/2-(case when abs(x)<1 then 0 else x/2 end))/(d/2-c/2)
        when d-c > 1 and (d-x) < 1e-14::float8
            then 0
        else (d-x)/(d-c)
    end end;
end $$;

create function gaussian_membership(x float8,mean float8,sigma float8)
returns float8
language plpgsql strict immutable parallel safe as $$
declare z float8;
begin
if not (abs(x)<'Infinity'::float8 and abs(mean)<'Infinity'::float8 and sigma>0 and sigma<'Infinity'::float8) then raise exception 'invalid sigma'; end if;

if (x > 0 and mean < 0 or x < 0 and mean > 0)
   and greatest(abs(x),abs(mean)) > 8e307::float8 then
    if sigma < 1e305::float8 then return 0; end if;
    z := (case when abs(x)<1 then 0 else x/2 end
        - case when abs(mean)<1 then 0 else mean/2 end)/(sigma/2);
else
    z := abs(x-mean);
    if sigma < 1e306::float8 then
        if z > 38*sigma then return 0; end if;
    end if;
    if sigma > 1e-250::float8 then
        if z < 1e-10::float8*sigma then return 1; end if;
    end if;
    z := z/sigma;
end if;
return case
    when abs(z)>38 then 0 else exp(-0.5*z*z) end;
end $$;

create table fuzzy_variables(var_id serial primary key,var_name text unique not null,x_min numeric not null,x_max numeric not null,
    check(x_min<x_max and x_min>'-Infinity'::numeric and x_max<'Infinity'::numeric));

create table fuzzy_terms(term_id serial primary key,var_id int not null references fuzzy_variables,term_name text not null,mf_type text not null,p1 float8 not null,p2 float8 not null,p3 float8,p4 float8,unique(var_id,term_name),
    check(abs(p1)<'Infinity'::float8 and abs(p2)<'Infinity'::float8 and (p3 is null or abs(p3)<'Infinity'::float8) and (p4 is null or abs(p4)<'Infinity'::float8)),
    check(case mf_type 
    when 'triangular' then p3 is not null and p1<p2 and p2<p3 and p4 is null 
    when 'gaussian' then p2>0 and p3 is null and p4 is null 
    when 'trapezoidal' then p3 is not null and p4 is not null and p1<=p2 and p2<=p3 and p3<=p4 and p1<p4 else false end));

insert into fuzzy_variables(var_name,x_min,x_max) values ('температура',-10,40),
    ('цена',0,10000);

insert into fuzzy_terms(var_id,term_name,mf_type,p1,p2,p3,p4) values(1,'холодно','trapezoidal',-10,-10,5,20),
    (1,'тепло','gaussian',20,5,null,null),
    (1,'жарко','trapezoidal',20,35,40,40),
    (2,'дешёвый','trapezoidal',0,0,2000,4000),
    (2,'дорогой','trapezoidal',4000,6000,10000,10000),
    (2,'умеренно дорогой','triangular',2000,4000,6000,null);

create function fuzzy_membership(v text,x float8)
returns table(term text,mu float8)
language plpgsql stable strict as $$
declare k int;
begin
select var_id into k from fuzzy_variables where var_name=v;
if not found then raise exception 'unknown variable'; end if;
return query select term_name,case mf_type 
    when 'triangular' then triangular_membership(x,p1,p2,p3) 
    when 'trapezoidal' then trapezoidal_membership(x,p1,p2,p3,p4) else gaussian_membership(x,p1,p2) end 
from fuzzy_terms where var_id=k order by term_id;
end $$;

create function fuzzy_mf_generate(v text,lo numeric,hi numeric,h numeric)
returns table(term text,x numeric,mu float8)
language plpgsql stable strict as $$
begin
if not (h>0 and h<'Infinity'::numeric and lo<=hi and lo>'-Infinity'::numeric and hi<'Infinity'::numeric) then raise exception 'invalid grid'; end if;
return query select f.term,s,f.mu from generate_series(lo,hi,h) s cross join lateral fuzzy_membership(v,s::float8) f;
end $$;

create table fuzzy_mf_values(var_name text,term text,x numeric,mu float8,primary key(var_name,term,x));

create procedure fuzzy_mf_materialize(v text,h numeric)
language plpgsql as $$
declare l numeric; r numeric;
begin
select x_min,x_max into l,r from fuzzy_variables where var_name=v for update;
if not found then raise exception 'unknown variable'; end if;
if h is null then raise exception 'null step'; end if;
delete from fuzzy_mf_values where var_name=v;
insert into fuzzy_mf_values select v,g.* from fuzzy_mf_generate(v,l,r,h) g;
end $$;
