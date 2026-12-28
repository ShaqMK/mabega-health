select c.clinic_code, sum(c.amount_ksh) as claimed_ksh, sum(p.amount_ksh) as paid_ksh
from {{ ref('stg_claims') }} c
left join {{ source('warehouse', 'payments') }} p on p.claim_id = c.claim_id
group by c.clinic_code
