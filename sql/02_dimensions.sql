CREATE OR REPLACE TABLE dim_customers AS
SELECT
    customer_id,
    customer_unique_id,
    customer_zip_code,
    customer_city,
    customer_state
FROM stg_customers;

CREATE OR REPLACE TABLE dim_products AS
SELECT
    p.product_id,
    p.product_category_pt,
    p.product_category_pt AS product_category_name,
    COALESCE(
        NULLIF(t.product_category_en, ''),
        NULLIF(p.product_category_pt, ''),
        'unknown'
    ) AS product_category,
    p.product_name_length,
    p.product_description_length,
    p.product_photos_qty,
    p.product_weight_g,
    p.product_length_cm,
    p.product_height_cm,
    p.product_width_cm
FROM stg_products AS p
LEFT JOIN stg_category_translation AS t
    ON p.product_category_pt = t.product_category_pt;

CREATE OR REPLACE TABLE dim_sellers AS
SELECT
    seller_id,
    seller_zip_code,
    seller_city,
    seller_state
FROM stg_sellers;