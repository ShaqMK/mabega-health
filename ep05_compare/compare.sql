-- What came, next to what each clinic says it sent. Anything this returns needs a phone call.
select clinic_code, day, s.claims as sent, a.claims as came, s.amount_ksh as sent_ksh, a.amount_ksh as came_ksh
from every_clinic_every_day
left join clinic_totals s using (clinic_code, day)
left join arrived a using (clinic_code, day)
where s.claims is distinct from a.claims
   or s.amount_ksh is distinct from a.amount_ksh
   or a.claims is null
