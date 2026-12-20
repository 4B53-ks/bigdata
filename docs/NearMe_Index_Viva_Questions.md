# NearMe Index - Viva Questions

1. **What is NearMe Index?** It is a Spark/Hadoop project that measures grid-level access to selected essential facilities.
2. **Why is HDFS used?** It provides distributed persistent storage and dataset locations shared across cluster components.
3. **What is HDFS not shown as?** The project does not claim HDFS success while `0.0.0.0` connectivity is unresolved.
4. **What is a NameNode?** It manages namespace and metadata; DataNodes store blocks.
5. **Why not use Pandas for Spark processing?** Pandas is supporting/local analytics; core grid-facility processing uses Spark DataFrames.
6. **What is Parquet?** A columnar, compressed, schema-preserving format suitable for analytical scans.
7. **Why partition Parquet?** Partition pruning can skip directories when filters match partition columns.
8. **What is a Spark partition?** An in-memory distributed chunk used for parallel task execution.
9. **What is a transformation?** A lazy DataFrame operation such as select, filter or join.
10. **What is an action?** An operation such as count or write that starts execution.
11. **What is a shuffle?** Data movement for operations such as joins and aggregations requiring records by key.
12. **Why cache?** Reused DataFrames can avoid recomputation, at memory/disk cost.
13. **What is adaptive query execution?** Spark runtime can adjust partitioning and join strategy based on actual statistics.
14. **Why spatial buckets?** They limit candidate facilities to a nearby geographical area.
15. **How are adjacent buckets handled?** A 3×3 set of offsets is considered around each grid bucket.
16. **What could bucket boundaries miss?** Poor offset or joining implementation can miss candidate coverage; exact validation is required.
17. **What is Haversine?** It calculates great-circle angular distance on an approximate spherical Earth.
18. **Why is Earth radius 6371.0088 km used?** It is a standard mean Earth radius consistent for Haversine calculations.
19. **What is a 1 km grid limitation?** The current longitude/latitude approximation is not clipped or projected by a production GIS library.
20. **What CRS should future work use?** A suitable projected CRS such as a UTM zone should be used for accurate metre grids.
21. **Why not show district population per grid as exact?** District totals lack cell-level allocation; a documented estimate is required.
22. **What population estimate is used?** A supplied district total is evenly divided among generated demonstration grid cells.
23. **What is source attribution?** Facilities and population inputs retain source and collection metadata.
24. **What is an external Hive table?** Hive manages metadata but data remains under a specified external location.
25. **Why MSCK REPAIR?** It discovers partition directories so Hive partitions become visible.
26. **Which Hive clauses are demonstrated?** External locations, partitioning, CASE, GROUP BY, aggregates and worst-grid ordering.
27. **What is KMeans?** Iterative partitioning minimizes within-cluster squared distance around centroids.
28. **Why standardize features?** Variables with large scales could otherwise dominate Euclidean clustering.
29. **What is silhouette score?** It compares a point’s within-cluster cohesion to separation from neighboring clusters.
30. **How are cluster labels assigned?** Labels are derived from underserved ratio and mean distance, not promised by KMeans.
31. **What is greedy facility placement?** It repeatedly chooses a candidate providing greatest additional coverage.
32. **Why is it not optimal?** Later candidates may have better combinations not considered by a greedy local choice.
33. **How is double counting prevented?** Newly covered grid identifiers are maintained and excluded from later coverage totals.
34. **What is the current access score?** $100-\min(100,d_h+d_s+d_b)$, not a universal standard.
35. **What is underserved threshold?** A grid is underserved if the greatest category distance exceeds 5 km.
36. **What is a naive benchmark?** It cross joins grids and facilities and finds minimum distance.
37. **What is optimized benchmark?** It joins through spatial buckets before Haversine.
38. **Why are benchmark numbers not multi-node claims?** Local[*] runs on one machine and only demonstrates single-machine Spark behavior.
39. **What candidate comparison is reported?** Grid count multiplied by facility count for the naive full cross join.
40. **Why was bucket benchmark coverage reported as not validated?** Optimized output had 192 rows versus 500 naive rows in the available run.
41. **What should be fixed before presenting validation?** Ensure all expected grids have candidates or explicit 9999 outputs and compare exact nearest values.
42. **What is lazy evaluation's benefit?** Spark can optimize a chain rather than immediately execute every operation.
43. **What is partition pruning?** Filtering by partition column can avoid reading irrelevant partition directories.
44. **What is repartitioning used for?** It changes parallelism and grouping for processing or storage.
45. **Why could HDFS integration fail?** The active client endpoint uses `0.0.0.0`, which is not a reliable/verified client target.
46. **What was changed in Hadoop/Hive config?** No installed configuration was overwritten.
47. **Why can Hive table location fail?** Metastore, HDFS permissions and physical Parquet location may differ.
48. **What does a dashboard statistic need?** It must come from pipeline output, not a hardcoded display value.
49. **What are major future improvements?** Accurate CRS/boundary, gridded population, exact spatial join and reachable HDFS/Hive.
50. **What is the central project limitation?** A complete conceptual pipeline exists, but HDFS/Hive live integration and exact spatial bucket validation are not verified.
