select clinic_code, count(*) as claims, sum(amount_ksh) as amount_ksh
from {{ ref('stg_claims') }}
group by clinic_code
