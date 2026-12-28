select c.clinic_code, c.claims, c.amount_ksh as claimed_ksh, coalesce(p.paid_ksh, 0) as paid_ksh
from {{ ref('clinic_month') }} c
left join (
    select s.clinic_code, sum(p.amount_ksh) as paid_ksh
    from {{ ref('stg_payments') }} p join {{ ref('stg_claims') }} s using (claim_id) group by 1
) p using (clinic_code)
