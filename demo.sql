
-- 1
SELECT v.var_name, t.term_name, t.mf_type, t.p1, t.p2, t.p3, t.p4
FROM fuzzy_variables AS v
JOIN fuzzy_terms AS t ON t.var_id = v.var_id
ORDER BY v.var_id, t.term_id;

-- 2
SELECT triangular_membership(3000, 2000, 4000, 6000) AS triangle,
       trapezoidal_membership(-10, -10, -10, 5, 20) AS trapezoid,
       round(gaussian_membership(25, 20, 5)::numeric, 6) AS gaussian;

-- 3
SELECT term, round(mu::numeric, 6) AS degree
FROM fuzzy_membership('температура', 25)
ORDER BY mu DESC, term;

-- 4
SELECT term, x, round(mu::numeric, 6) AS degree
FROM fuzzy_mf_generate('температура', 20, 30, 5)
ORDER BY x, mu DESC, term;

-- 5
CALL fuzzy_mf_materialize('температура', 0.5);
SELECT count(DISTINCT x) AS points, count(*) AS total_rows,
       min(mu) AS min_mu, max(mu) AS max_mu
FROM fuzzy_mf_values WHERE var_name = 'температура';

-- 6
SELECT p.name, p.price, f.mu
FROM products AS p
CROSS JOIN LATERAL fuzzy_membership('цена', p.price::float8) AS f
WHERE f.term = 'умеренно дорогой' AND f.mu >= 0.5
ORDER BY p.price;

-- 7
EXPLAIN (ANALYZE, TIMING OFF)
SELECT sum(gaussian_membership((i % 51) - 10, 20, 5))
FROM generate_series(1, 1000000) AS i;

-- 8. Стр. 21. Только отдельно в конце. Убрать два дефиса перед SELECT.
-- Ожидаемая ошибка invalid sigma. При открытой транзакции выполнить ROLLBACK.
-- SELECT gaussian_membership(25, 20, 0);

-- 9. Дополнительные запросы для классификации и выгрузки.
select triangular_membership(3000,2000,4000,6000);
select * from fuzzy_membership('температура',25) order by mu desc,term limit 1;
select * from fuzzy_mf_values where var_name='температура' order by term,x;
select term,x,mu from fuzzy_mf_generate('температура',-10,40,0.5) order by term,x;
