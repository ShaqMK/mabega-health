select * exclude (copy_no, visit_no), current_timestamp as set_aside_at from {{ ref('claims_checked') }} where reason is not null
