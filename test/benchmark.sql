-- Серия 1
EXPLAIN (ANALYZE, TIMING OFF)
SELECT sum(triangular_membership((i%51)-10,0,10,20)) FROM generate_series(1,1000000) AS i;

EXPLAIN (ANALYZE, TIMING OFF)
SELECT sum(trapezoidal_membership((i%51)-10,-10,-10,5,20)) FROM generate_series(1,1000000) AS i;

EXPLAIN (ANALYZE, TIMING OFF)
SELECT sum(gaussian_membership((i%51)-10,20,5)) FROM generate_series(1,1000000) AS i;

EXPLAIN (ANALYZE, TIMING OFF)
SELECT sum(mu) FROM fuzzy_mf_generate('температура',-10,40,0.005);

-- Серия 2
EXPLAIN (ANALYZE, TIMING OFF)
SELECT sum(triangular_membership((i%51)-10,0,10,20)) FROM generate_series(1,1000000) AS i;

EXPLAIN (ANALYZE, TIMING OFF)
SELECT sum(trapezoidal_membership((i%51)-10,-10,-10,5,20)) FROM generate_series(1,1000000) AS i;

EXPLAIN (ANALYZE, TIMING OFF)
SELECT sum(gaussian_membership((i%51)-10,20,5)) FROM generate_series(1,1000000) AS i;

EXPLAIN (ANALYZE, TIMING OFF)
SELECT sum(mu) FROM fuzzy_mf_generate('температура',-10,40,0.005);

-- Серия 3
EXPLAIN (ANALYZE, TIMING OFF)
SELECT sum(triangular_membership((i%51)-10,0,10,20)) FROM generate_series(1,1000000) AS i;

EXPLAIN (ANALYZE, TIMING OFF)
SELECT sum(trapezoidal_membership((i%51)-10,-10,-10,5,20)) FROM generate_series(1,1000000) AS i;

EXPLAIN (ANALYZE, TIMING OFF)
SELECT sum(gaussian_membership((i%51)-10,20,5)) FROM generate_series(1,1000000) AS i;

EXPLAIN (ANALYZE, TIMING OFF)
SELECT sum(mu) FROM fuzzy_mf_generate('температура',-10,40,0.005);
