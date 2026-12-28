select sum(claims) as claims, sum(amount_ksh) as amount_ksh
from {{ ref('clinic_month') }}
