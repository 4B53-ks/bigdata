USE nearme_index;

-- Average distance by facility category
SELECT AVG(hospital_distance_km) AS avg_hospital_km,
       AVG(school_distance_km) AS avg_school_km,
       AVG(bank_distance_km) AS avg_bank_km
FROM grid_accessibility;

-- Accessibility categories
SELECT CASE
         WHEN accessibility_score >= 90 THEN 'Good'
         WHEN accessibility_score >= 70 THEN 'Moderate'
         ELSE 'Poor'
       END AS accessibility_category,
       COUNT(*) AS grid_count,
       SUM(population) AS population
FROM grid_accessibility
GROUP BY CASE
           WHEN accessibility_score >= 90 THEN 'Good'
           WHEN accessibility_score >= 70 THEN 'Moderate'
           ELSE 'Poor'
         END;

-- Underserved population
SELECT SUM(CASE WHEN underserved = 1 THEN population ELSE 0 END) AS underserved_population
FROM grid_accessibility;

-- Worst-served grid cells
SELECT grid_id, grid_latitude, grid_longitude,
       GREATEST(hospital_distance_km, school_distance_km, bank_distance_km) AS worst_distance,
       population
FROM grid_accessibility
ORDER BY worst_distance DESC
LIMIT 20;

-- Population-weighted average and facility distribution
SELECT COUNT(*) AS facility_grid_count,
       SUM(population) AS represented_population,
       AVG(accessibility_score) AS average_score
FROM grid_accessibility;
