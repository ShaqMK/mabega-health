select visit_type, count(claim_id) as visits
from {{ ref('stg_claims') }}
group by visit_type
