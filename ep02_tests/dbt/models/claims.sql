select * exclude (reason, copy_no, visit_no) from {{ ref('claims_checked') }} where reason is null
