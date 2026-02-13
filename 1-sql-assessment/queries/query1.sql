SELECT 
    b.branch_name,
    SUM(CASE WHEN i.transaction_type = 'IN' THEN i.quantity ELSE 0 END) AS total_incoming,
    SUM(CASE WHEN i.transaction_type = 'OUT' THEN i.quantity ELSE 0 END) AS total_outgoing,
    SUM(CASE 
        WHEN i.transaction_type = 'IN' THEN i.quantity
        WHEN i.transaction_type = 'OUT' THEN -i.quantity 
        WHEN i.transaction_type = 'EXP' THEN -i.quantity 
        ELSE 0 END) AS current_stock_level,
    SUM(CASE WHEN i.transaction_type = 'EXP' THEN i.quantity ELSE 0 END) AS expired_items,
    -- Simple Turnover Rate: Outgoing / Current Stock (handling division by zero)
    CASE 
        WHEN SUM(CASE WHEN i.transaction_type = 'IN' THEN i.quantity ELSE 0 END) = 0 THEN 0
        ELSE CAST(SUM(CASE WHEN i.transaction_type = 'OUT' THEN i.quantity ELSE 0 END) AS FLOAT) / 
             NULLIF(SUM(CASE WHEN i.transaction_type = 'IN' THEN i.quantity ELSE 0 END), 0)
    END AS turnover_rate
FROM 
    branch_details b
JOIN 
    inventory_movements i ON b.branch_code = i.branch_code
WHERE 
    i.transaction_date >= CURRENT_DATE - INTERVAL '3 months'
GROUP BY 
    b.branch_code, b.branch_name
ORDER BY 
    turnover_rate DESC;