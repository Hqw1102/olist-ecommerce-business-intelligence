CREATE OR REPLACE VIEW vw_late_delivery_features_split AS
SELECT
    v.* EXCLUDE (dataset_split),
    CASE
        WHEN v.purchase_date < DATE '2018-01-01'
            THEN 'train'
        WHEN v.purchase_date < DATE '2018-04-01'
            THEN 'validation'
        ELSE 'test'
    END AS dataset_split
FROM vw_late_delivery_features AS v;