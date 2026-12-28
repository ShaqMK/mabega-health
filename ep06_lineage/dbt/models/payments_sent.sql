select paid_date, sum(amount_ksh) as paid_ksh
from {{ source('warehouse', 'payments') }}
group by paid_date
