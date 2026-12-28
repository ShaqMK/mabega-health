-- compares only with claims that passed, so that a bad claim isn't blamed on its payment
select p.*, case when p.amount_ksh > c.amount_ksh then 'larger than its claim' end as reason
from {{ source('landing', 'payments') }} p
left join {{ ref('claims') }} c using (claim_id)
