-- every row that arrived, with two counters: is this claim number a repeat? is this visit a repeat?
select *,
    row_number() over (partition by claim_id order by file_day, file_name) as copy_no,
    row_number() over (
        partition by member_no, clinic_code, visit_date, visit_type, medicine_code, quantity, amount_ksh
        order by file_day, file_name, claim_id
    ) as visit_no
from {{ source('landing', 'claims') }}
