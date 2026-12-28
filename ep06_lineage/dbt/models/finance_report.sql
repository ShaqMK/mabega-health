select date_trunc('month', visit_date) as month, sum(amount_ksh) as claimed_ksh
from {{ ref('stg_claims') }}
group by 1
