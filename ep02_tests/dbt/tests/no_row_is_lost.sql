-- arrived = kept + set aside. Fails if a row went missing on the way
select a.n as arrived, k.n as kept, q.n as set_aside
from (select count(*) n from {{ ref('stg_claims') }}) a, (select count(*) n from {{ ref('claims') }}) k, (select count(*) n from {{ ref('claims_quarantine') }}) q
where a.n <> k.n + q.n
