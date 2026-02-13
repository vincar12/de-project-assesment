SELECT 
    s.staff_id,                          
    b.branch_name,                           
    COUNT(t.transaction_id) AS transactions_handled, 
    SUM(t.total_amount) AS total_sales_amount,       
    AVG(t.total_amount) AS avg_transaction_value,    
    s.performance_score                  
FROM 
    staff_records s
LEFT JOIN 
    branch_details b ON s.branch_code = b.branch_code 
LEFT JOIN 
    sales_transactions t ON s.staff_id = t.staff_id  
WHERE 
    s.resignation_date IS NULL          
    AND t.transaction_date >= '2023-01-01' -- Active 2023 staff only         
    AND t.transaction_date <= '2023-12-31'
GROUP BY 
    s.staff_id, 
    b.branch_name, 
    s.performance_score;