SELECT 
    p1.product_name AS product_a,
    p2.product_name AS product_b,
    COUNT(*) AS co_occurrence_frequency,
    p1.category_l1 AS category 
FROM sales_line_items s1
JOIN sales_line_items s2 ON s1.transaction_id = s2.transaction_id --Same transaction
    AND s1.product_code < s2.product_code --Avoid duplicates and self-pairing
JOIN product_hierarchy p1 ON s1.product_code = p1.product_code 
JOIN product_hierarchy p2 ON s2.product_code = p2.product_code 
GROUP BY 
    p1.product_name, 
    p2.product_name, 
    p1.category_l1
HAVING 
    COUNT(*) >= 10 
ORDER BY 
    co_occurrence_frequency DESC; 