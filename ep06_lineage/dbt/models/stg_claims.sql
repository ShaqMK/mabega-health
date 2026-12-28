select claim_id, member_no, clinic_code, visit_date, visit_type, medicine_code, quantity, amount_ksh
from {{ source('warehouse', 'claims') }}
