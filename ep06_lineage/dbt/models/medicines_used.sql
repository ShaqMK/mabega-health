select medicine_code, sum(quantity) as packs
from {{ ref('stg_claims') }}
group by medicine_code
