CREATE OR REPLACE TABLE stg_orders AS
SELECT
    order_id,
    customer_id,
    order_status,
    TRY_CAST(order_purchase_timestamp AS TIMESTAMP) AS order_purchase_timestamp,
    TRY_CAST(order_approved_at AS TIMESTAMP) AS order_approved_at,
    TRY_CAST(order_delivered_carrier_date AS TIMESTAMP) AS order_delivered_carrier_date,
    TRY_CAST(order_delivered_customer_date AS TIMESTAMP) AS order_delivered_customer_date,
    TRY_CAST(order_estimated_delivery_date AS TIMESTAMP) AS order_estimated_delivery_date
FROM read_csv_auto(
    'data/raw/olist/olist_orders_dataset.csv',
    header = true
);

CREATE OR REPLACE TABLE stg_order_items AS
SELECT
    order_id,
    TRY_CAST(order_item_id AS INTEGER) AS order_item_id,
    product_id,
    seller_id,
    TRY_CAST(shipping_limit_date AS TIMESTAMP) AS shipping_limit_date,
    TRY_CAST(price AS DOUBLE) AS price,
    TRY_CAST(freight_value AS DOUBLE) AS freight_value
FROM read_csv_auto(
    'data/raw/olist/olist_order_items_dataset.csv',
    header = true
);

CREATE OR REPLACE TABLE stg_payments AS
SELECT
    order_id,
    TRY_CAST(payment_sequential AS INTEGER) AS payment_sequential,
    payment_type,
    TRY_CAST(payment_installments AS INTEGER) AS payment_installments,
    TRY_CAST(payment_value AS DOUBLE) AS payment_value
FROM read_csv_auto(
    'data/raw/olist/olist_order_payments_dataset.csv',
    header = true
);

CREATE OR REPLACE TABLE stg_reviews AS
SELECT
    review_id,
    order_id,
    TRY_CAST(review_score AS INTEGER) AS review_score,
    review_comment_title,
    review_comment_message,
    TRY_CAST(review_creation_date AS TIMESTAMP) AS review_creation_date,
    TRY_CAST(review_answer_timestamp AS TIMESTAMP) AS review_answer_timestamp
FROM read_csv_auto(
    'data/raw/olist/olist_order_reviews_dataset.csv',
    header = true
);

CREATE OR REPLACE TABLE stg_customers AS
SELECT
    customer_id,
    customer_unique_id,
    customer_zip_code_prefix AS customer_zip_code,
    customer_city,
    customer_state
FROM read_csv_auto(
    'data/raw/olist/olist_customers_dataset.csv',
    header = true
);

CREATE OR REPLACE TABLE stg_products AS
SELECT
    product_id,
    product_category_name AS product_category_pt,
    TRY_CAST(product_name_lenght AS INTEGER) AS product_name_length,
    TRY_CAST(product_description_lenght AS INTEGER) AS product_description_length,
    TRY_CAST(product_photos_qty AS INTEGER) AS product_photos_qty,
    TRY_CAST(product_weight_g AS DOUBLE) AS product_weight_g,
    TRY_CAST(product_length_cm AS DOUBLE) AS product_length_cm,
    TRY_CAST(product_height_cm AS DOUBLE) AS product_height_cm,
    TRY_CAST(product_width_cm AS DOUBLE) AS product_width_cm
FROM read_csv_auto(
    'data/raw/olist/olist_products_dataset.csv',
    header = true
);

CREATE OR REPLACE TABLE stg_sellers AS
SELECT
    seller_id,
    seller_zip_code_prefix AS seller_zip_code,
    seller_city,
    seller_state
FROM read_csv_auto(
    'data/raw/olist/olist_sellers_dataset.csv',
    header = true
);

CREATE OR REPLACE TABLE stg_category_translation AS
SELECT
    product_category_name AS product_category_pt,
    product_category_name_english AS product_category_en
FROM read_csv_auto(
    'data/raw/olist/product_category_name_translation.csv',
    header = true
);

CREATE OR REPLACE TABLE stg_geolocation AS
SELECT
    geolocation_zip_code_prefix AS zip_code,
    TRY_CAST(geolocation_lat AS DOUBLE) AS latitude,
    TRY_CAST(geolocation_lng AS DOUBLE) AS longitude,
    geolocation_city AS city,
    geolocation_state AS state
FROM read_csv_auto(
    'data/raw/olist/olist_geolocation_dataset.csv',
    header = true
);