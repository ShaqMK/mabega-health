select * from {{ ref('payments_checked') }} where reason is not null
