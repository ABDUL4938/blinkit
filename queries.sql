
USE blinkit_ops;

-- A4(a): Find orders with missing store references
SELECT COUNT(*) AS missing_store_orders
FROM orders o
LEFT JOIN dark_stores ds
    ON o.store_id = ds.store_id
WHERE ds.store_id IS NULL;

-- A4(b): Count orders for every dark store
SELECT
    ds.store_id,
    ds.store_name,
    COUNT(o.order_id) AS total_orders
FROM dark_stores ds
LEFT JOIN orders o
    ON ds.store_id = o.store_id
GROUP BY ds.store_id, ds.store_name
ORDER BY total_orders ASC, ds.store_id ASC;

-- A4(c): Compare COUNT(*) and COUNT(order_id)
SELECT
    ds.store_id,
    ds.store_name,
    COUNT(*) AS count_star,
    COUNT(o.order_id) AS count_order_id
FROM dark_stores ds
LEFT JOIN orders o
    ON ds.store_id = o.store_id
GROUP BY ds.store_id, ds.store_name
ORDER BY ds.store_id;

-- A5: Transaction and rollback test

START TRANSACTION;

-- Count matching orders before deletion
SELECT COUNT(*) AS before_delete
FROM orders
WHERE store_id = 16 AND order_week = 8;

-- Delete matching orders
DELETE FROM orders
WHERE store_id = 16 AND order_week = 8;

-- Count after deletion
SELECT COUNT(*) AS after_delete
FROM orders;

-- Roll back the deletion
ROLLBACK;

-- Verify original total is restored
SELECT COUNT(*) AS after_rollback
FROM orders;

-- C1: City-level delivery performance

SELECT
    c.city,
    COUNT(o.order_id) AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
    ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders o
JOIN dark_stores ds
    ON o.store_id = ds.store_id
JOIN clusters c
    ON ds.cluster_id = c.cluster_id
GROUP BY c.city
ORDER BY c.city;

-- C2: Hour-level delivery performance

SELECT
    o.order_hour,
    COUNT(o.order_id) AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
    ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders o
GROUP BY o.order_hour
ORDER BY o.order_hour;
-- C3: Cluster-level delivery performance

SELECT
    c.cluster_name,
    COUNT(o.order_id) AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
    ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders o
JOIN dark_stores ds
    ON o.store_id = ds.store_id
JOIN clusters c
    ON ds.cluster_id = c.cluster_id
GROUP BY c.cluster_id, c.cluster_name
ORDER BY compliance_pct ASC;
-- C4: Category-level delivery performance

SELECT
    cat.category_name,
    COUNT(o.order_id) AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
    ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders o
JOIN categories cat
    ON o.category_id = cat.category_id
GROUP BY cat.category_id, cat.category_name
ORDER BY compliance_pct ASC;
-- C5: Top 3 cluster and day-part bottlenecks

WITH cell_performance AS (
    SELECT
        c.cluster_name,
        o.day_part,
        COUNT(o.order_id) AS orders,
        ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
        ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes,
        SUM(CASE WHEN o.within_10_min = 0 THEN 1 ELSE 0 END) AS late_orders
    FROM orders o
    JOIN dark_stores ds
        ON o.store_id = ds.store_id
    JOIN clusters c
        ON ds.cluster_id = c.cluster_id
    GROUP BY c.cluster_id, c.cluster_name, o.day_part
    HAVING COUNT(o.order_id) >= 100
),
ranked_cells AS (
    SELECT
        *,
        RANK() OVER (ORDER BY compliance_pct ASC) AS bottleneck_rank
    FROM cell_performance
)
SELECT
    bottleneck_rank,
    cluster_name,
    day_part,
    orders,
    compliance_pct,
    avg_delivery_minutes,
    late_orders
FROM ranked_cells
WHERE bottleneck_rank <= 3
ORDER BY bottleneck_rank;
-- C6: Worst-performing cluster in each city

WITH cluster_performance AS (
    SELECT
        c.city,
        c.cluster_name,
        COUNT(o.order_id) AS orders,
        ROUND(
            100.0 * SUM(o.within_10_min) / COUNT(*), 1
        ) AS compliance_pct
    FROM orders o
    JOIN dark_stores ds
        ON o.store_id = ds.store_id
    JOIN clusters c
        ON ds.cluster_id = c.cluster_id
    GROUP BY c.city, c.cluster_id, c.cluster_name
),
ranked_clusters AS (
    SELECT
        *,
        RANK() OVER (
            PARTITION BY city
            ORDER BY compliance_pct ASC
        ) AS city_rank
    FROM cluster_performance
)
SELECT
    city,
    cluster_name,
    orders,
    compliance_pct
FROM ranked_clusters
WHERE city_rank = 1
ORDER BY city;
-- C7: Stores more than 20 percentage points below network compliance

