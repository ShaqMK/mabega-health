select * from {{ source('landing', 'claims') }}
where visit_date between date '2026-11-01' and date '2026-11-30'
