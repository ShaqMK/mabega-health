select count(*) as claims, sum(amount_ksh) as amount_ksh
from {{ ref('claims' if var('quarantine', true) else 'stg_claims') }}
where visit_date between date '{{ var("first_day") }}' and date '{{ var("last_day") }}'