WITH store_performance AS (
    SELECT
        ds.store_id,
        ds.store_name,
        COUNT(o.order_id) AS orders,
        ROUND(
            100.0 * SUM(o.within_10_min) / COUNT(*), 1
        ) AS compliance_pct
    FROM dark_stores ds
    JOIN orders o
        ON ds.store_id = o.store_id
    GROUP BY ds.store_id, ds.store_name
)
SELECT
    store_id,
    store_name,
    orders,
    compliance_pct
FROM store_performance
WHERE compliance_pct < (
    SELECT
        100.0 * SUM(within_10_min) / COUNT(*) - 20
    FROM orders
)
ORDER BY compliance_pct ASC;
-- C8: Weekly delivery performance by city

SELECT
    c.city,
    o.order_week,
    COUNT(o.order_id) AS orders,
    ROUND(
        100.0 * SUM(o.within_10_min) / COUNT(*), 1
    ) AS compliance_pct,
    ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders o
JOIN dark_stores ds
    ON o.store_id = ds.store_id
JOIN clusters c
    ON ds.cluster_id = c.cluster_id
GROUP BY c.city, o.order_week
ORDER BY c.city, o.order_week;
-- C9: Top 3 bottleneck cells by late orders and late-order value

SELECT
    c.cluster_name,
    o.day_part,
    COUNT(o.order_id) AS total_orders,
    SUM(CASE WHEN o.within_10_min = 0 THEN 1 ELSE 0 END) AS late_orders,
    SUM(
        CASE
            WHEN o.within_10_min = 0 THEN o.order_value_inr
            ELSE 0
        END
    ) AS late_order_value_inr
FROM orders o
JOIN dark_stores ds
    ON o.store_id = ds.store_id
JOIN clusters c
    ON ds.cluster_id = c.cluster_id
GROUP BY c.cluster_id, c.cluster_name, o.day_part
ORDER BY late_orders DESC
LIMIT 3;
-- C9(b): Total late orders across the network

SELECT
    COUNT(*) AS total_orders,
    SUM(CASE WHEN within_10_min = 0 THEN 1 ELSE 0 END) AS total_late_orders,
    ROUND(
        100.0 * SUM(CASE WHEN within_10_min = 0 THEN 1 ELSE 0 END)
        / COUNT(*), 1
    ) AS late_order_pct
FROM orders;
-- C10(a): Distinct counts and selectivity

SELECT
    COUNT(*) AS total_rows,

    COUNT(DISTINCT order_id) AS distinct_order_id,
    ROUND(COUNT(DISTINCT order_id) / COUNT(*), 4) AS order_id_selectivity,

    COUNT(DISTINCT store_id) AS distinct_store_id,
    ROUND(COUNT(DISTINCT store_id) / COUNT(*), 4) AS store_id_selectivity,

    COUNT(DISTINCT category_id) AS distinct_category_id,
    ROUND(COUNT(DISTINCT category_id) / COUNT(*), 4) AS category_id_selectivity,

    COUNT(DISTINCT order_hour) AS distinct_order_hour,
    ROUND(COUNT(DISTINCT order_hour) / COUNT(*), 4) AS order_hour_selectivity,

    COUNT(DISTINCT day_part) AS distinct_day_part,
    ROUND(COUNT(DISTINCT day_part) / COUNT(*), 4) AS day_part_selectivity

FROM orders;
-- C10(b): Create composite index

CREATE INDEX idx_orders_store_hour
ON orders (store_id, order_hour);

-- Verify the index
SHOW INDEX FROM orders;
-- C10(c): Composite index explanation
--
-- 1. A query filtering by store_id alone can use the composite index
--    because store_id is the leftmost column.
--
-- 2. A query filtering by both store_id and order_hour can use
--    both columns of the composite index efficiently.
--
-- 3. A query filtering only by order_hour generally cannot use
--    this composite index efficiently because order_hour is not
--    the leftmost column.
-- D1-H2: Fresh Produce vs other categories outside Koramangala-HSR Afternoon

SELECT
    CASE
        WHEN cat.category_name = 'Fresh Produce'
            THEN 'Fresh Produce'
        ELSE 'All Other Categories'
    END AS category_group,
    COUNT(o.order_id) AS orders,
    ROUND(
        100.0 * SUM(o.within_10_min) / COUNT(*), 1
    ) AS compliance_pct,
    ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders o
JOIN dark_stores ds
    ON o.store_id = ds.store_id
JOIN clusters c
    ON ds.cluster_id = c.cluster_id
JOIN categories cat
    ON o.category_id = cat.category_id
WHERE NOT (
    c.cluster_name = 'Koramangala-HSR'
    AND o.day_part = 'Afternoon'
)
GROUP BY category_group
ORDER BY category_group;
