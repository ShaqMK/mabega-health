select * exclude (reason) from {{ ref('payments_checked') }} where reason is null
