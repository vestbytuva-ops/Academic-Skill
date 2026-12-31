-- One row per person and wave, enforced with UNIQUE(person, wave).
-- A null score is an unobserved measurement.
WITH pairs AS (
    SELECT person,
           MAX(CASE WHEN wave = 'before' THEN score END) AS pre,
           MAX(CASE WHEN wave = 'after' THEN score END) AS post
    FROM scores
    GROUP BY person
)
SELECT COUNT(post - pre) AS n_pairs,
       COUNT(*) - COUNT(post - pre) AS n_incomplete,
       AVG(post - pre) AS mean_change
FROM pairs;
