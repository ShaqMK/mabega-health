select s.*,
    case
        when copy_no > 1 then 'claim number already seen'
        when visit_no > 1 then 'same visit, new number'
        when amount_ksh is null then 'no amount'
        when amount_ksh <= 0 then 'amount not above zero'
        when m.member_no is null then 'unknown member'
    end as reason
from {{ ref('stg_claims') }} s
left join {{ source('landing', 'members') }} m using (member_no)
