begin;
alter table fuzzy_variables add check (btrim(var_name)<>'');
alter table fuzzy_terms add check (btrim(term_name)<>'');
alter table fuzzy_terms drop constraint fuzzy_terms_var_id_fkey,
  add foreign key(var_id) references fuzzy_variables on delete cascade;
alter table fuzzy_mf_values add foreign key(var_name)
  references fuzzy_variables(var_name) on delete cascade on update cascade;

create function invalidate_grid() returns trigger language plpgsql as $$
begin
  if tg_table_name='fuzzy_variables' then
    delete from fuzzy_mf_values where var_name in (old.var_name,new.var_name);
  else
    perform 1 from fuzzy_variables where var_id in (old.var_id,new.var_id)
      order by var_id for update;
    delete from fuzzy_mf_values where var_name in
      (select var_name from fuzzy_variables where var_id in (old.var_id,new.var_id));
  end if;
  return null;
end $$;
create trigger changed_bounds after update on fuzzy_variables
 for each row execute function invalidate_grid();
create trigger changed_terms after insert or update or delete on fuzzy_terms
 for each row execute function invalidate_grid();

commit;
