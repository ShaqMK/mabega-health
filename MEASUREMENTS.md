# Measured results

Every measured number shown on screen, from running the scripts in this repo on 27 December 2026.

**Machine:** Linux, 2 CPU cores, 7 GB of memory, Python 3.13. **Versions:** see `requirements.txt`.

Counts and totals should match yours. Seconds won't.

## The data

61,677 claims in October (KSh 150,120,855), all clean. 58,803 claims in November (KSh 143,114,960 before the errors), with 20 errors planted. 20 clinics.

## Episode 0

| What | Result |
|---|---|
| November on the finance report | 58,636 claims, KSh 151,170,050 |
| November really | 58,803 claims, KSh 143,114,960 |
| Too high by | KSh 8,055,090 |
| Errors found with no checks | 1 of 20: the renamed column, because the load stopped |
| GX Core, clinic C07, 13 November | 26 of 120 rows refused. 35 rows were wrong, so 9 slipped under the 20,000 limit |
| dbt, 3 tests | 6 missing amounts, 97 unknown members, 281 repeated claim numbers |
| Contract | The renamed file fails 2 of 14 checks; renaming the column in the contract exits with 1 |
| C15 and C16 swapped, 25 to 30 November | KSh 1,963,495 together, right. Each one is wrong by 388,635 |
| Freshness, 20 November 08:00 | C01's newest file is 26.2 hours old, every other clinic's at most 4.9 |
| Lineage | 12 events; 4 tables depend on the claims feed, one of them the finance report |

"With no checks" means the plain pipeline in `pipeline/load_plain.py`. It counts an error as found only if the load stops. A pipeline that loads by position, not by column name, might miss the renamed column too; that wasn't tested.

```text

1. The pipeline as it is, with no checks
   on the report: 58,636 claims, KSh 151,170,050
   really:        58,803 claims, KSh 143,114,960
   difference:    KSh 8,055,090
   the load stopped: 2026-11-20 claims_C05.csv | Binder Error: Table "claims" does not have a column with name "amount"
   1  The payments file arrives with no rows        -
   2  Yesterday's claims, sent under today's name   -
   3  The same claims file, sent twice              -
   4  The same claims, with new claim numbers       -
   5  One clinic sends nothing                      -
   6  A file is cut off halfway                     -
   7  A file arrives five hours late                -
   8  amount_ksh becomes amount                     found by the load stopping
   9  3 November becomes 11 March                   -
  10  Member numbers lose their leading zeros       -
  11  Medicine amounts in cents, not shillings      -
  12  Every amount from every clinic is doubled     -
  13  Claim amounts below zero                      -
  14  Claims with no amount                         -
  15  A visit type nobody agreed                    -
  16  Claims for members who don't exist            -
  17  Two clinics' codes are swapped                -
  18  Payments larger than their claims             -
  19  Amounts creep up 2% a day                     -
  20  One amount with two digits swapped            -
  SCORE: 1 of 20

2. Checking a file at the door: GX Core
   C07 2026-11-12 success=True, 0 of 119 rows outside 1 to 20,000 (27 are pharmacy rows)
   C07 2026-11-13 success=False, 26 of 120 rows outside 1 to 20,000 (35 are pharmacy rows)
   largest amount in October: 17600

3. Testing the tables: dbt
   1 of 3 FAIL 6 not_null_stg_claims_amount_ksh ................................... [FAIL 6 in 0.10s]
   2 of 3 FAIL 97 relationships_stg_claims_member_no__member_no__source_landing_members_  [FAIL 97 in 0.12s]
   3 of 3 FAIL 281 unique_stg_claims_claim_id ..................................... [FAIL 281 in 0.04s]
   Got 6 results, configured to fail if != 0
   Got 97 results, configured to fail if != 0
   Got 281 results, configured to fail if != 0
   Done. PASS=0 WARN=0 ERROR=3 SKIP=0 NO-OP=0 REUSED=0 TOTAL=3

4. A contract
   C05 on 19 November: exit code 0
      🟢 Data contract is valid. Ran 14 checks. Took 0.755361 seconds.
   C05 on 20 November: exit code 1
      | failed | Check that field 'amount_ksh' is present | amount_ksh | Required column 'amount_ksh' is missing |
      | failed | Check that field amount_ksh has no missing values | amount_ksh | Actual missing_count(amount_ksh) was 154, expected |
      🔴 Data contract is invalid, found the following errors:
   renaming amount_ksh in the contract: exit code 1
      Perspective: consumer
      Summary
      [ 1 Error ]  [ 2 Info ]
      │ INFO     │ Added   │ schema.claims.properties.amount     │
      │ ERROR    │ Removed │ schema.claims.properties.amount_ksh │
      │ INFO     │ Updated │ version                             │

5. Right total, wrong rows: 25 to 30 November
   on the report  {'C15': 787430, 'C16': 1176065} together 1963495
   really         {'C15': 1176065, 'C16': 787430} together 1963495

6. Freshness: 20 November, 08:00
   hours since the newest file: C01 26.2, the other 19 clinics at most 4.9

7. Lineage: what is affected if the claims feed is wrong?
   12 OpenLineage events
   claims -> stg_claims
   clinic_month -> clinic_statements
   clinic_month -> finance_report
   payments -> stg_payments
   stg_claims -> clinic_month
   stg_claims -> clinic_statements
   stg_payments -> clinic_statements
   downstream of claims: ['stg_claims', 'clinic_month', 'clinic_statements', 'finance_report']
```

## Episode 1

Each mistake planted alone in a clean November. 2 of 20 move the month's total by more than 1%. 7 don't move it at all; one of those is the renamed column, which stopped the load and was fixed by hand.

```text
November, clean: 58,803 claims, KSh 143,114,960

    mistake                                        claims   total, KSh       %  clinics wrong  payments, KSh  joined to members  stops?
  1 The payments file arrives with no rows             +0           +0  +0.00%              0     -4,756,620                 +0  
  2 Yesterday's claims, sent under today's name       +11       +8,265  +0.01%              1             +0             +8,265  
  3 The same claims file, sent twice                 +168     +444,235  +0.31%              1             +0           +444,235  
  4 The same claims, with new claim numbers          +149     +332,805  +0.23%              1             +0           +332,805  
  5 One clinic sends nothing                          -95     -200,810  -0.14%              1             +0           -200,810  
  6 A file is cut off halfway                         -87     -238,905  -0.17%              1             +0           -238,905  
  7 A file arrives five hours late                   -210     -541,915  -0.38%              1             +0           -541,915  
  8 amount_ksh becomes amount                          +0           +0  +0.00%              0             +0                 +0  STOPS
  9 3 November becomes 11 March                      -103     -235,450  -0.16%              1             +0           -235,450  
 10 Member numbers lose their leading zeros            +0           +0  +0.00%              0             +0           -209,030  
 11 Medicine amounts in cents, not shillings           +0   +1,920,600  +1.34%              1             +0         +1,920,600  
 12 Every amount from every clinic is doubled          +0   +6,170,535  +4.31%             20             +0         +6,170,535  
 13 Claim amounts below zero                           +0      -40,110  -0.03%              1             +0            -40,110  
 14 Claims with no amount                              +0       -9,525  -0.01%              1             +0             -9,525  
 15 A visit type nobody agreed                         +0           +0  +0.00%              0             +0                 +0  
 16 Claims for members who don't exist                 +0           +0  +0.00%              0             +0            -20,160  
 17 Two clinics' codes are swapped                     +0           +0  +0.00%              2             +0                 +0  
 18 Payments larger than their claims                  +0           +0  +0.00%              0         +7,930                 +0  
 19 Amounts creep up 2% a day                          +0     +438,720  +0.31%              1             +0           +438,720  
 20 One amount with two digits swapped                 +0         +900  +0.00%              1             +0               +900  

move the total by more than 1%: 2 of 20. Don't move it at all: 7 of 20. Pushes up +9,316,060, pushes down -1,266,715
```

Looking at the table before writing rules. `SUMMARIZE` estimates the number of different values, so it says 17 clinics where there are 20.

```text

=== 2026-10
  column_name            min            max  approx_unique  null_percentage
     claim_id      CL0000001      CL0061677          69223             0.00
    member_no        0001010        0099987          20312             0.00
  clinic_code            C01            C20             17             0.00
   visit_date     2026-10-01     2026-10-31             33             0.00
   visit_type   consultation       pharmacy              5             0.00
medicine_code        MED-001        MED-120            104            72.11
     quantity              1              6              5            72.11
   amount_ksh             30          17600            556             0.00
     file_day     2026-10-01     2026-10-31             33             0.00
    file_name claims_C01.csv claims_C20.csv             20             0.00
  visit_type  claims
consultation   24728
    pharmacy   17199
         lab   13682
      dental    3625
     optical    2443
 digits  claims
      7   61677

=== 2026-11
  column_name            min            max  approx_unique  null_percentage
     claim_id      CL0061678      CL9000148          55654             0.00
    member_no        0001010          99965          22629             0.00
  clinic_code            C01            C20             17             0.00
   visit_date     2026-03-11     2026-11-30             31             0.00
   visit_type   consultation     tele-visit              6             0.00
medicine_code        MED-001        MED-120            104            72.10
     quantity              1              6              5            72.10
   amount_ksh         -11200         200000           1129             0.01
     file_day     2026-11-01     2026-11-30             29             0.00
    file_name claims_C01.csv claims_C20.csv             21             0.00
  visit_type  claims
consultation   23534
    pharmacy   16385
         lab   12963
      dental    3484
     optical    2364
  tele-visit       9
 digits  claims
      4       8
      5      82
      7   58649

=== 8 to 11 November, by visit date: report and truth
   2026-11-08 report (43, 94610) really (43, 94610)
   2026-11-09 report (226, 504740) really (113, 252370)
   2026-11-11 report (100, 216610) really (102, 244105)
   missing days on the report: ['2026-11-10']
```

## Episode 2

dbt Core 1.12.8 with DuckDB. On 28 December the same project ran on dbt version 2 (dbt-oss 2.0.15) in Docker 29.7.2 on a Windows PC (6 CPUs, 8 GB for Docker), with the same failures, the same report and the same quarantine. Only 3 of the 4 oversized payments were found: the fourth belongs to a claim that never reached the table.

```text
really: 58,803 claims, KSh 143,114,960

1. STOP: every test is an error
  
   2 of 16 FAIL 6 not_null_stg_claims_amount_ksh .................................. [FAIL 6 in 0.07s]
   3 of 16 FAIL 97 relationships_stg_claims_member_no__member_no__source_landing_members_  [FAIL 97 in 0.08s]
   4 of 16 FAIL 281 unique_stg_claims_claim_id .................................... [FAIL 281 in 0.04s]
   5 of 16 SKIP relation main.claims_checked ...................................... [SKIP]
   6 of 16 SKIP relation main.finance_report ...................................... [SKIP]
   7 of 16 SKIP relation main.claims .............................................. [SKIP]
   8 of 16 SKIP relation main.claims_quarantine ................................... [SKIP]
   10 of 16 SKIP test not_null_claims_claim_id .................................... [SKIP]
   11 of 16 SKIP test relationships_claims_member_no__member_no__source_landing_members_  [SKIP]
   9 of 16 SKIP test not_null_claims_amount_ksh ................................... [SKIP]
   12 of 16 SKIP test unique_claims_claim_id ...................................... [SKIP]
   13 of 16 SKIP test no_row_is_lost .............................................. [SKIP]
   14 of 16 SKIP relation main.payments_checked ................................... [SKIP]
   16 of 16 SKIP relation main.payments_quarantine ................................ [SKIP]
   15 of 16 SKIP relation main.payments ........................................... [SKIP]
   Done. PASS=1 WARN=0 ERROR=3 SKIP=12 NO-OP=0 REUSED=0 TOTAL=16
   exit code 1 | is there a finance report? False

2. WARN: the same tests, as warnings
  
   2 of 16 WARN 6 not_null_stg_claims_amount_ksh .................................. [WARN 6 in 0.07s]
   3 of 16 WARN 97 relationships_stg_claims_member_no__member_no__source_landing_members_  [WARN 97 in 0.09s]
   4 of 16 WARN 281 unique_stg_claims_claim_id .................................... [WARN 281 in 0.03s]
   Done. PASS=13 WARN=3 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=16
   exit code 0 | finance report: 58,636 claims, KSh 151,170,050 (KSh +8,055,090)

3. SET ASIDE: bad rows to quarantine, the rest goes on
  
   4 of 16 START test unique_stg_claims_claim_id .................................. [RUN]
   4 of 16 WARN 281 unique_stg_claims_claim_id .................................... [WARN 281 in 0.04s]
   8 of 16 START test no_row_is_lost .............................................. [RUN]
   10 of 16 START test not_null_claims_claim_id ................................... [RUN]
   8 of 16 PASS no_row_is_lost .................................................... [PASS in 0.04s]
   10 of 16 PASS not_null_claims_claim_id ......................................... [PASS in 0.04s]
   12 of 16 START test unique_claims_claim_id ..................................... [RUN]
   12 of 16 PASS unique_claims_claim_id ........................................... [PASS in 0.03s]
   [WARNING]: in test unique_stg_claims_claim_id (models/schema.yml)
   compiled code at /tmp/tmpvca6_0dr/t/compiled/mabega_tests/models/schema.yml/unique_stg_claims_claim_id.sql
   Done. PASS=13 WARN=3 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=16
   exit code 0 | finance report: 58,098 claims, KSh 149,942,250 (KSh +6,827,290)
   arrived, kept, set aside: (58739, 58201, 538)
      claim number already seen 281 2 696605
      same visit, new number 149 1 332805
      unknown member 97 2 218445
      no amount 6 1 None
      amount not above zero 5 1 -20055
      payments: [('larger than its claim', 3, 'PY0098549 7350, PY0098678 10050, PY0098805 1845')]
   clinics whose month is still wrong: 20 of 20
   repaired by putting the zeros back: (90, 97)

4. The score
   1  The payments file arrives with no rows        -
   2  Yesterday's claims, sent under today's name   found by dbt: claim number already seen   (new)
   3  The same claims file, sent twice              found by dbt: claim number already seen   (new)
   4  The same claims, with new claim numbers       found by dbt: same visit, new number   (new)
   5  One clinic sends nothing                      -
   6  A file is cut off halfway                     -
   7  A file arrives five hours late                -
   8  amount_ksh becomes amount                     found by the load stopping
   9  3 November becomes 11 March                   -
  10  Member numbers lose their leading zeros       found by dbt: unknown member   (new)
  11  Medicine amounts in cents, not shillings      -
  12  Every amount from every clinic is doubled     -
  13  Claim amounts below zero                      found by dbt: amount not above zero   (new)
  14  Claims with no amount                         found by dbt: no amount   (new)
  15  A visit type nobody agreed                    -
  16  Claims for members who don't exist            found by dbt: unknown member   (new)
  17  Two clinics' codes are swapped                -
  18  Payments larger than their claims             found by dbt: larger than its claim   (new)
  19  Amounts creep up 2% a day                     -
  20  One amount with two digits swapped            -
  SCORE: 9 of 20
   November files flagged but fine: []

5. False alarms on October, which is clean
   rows set aside: [] []
```

## Episode 3

GX Core 1.25.0. The amount limits came from October, so October can't fairly test them. November's untouched files can: none was flagged.

```text
1. One file, the old rule and the new ones: C07, 13 November
   one limit for everything: 26 rows caught. Really wrong: 35
   pass  expect_column_values_to_not_be_null        amount_ksh  checked  120  wrong 0  []
   pass  expect_column_values_to_be_between         amount_ksh  checked   47  wrong 0  []
   pass  expect_column_values_to_be_between         amount_ksh  checked   27  wrong 0  []
   pass  expect_column_values_to_be_between         amount_ksh  checked    6  wrong 0  []
   pass  expect_column_values_to_be_between         amount_ksh  checked    5  wrong 0  []
   pass  expect_column_values_to_match_regex        member_no   checked  120  wrong 0  []
   FAIL  expect_column_pair_values_to_be_equal      amount_ksh  checked   35  wrong 35  [(np.int64(41500), np.float64(415.0)), (np.int64(114000), np.float64(1140.0))]
   the checkpoint says success = False | {'evaluated_expectations': 7, 'successful_expectations': 6, 'unsuccessful_expectations': 1, 'success_percent': 85.71428571428571}

2. Data Docs: the same result as a page
   pages written: 3 ['index.html', 'claims_at_the_door.html', 'landing-file.html']

3. Every file in November
   631 files checked in 99 s (0.16 s each)
   refused, whole file: 40   rows set aside: 11 in 2 files
       26  not the list price
        9  amount out of range
        2  wrong day
        1  no rows
        1  member number shape
        1  columns
   first alarm for clinic C17's creeping prices: 2026-11-16 50 of 90 rows: not the list price

4. Then the load, then Episode 2's tests
   loads that stopped: 0
   finance report: 54,369 claims, KSh 132,171,430 (KSh -10,943,530), and 40 files to be sent again
   set aside by dbt: [('claim number already seen', 168), ('same visit, new number', 149), ('unknown member', 7)]
   refused claims files hold 4035 rows

5. The score, with Episodes 0 to 3
   1  The payments file arrives with no rows        found by GX: no rows   (new)
   2  Yesterday's claims, sent under today's name   found by dbt: claim number already seen
   3  The same claims file, sent twice              found by dbt: claim number already seen
   4  The same claims, with new claim numbers       found by dbt: same visit, new number
   5  One clinic sends nothing                      -
   6  A file is cut off halfway                     -
   7  A file arrives five hours late                -
   8  amount_ksh becomes amount                     found by the load stopping
   9  3 November becomes 11 March                   found by GX: wrong day   (new)
  10  Member numbers lose their leading zeros       found by dbt: unknown member
  11  Medicine amounts in cents, not shillings      found by GX: not the list price   (new)
  12  Every amount from every clinic is doubled     found by GX: not the list price   (new)
  13  Claim amounts below zero                      found by dbt: amount not above zero
  14  Claims with no amount                         found by dbt: no amount
  15  A visit type nobody agreed                    -
  16  Claims for members who don't exist            found by dbt: unknown member
  17  Two clinics' codes are swapped                -
  18  Payments larger than their claims             found by dbt: larger than its claim
  19  Amounts creep up 2% a day                     found by GX: not the list price   (new)
  20  One amount with two digits swapped            -
  SCORE: 14 of 20
   November files flagged but fine: []
   rows no amount rule looked at: [('tele-visit', 9)]

6. False alarms on October, which is clean
   651 files checked, 3 false alarms: [('2026-10-01', 'payments.csv', 'GX: no rows'), ('2026-10-02', 'payments.csv', 'GX: no rows'), ('2026-10-03', 'payments.csv', 'GX: no rows')]
```

## Episode 4

Data Contract CLI 1.3.1, ODCS 3.2.0. The GitHub workflow in `ep04_contract/ci/` hasn't been run on GitHub; the command inside it has been run here.

```text
1. What the check says about each change to the contract
   STOPPED  exit 1  remove a column (amount_ksh becomes amount)
   STOPPED  exit 1  remove quantity
   STOPPED  exit 1  amount becomes optional
   STOPPED  exit 1  allow a new visit type
   allowed  exit 0  stop allowing optical
   allowed  exit 0  add an optional column
   allowed  exit 0  delivery at 10:00, not 06:00
   allowed  exit 0  description: cents, not shillings

2. One file: C13, 23 November
   19 checks, 1 failed: [('visit_type', "Check that field visit_type only contains enum values ['consultation', 'lab', 'pharmacy', 'dental', 'optical']")]
   is any of them about delivery time? False

3. One agreement, other tools
   dbt tests written from the contract: 11 {'not_null': 6, 'unique': 1, 'dbt_expectations.expect_column_values_to_match_regex': 2, 'accepted_values': 1, 'dbt_expectations.expect_column_values_to_be_between': 1}

4. Every claims file in November
   601 files in 120 s (0.20 s each), 5 fail
      2026-11-06 claims_C04.csv {'amount_ksh': 1}
      2026-11-09 claims_C10.csv {'amount_ksh': 1}
      2026-11-11 claims_C12.csv {'member_no': 1}
      2026-11-20 claims_C05.csv {'amount_ksh': 2}
      2026-11-23 claims_C13.csv {'visit_type': 1}
   found by the contract alone: 5 of 20 [8, 10, 13, 14, 15]
   with Episodes 0 to 3:
   1  The payments file arrives with no rows        found by GX: no rows
   2  Yesterday's claims, sent under today's name   found by dbt: claim number already seen
   3  The same claims file, sent twice              found by dbt: claim number already seen
   4  The same claims, with new claim numbers       found by dbt: same visit, new number
   5  One clinic sends nothing                      -
   6  A file is cut off halfway                     -
   7  A file arrives five hours late                -
   8  amount_ksh becomes amount                     found by the load stopping
   9  3 November becomes 11 March                   found by GX: wrong day
  10  Member numbers lose their leading zeros       found by dbt: unknown member
  11  Medicine amounts in cents, not shillings      found by GX: not the list price
  12  Every amount from every clinic is doubled     found by GX: not the list price
  13  Claim amounts below zero                      found by dbt: amount not above zero
  14  Claims with no amount                         found by dbt: no amount
  15  A visit type nobody agreed                    found by contract: visit_type   (new)
  16  Claims for members who don't exist            found by dbt: unknown member
  17  Two clinics' codes are swapped                -
  18  Payments larger than their claims             found by dbt: larger than its claim
  19  Amounts creep up 2% a day                     found by GX: not the list price
  20  One amount with two digits swapped            -
  SCORE: 15 of 20
   November files flagged but fine: []

5. October, which is clean
   620 files, 0 false alarms
```

## Episode 5

The clinics' own totals include mistakes made inside the clinic (errors 19 and 20), but not mistakes made while sending. So this comparison can't see the slow price creep by itself, and it isn't counted here.

```text
1. The same comparison, at four levels
   whole month: KSh 151,405,500 came, 142,811,855 sent, differs by +8,593,645
   each day, rows                               4 days differ, pointing at 4 of 20: [2, 3, 4, 6]
   each day, shillings                          8 days differ, pointing at 8 of 20: [2, 3, 4, 6, 11, 12, 13, 14]
   each clinic each day, rows                  18 files differ, pointing at 7 of 20: [2, 3, 4, 5, 6, 7, 17]
   each clinic each day, rows and shillings    41 files differ, pointing at 11 of 20: [2, 3, 4, 5, 6, 7, 11, 12, 13, 14, 17]

2. The swapped clinics, 25 to 30 November
   C15 came 787430 sent 1176065
   C16 came 1176065 sent 787430
   first alarm: ('2026-11-25', 'claims_C15.csv', 'clinic totals: rows: 57 came, 85 sent')

3. Some of the findings
   2026-11-04 claims_C03.csv clinic totals: rows: 336 came, 168 sent
   2026-11-17 claims_C11.csv clinic totals: nothing came
   2026-11-18 claims_C02.csv clinic totals: rows: 87 came, 174 sent
   2026-11-19 claims_C01.csv clinic totals: nothing came
   2026-11-25 claims_C15.csv clinic totals: rows: 57 came, 85 sent
   2026-11-25 claims_C16.csv clinic totals: rows: 85 came, 57 sent
   the typing mistake, C18 on 19 November: came (68, 144105) sent (68, 144105)
   November files flagged but fine: []
   false alarms on October: 0

4. With nothing to compare with: is the number of rows unusual?
   600 clinic-days, 18 with the wrong number of rows: {'C03 04': '+89%', 'C09 10': '+6%', 'C06 12': '+127%', 'C11 17': '-100%', 'C02 18': '-53%', 'C01 19': '-100%', 'C15 25': '-35%', 'C16 25': '+37%', 'C15 26': '-37%', 'C16 26': '+56%', 'C15 27': '-36%', 'C16 27': '+55%', 'C15 28': '-27%', 'C16 28': '+45%', 'C15 29': '-45%', 'C16 29': '+40%', 'C15 30': '-30%', 'C16 30': '+66%'}
      limit   caught   false alarms
        5 %   18 of 18          362
       10 %   17 of 18          177
       15 %   17 of 18           83
       20 %   17 of 18           46
       25 %   17 of 18           32
       30 %   16 of 18           20
       40 %   10 of 18            7
       50 %    8 of 18            3
       60 %    5 of 18            1
   over 25% and also more than so many rows away:
       0 rows   17 of 18           32
      10 rows   16 of 18           22
      15 rows   16 of 18            9
      20 rows   14 of 18            8
      25 rows   12 of 18            2
      30 rows   12 of 18            1
   normal days: half are within 6.7%, 99 in 100 within 40.9%, the largest 63.6%
   good files with under 40 rows: 15 of 62 blamed at 25%
   good files with 40 to 99 rows: 16 of 269 blamed at 25%
   good files with 100 or more rows: 1 of 251 blamed at 25%
   largest normal swing: files over 100 rows 30%, files under 40 rows 55%
   shillings for the whole day, compared with usual: {'01': '+14%', '13': '+28%', '16': '+106%'}

5. The score, with Episodes 0 to 4
   1  The payments file arrives with no rows        found by GX: no rows
   2  Yesterday's claims, sent under today's name   found by dbt: claim number already seen
   3  The same claims file, sent twice              found by dbt: claim number already seen
   4  The same claims, with new claim numbers       found by dbt: same visit, new number
   5  One clinic sends nothing                      found by clinic totals: nothing came   (new)
   6  A file is cut off halfway                     found by clinic totals: rows: 87 came, 174 sent   (new)
   7  A file arrives five hours late                found by clinic totals: nothing came   (new)
   8  amount_ksh becomes amount                     found by the load stopping
   9  3 November becomes 11 March                   found by GX: wrong day
  10  Member numbers lose their leading zeros       found by dbt: unknown member
  11  Medicine amounts in cents, not shillings      found by GX: not the list price
  12  Every amount from every clinic is doubled     found by GX: not the list price
  13  Claim amounts below zero                      found by dbt: amount not above zero
  14  Claims with no amount                         found by dbt: no amount
  15  A visit type nobody agreed                    found by contract: visit_type
  16  Claims for members who don't exist            found by dbt: unknown member
  17  Two clinics' codes are swapped                found by clinic totals: rows: 57 came, 85 sent   (new)
  18  Payments larger than their claims             found by dbt: larger than its claim
  19  Amounts creep up 2% a day                     found by GX: not the list price
  20  One amount with two digits swapped            -
  SCORE: 19 of 20

6. The clinics send every flagged file again, this time right
   60 files sent again. Finance report: 58,796 claims, KSh 143,106,445. Really: 58,803 claims, KSh 143,114,960. Off by -8,515
   still set aside by dbt: [('unknown member', 7, 9415)]  so the rest of the difference is 900

7. The same check as one SQL query (compare.sql)
   rows returned: 41 | the same as the Python check: True
```

## The check on a Windows PC, 28 December 2026

Marquez 0.51.1 accepted all 12 OpenLineage events and used about 351 MB of memory, its web page 93 MB, and its database 123 MB.

## Episode 6, rehearsal in the workspace (Linux, 2 cores, 7 GB, no Docker; Marquez 0.50.0)

Airflow 3.4.1 with provider 2.21.2, PySpark 4.1.4 with OpenLineage 1.56.0, dbt Core 1.12.8. A clean month up to 15 November, then the real files of 16 November (every amount doubled). The PC run, with Marquez 0.51.1, comes next.

```
2026-10: 61,677 claims, KSh 150,120,855, 48,069 payments
2026-11: 58,803 claims, KSh 143,114,960, 57,776 payments

-- Marquez
   Marquez answers after about 0 s
   0 s

-- The evening before
   claims before tonight: 28672
   7 s

-- Airflow's own database
   6 s

-- Night 1: the Python step says nothing
   rows: 2506
   claims in the warehouse: 31178
   00:31:53  Done. PASS=8 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=8
   DagRun Finished: dag_id=mabega_nightly
   37 s

-- landing is wrong. Which reports?
   landing is wrong. Look at 0 reports: none that it knows of
      (0.2 s)
   0 s

-- Night 2: two lines added to the Python step
   rows: 2506
   claims in the warehouse: 31178
   00:32:29  Done. PASS=8 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=8
   DagRun Finished: dag_id=mabega_nightly
   35 s

-- landing is wrong. Which reports?
   landing is wrong. Look at 4 reports: clinic_statements, finance_report, medicines_used, visits_by_type
      (0.1 s)
   0 s

-- claims.amount_ksh is wrong. Which reports?
   claims.amount_ksh is wrong. Look at 2 reports: clinic_statements, finance_report
      (0.1 s)
   0 s

-- payments is wrong
   payments is wrong. Look at 2 reports: clinic_statements, payments_sent
      (0.1 s)
   0 s

-- What the map holds
   events: 60 {'Airflow': 14, 'dbt': 32, 'Spark': 14} {'COMPLETE': 28, 'START': 28, 'RUNNING': 4}
   on Marquez's map with claims: ['claims', 'claims', 'clinic_statements', 'finance_report', 'landing', 'medicines_used', 'payments', 'payments_sent', 'stg_claims', 'visits_by_type']
   0 s

-- Did every job succeed?
   COMPLETED dbt visits_by_type.build.run
   COMPLETED dbt medicines_used.build.run
   COMPLETED dbt finance_report.build.run
   COMPLETED dbt clinic_statements.build.run
   COMPLETED dbt stg_claims.build.run
   COMPLETED dbt payments_sent.build.run
   COMPLETED mabega_nightly.load_warehouse
   COMPLETED clean_claims.execute_insert_into_hadoop_fs_relation_command.stage_claims
   0 s

-- And the money
   finance report: [('2026-11-01', 81553605)]
   16 November: (2506, 12348310)
   0 s

-- Marquez's own column answers
   Marquez's column answer for stg_claims.amount_ksh: HTTP 500 b'{"code":500,"message":"There was an error processing your request. It has been logged (ID bc351faae591f199)."}'
   Marquez's column answer for claims.amount_ksh: HTTP 404 b'{"code":404,"message":"Could not find node"}'
   0 s

-- Kilonzo's spreadsheet, by hand

   finance_report is wrong. Look at 1 reports: board_summary
      (0.1 s)
   landing is wrong. Look at 5 reports: board_summary, clinic_statements, finance_report, medicines_used, visits_by_type
      (0.1 s)
   1 s

-- The web page
   no web page here
   0 s

-- The map against the truth, 20 mistakes
      mistake                                    wrong                  really changed                                                     table map                  column map
    1 The payments file arrives with no rows     payments: rows         clinic_statements, payments_sent                                   2 named, 0 fine            2 named, 0 fine
    2 Yesterday's claims, sent under today's name claims: rows           clinic_statements, finance_report, medicines_used, visits_by_type  4 named, 0 fine            4 named, 0 fine
    3 The same claims file, sent twice           claims: rows           clinic_statements, finance_report, medicines_used, visits_by_type  4 named, 0 fine            4 named, 0 fine
    4 The same claims, with new claim numbers    claims: rows           clinic_statements, finance_report, medicines_used, visits_by_type  4 named, 0 fine            4 named, 0 fine
    5 One clinic sends nothing                   claims: rows           clinic_statements, finance_report, medicines_used, visits_by_type  4 named, 0 fine            4 named, 0 fine
    6 A file is cut off halfway                  claims: rows           clinic_statements, finance_report, medicines_used, visits_by_type  4 named, 0 fine            4 named, 0 fine
    7 A file arrives five hours late             claims: rows           clinic_statements, finance_report, medicines_used, visits_by_type  4 named, 0 fine            4 named, 0 fine
    8 amount_ksh becomes amount                  claims: amount_ksh     -                                                                  4 named, 4 fine            2 named, 2 fine
    9 3 November becomes 11 March                claims: visit_date     finance_report                                                     4 named, 3 fine            1 named, 0 fine
   10 Member numbers lose their leading zeros    claims: member_no      -                                                                  4 named, 4 fine            0 named, 0 fine
   11 Medicine amounts in cents, not shillings   claims: amount_ksh     clinic_statements, finance_report                                  4 named, 2 fine            2 named, 0 fine
   12 Every amount from every clinic is doubled  claims: amount_ksh     clinic_statements, finance_report                                  4 named, 2 fine            2 named, 0 fine
   13 Claim amounts below zero                   claims: amount_ksh     clinic_statements, finance_report                                  4 named, 2 fine            2 named, 0 fine
   14 Claims with no amount                      claims: amount_ksh     clinic_statements, finance_report                                  4 named, 2 fine            2 named, 0 fine
   15 A visit type nobody agreed                 claims: visit_type     visits_by_type                                                     4 named, 3 fine            1 named, 0 fine
   16 Claims for members who don't exist         claims: member_no      -                                                                  4 named, 4 fine            0 named, 0 fine
   17 Two clinics' codes are swapped             claims: rows           clinic_statements                                                  4 named, 3 fine            4 named, 3 fine
   18 Payments larger than their claims          payments: amount_ksh   clinic_statements, payments_sent                                   2 named, 0 fine            2 named, 0 fine
   19 Amounts creep up 2% a day                  claims: amount_ksh     clinic_statements, finance_report                                  4 named, 2 fine            2 named, 0 fine
   20 One amount with two digits swapped         claims: amount_ksh     clinic_statements, finance_report                                  4 named, 2 fine            2 named, 0 fine
   table map: 43 right, 33 named but fine, 0 missed
   column map: 43 right, 5 named but fine, 0 missed
   135 s

Everything worked
```

## Episode 6, Shaquille's Windows PC, 2026-12-28 (Docker, 6 CPUs, 8.0 GB, Marquez 0.51.1)

This run was made before every dbt column had a name and a type in `schema.yml`, so Marquez's own column answers failed.

```
== Docker
   Docker 29.7.2, 8.0 GB, 6 CPUs
   Also running, and using memory: events_celery_beat, events_celery_worker
   ok, 3 s

== Build
   building the image. The first time this takes several minutes
   ok, 479 s

== Start, and make the data
2026-10: 61,677 claims, KSh 150,120,855, 48,069 payments
2026-11: 58,803 claims, KSh 143,114,960, 57,776 payments
   ok, 15 s

== Versions
apache-airflow 3.4.1
   apache-airflow-providers-openlineage 2.21.2
   openlineage-integration-common 1.55.0
   openlineage-python 1.55.0
   openlineage_sql 1.55.0
dbt-core 1.12.8
   dbt-duckdb 1.12.0
   openlineage-dbt 1.56.0
   openlineage-integration-common 1.56.0
   openlineage-python 1.56.0
   openlineage_sql 1.56.0
pyspark 4.1.4
   ok, 5 s

== The night, twice

-- Marquez
   Marquez answers after about 12 s
   12 s

-- The evening before
   claims before tonight: 28672
   14 s

-- Airflow's own database
   8 s

-- Night 1: the Python step says nothing
   rows: 2506
   claims in the warehouse: 31178
   06:46:48  Done. PASS=8 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=8
   DagRun Finished: dag_id=mabega_nightly
   93 s

-- landing is wrong. Which reports?
   landing is wrong. Look at 0 reports: none that it knows of
      (0.9 s)
   1 s

-- Night 2: two lines added to the Python step
   rows: 2506
   claims in the warehouse: 31178
   06:48:10  Done. PASS=8 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=8
   DagRun Finished: dag_id=mabega_nightly
   54 s

-- landing is wrong. Which reports?
   landing is wrong. Look at 4 reports: clinic_statements, finance_report, medicines_used, visits_by_type
      (0.4 s)
   0 s

-- claims.amount_ksh is wrong. Which reports?
   claims.amount_ksh is wrong. Look at 2 reports: clinic_statements, finance_report
      (0.3 s)
   0 s

-- payments is wrong
   payments is wrong. Look at 2 reports: clinic_statements, payments_sent
      (0.2 s)
   0 s

-- What the map holds
   events: 61 {'Airflow': 14, 'dbt': 33, 'Spark': 14} {'COMPLETE': 29, 'START': 28, 'RUNNING': 4}
   on Marquez's map with claims: ['claims', 'claims', 'clinic_statements', 'finance_report', 'landing', 'medicines_used', 'payments', 'payments_sent', 'stg_claims', 'visits_by_type']
   0 s

-- Did every job succeed?
   COMPLETED dbt visits_by_type.build.run
   COMPLETED dbt medicines_used.build.run
   COMPLETED dbt finance_report.build.run
   COMPLETED dbt clinic_statements.build.run
   COMPLETED dbt stg_claims.build.run
   COMPLETED dbt payments_sent.build.run
   COMPLETED mabega_nightly.load_warehouse
   COMPLETED clean_claims.execute_insert_into_hadoop_fs_relation_command.stage_claims
   -0 s

-- And the money
   finance report: [('2026-11-01', 81553605)]
   16 November: (2506, 12348310)
   -1 s

-- Marquez's own column answers
   Marquez's column answer for stg_claims.amount_ksh: HTTP 500 b'{"code":500,"message":"There was an error processing your request. It has been logged (ID 039f72bcef151001)."}'
   Marquez's column answer for claims.amount_ksh: HTTP 404 b'{"code":404,"message":"Could not find node"}'
   0 s

-- Kilonzo's spreadsheet, by hand

   finance_report is wrong. Look at 1 reports: board_summary
      (0.3 s)
   landing is wrong. Look at 5 reports: board_summary, clinic_statements, finance_report, medicines_used, visits_by_type
      (0.8 s)
   2 s

-- The web page
   web page: 200
   0 s

-- The map against the truth, 20 mistakes
      mistake                                    wrong                  really changed                                                     table map                  column map
    1 The payments file arrives with no rows     payments: rows         clinic_statements, payments_sent                                   2 named, 0 fine            2 named, 0 fine
    2 Yesterday's claims, sent under today's name claims: rows           clinic_statements, finance_report, medicines_used, visits_by_type  4 named, 0 fine            4 named, 0 fine
    3 The same claims file, sent twice           claims: rows           clinic_statements, finance_report, medicines_used, visits_by_type  4 named, 0 fine            4 named, 0 fine
    4 The same claims, with new claim numbers    claims: rows           clinic_statements, finance_report, medicines_used, visits_by_type  4 named, 0 fine            4 named, 0 fine
    5 One clinic sends nothing                   claims: rows           clinic_statements, finance_report, medicines_used, visits_by_type  4 named, 0 fine            4 named, 0 fine
    6 A file is cut off halfway                  claims: rows           clinic_statements, finance_report, medicines_used, visits_by_type  4 named, 0 fine            4 named, 0 fine
    7 A file arrives five hours late             claims: rows           clinic_statements, finance_report, medicines_used, visits_by_type  4 named, 0 fine            4 named, 0 fine
    8 amount_ksh becomes amount                  claims: amount_ksh     -                                                                  4 named, 4 fine            2 named, 2 fine
    9 3 November becomes 11 March                claims: visit_date     finance_report                                                     4 named, 3 fine            1 named, 0 fine
   10 Member numbers lose their leading zeros    claims: member_no      -                                                                  4 named, 4 fine            0 named, 0 fine
   11 Medicine amounts in cents, not shillings   claims: amount_ksh     clinic_statements, finance_report                                  4 named, 2 fine            2 named, 0 fine
   12 Every amount from every clinic is doubled  claims: amount_ksh     clinic_statements, finance_report                                  4 named, 2 fine            2 named, 0 fine
   13 Claim amounts below zero                   claims: amount_ksh     clinic_statements, finance_report                                  4 named, 2 fine            2 named, 0 fine
   14 Claims with no amount                      claims: amount_ksh     clinic_statements, finance_report                                  4 named, 2 fine            2 named, 0 fine
   15 A visit type nobody agreed                 claims: visit_type     visits_by_type                                                     4 named, 3 fine            1 named, 0 fine
   16 Claims for members who don't exist         claims: member_no      -                                                                  4 named, 4 fine            0 named, 0 fine
   17 Two clinics' codes are swapped             claims: rows           clinic_statements                                                  4 named, 3 fine            4 named, 3 fine
   18 Payments larger than their claims          payments: amount_ksh   clinic_statements, payments_sent                                   2 named, 0 fine            2 named, 0 fine
   19 Amounts creep up 2% a day                  claims: amount_ksh     clinic_statements, finance_report                                  4 named, 2 fine            2 named, 0 fine
   20 One amount with two digits swapped         claims: amount_ksh     clinic_statements, finance_report                                  4 named, 2 fine            2 named, 0 fine
   table map: 43 right, 33 named but fine, 0 missed
   column map: 43 right, 5 named but fine, 0 missed
   217 s

Everything worked
   ok, 403 s

== Memory
mabega-ep06-web-1  17.84MiB / 512MiB
mabega-ep06-marquez-1  304.3MiB / 1.172GiB
mabega-ep06-bench-1  60.32MiB / 3.418GiB
mabega-ep06-db-1  94.02MiB / 512MiB
events_celery_beat  0B / 0B
events_celery_worker  0B / 0B
   ok, 2 s

Done: everything worked.
The map: http://localhost:3050
Please send back: C:\Users\ADMIN\OneDrive\Desktop\mabega-ep06.log
Finished with it? python ep06_lineage/run.py --clean
```

After listing every column with its type (workspace, Marquez 0.50.0): `stg_claims.amount_ksh` → `finance_report.claimed_ksh`, `clinic_statements.claimed_ksh`. With names but no types, Marquez saved each column again on every run, and answered 500: "Multiple values for optional".

On 16 November the files hold KSh 12,348,310 and the clean files 6,170,535, so the finance report was 6,177,775 too high.

## Episode 7, workspace (Linux, 2 cores, no Docker), 2026-12-28

Prometheus 3.17.0, OpenTelemetry Collector contrib 0.167.0, OpenTelemetry Python 1.46.2. The rules were asked of Prometheus in 5-minute steps.

```
Processing test file: /tmp/z/mabega-health/ep07_watch/rules_test.yml
  SUCCESS


-- Three nights
trace 52d28fb4ec1926b2114392d1d5cf7440
trace a6a19224fad69ce290de405eff546fa7
trace 1a825749b346b311666af7a17c61ad44

-- Metrics: is something wrong?
   mabega_files_due
      -> [('', 20.0)]
   mabega_files_arrived
      -> [('', 19.0)]
   mabega_files_due - mabega_files_arrived
      -> [('', 1.0)]
   mabega_files_refused
      -> [('', 1.0)]
   time() - mabega_night_last_success_seconds
      -> [('', 5.7)]

-- The trace: where did the time go?
   the night of 2026-11-19: 20.3 s, 61 spans
   load the warehouse           1 times    7.5 s   37%  slowest 7.48 s
   build the reports (dbt)      1 times    5.5 s   27%  slowest 5.46 s
   the contract                19 times    4.6 s   23%  slowest 0.63 s
   the door (GX)               19 times    2.7 s   13%  slowest 0.15 s
   look for files               1 times    0.0 s    0%  slowest 0.00 s

-- Logs: what happened to this file?
   WARN | nothing from C11 by 06:00 | trace a6a19224
   WARN | nothing from C01 by 06:00 | trace 1a825749
   ERROR | claims_C07.csv set aside: not the list price | trace 52d28fb4
   ERROR | claims_C17.csv set aside: not the list price | trace a6a19224
   ERROR | claims_C17.csv set aside: not the list price | trace 1a825749
   span: check file claims_C17.csv, 0.34 s, status {'message': 'not the list price', 'code': 2}
   log:  ERROR claims_C17.csv set aside: not the list price | same trace: True | same span: True

-- A label for every claim
claims that night: 2194
   count(labels_by_clinic)
      -> [('', 20.0)]
   count(labels_by_claim)
      -> [('', 2001.0)]

-- The job ended. A few minutes later
   330 s after
   mabega_files_due - mabega_files_arrived
      -> nothing
   time() - mabega_night_last_success_seconds
      -> nothing
   time() - last_over_time(mabega_night_last_success_seconds[2d])
      -> [('', 330.7)]

Everything worked

-- Two months of arrivals: which rule notices?
1. Rule A: how old is the newest file?
   older than 24 hours                C11: 05:20 | C01: 05:50 | false alarms: 592 ['C01 04 Oct 04:00', 'C01 06 Oct 03:40', 'C01 07 Oct 04:35', 'C01 09 Oct 04:35']
   older than 25 hours                C11: 06:20 | C01: 06:50 | false alarms: 258 ['C02 04 Oct 04:35', 'C02 17 Oct 05:35', 'C02 20 Oct 04:25', 'C02 22 Oct 05:30']
   older than 26 hours                C11: 07:20 | C01: 07:50 | false alarms: 48 ['C09 06 Oct 05:15', 'C09 25 Nov 05:15', 'C14 03 Oct 05:05', 'C14 26 Oct 05:05']
   older than 27 hours                C11: 08:20 | C01: never | false alarms: 0 []
   older than 28 hours                C11: 09:20 | C01: never | false alarms: 0 []
   older than 30 hours                C11: 11:20 | C01: never | false alarms: 0 []

2. Rule B: is today's file here by the time we agreed?
   due by 06:00 (hour() >= 3, UTC)    C11: 06:00 | C01: 06:00 | false alarms: 0 []
   {'C11': '18 Nov 06:00 until 19 Nov 02:55', 'C01': '20 Nov 06:00 until 20 Nov 08:35'}
   the mistake: hour() >= 6           C11: 09:00 | C01: never | false alarms: 0 []

3. Is it late, or never coming?
   still missing at 09:00             C11: 09:00 | C01: never | false alarms: 0 []
   the latest arrivals of two months: ['08:39', '05:59', '05:59', '05:59'] of 1221

4. The target: files here by 06:00
   2026-10: files 620 of 620 = 100.0%   whole days 31 of 31 = 100.0%
   2026-11: files 598 of 600 = 99.7%   whole days 28 of 30 = 93.3%

5. From the bad file landing to the first alarm at 06:00
    1 The payments file arrives with no rows        landed 05:57, first alarm 06 Nov 06:00, 3 minutes, first morning: True
    2 Yesterday's claims, sent under today's name   landed 04:29, first alarm 11 Nov 06:00, 91 minutes, first morning: True
    3 The same claims file, sent twice              landed 05:43, first alarm 05 Nov 06:00, 17 minutes, first morning: True
    4 The same claims, with new claim numbers       landed 05:30, first alarm 13 Nov 06:00, 30 minutes, first morning: True
    5 One clinic sends nothing                      due 06:00, first alarm 18 Nov 06:00, 0 minutes, first morning: True
    6 A file is cut off halfway                     landed 05:05, first alarm 19 Nov 06:00, 55 minutes, first morning: True
    7 A file arrives five hours late                due 06:00, first alarm 20 Nov 06:00, 0 minutes, first morning: True
    8 amount_ksh becomes amount                     landed 04:16, first alarm 21 Nov 06:00, 104 minutes, first morning: True
    9 3 November becomes 11 March                   landed 04:44, first alarm 04 Nov 06:00, 76 minutes, first morning: True
   10 Member numbers lose their leading zeros       landed 03:41, first alarm 12 Nov 06:00, 139 minutes, first morning: True
   11 Medicine amounts in cents, not shillings      landed 04:27, first alarm 14 Nov 06:00, 93 minutes, first morning: True
   12 Every amount from every clinic is doubled     landed 04:14, first alarm 17 Nov 06:00, 106 minutes, first morning: True
   13 Claim amounts below zero                      landed 05:10, first alarm 07 Nov 06:00, 50 minutes, first morning: True
   14 Claims with no amount                         landed 03:49, first alarm 10 Nov 06:00, 131 minutes, first morning: True
   15 A visit type nobody agreed                    landed 04:34, first alarm 24 Nov 06:00, 86 minutes, first morning: True
   16 Claims for members who don't exist            landed 05:46, first alarm 25 Nov 06:00, 14 minutes, first morning: True
   17 Two clinics' codes are swapped                landed 03:36, first alarm 26 Nov 06:00, 144 minutes, first morning: True
   18 Payments larger than their claims             landed 05:37, first alarm 28 Nov 06:00, 23 minutes, first morning: True
   19 Amounts creep up 2% a day                     landed 03:52, first alarm 17 Nov 06:00, 128 minutes, first morning: True
   20 One amount with two digits swapped            not found
   19 mistakes: middle 76 minutes, longest 144

Everything worked

Alarms with no new files at all:
   {'ClinicFileMissing': 20, 'ClinicFileStillMissing': 20}
```

## Episode 8, workspace (Linux, 2 cores, no Docker, no Grafana), 2026-12-28

Prometheus 3.17.0, Alertmanager 0.35.1. Messages counted in a small mailbox. Live, with no files for today: plain settings 40 messages, ours 1.

```
plain  alarms sent in:  97   messages:  97  {'team': 97}   alarms in them: 97   most messages in one morning: 40
      the first one, whole: '[FIRING:1] GX claims_C08.csv 04 Nov GX: wrong day ' 'GX claims_C08.csv\r\n'
   file   alarms sent in:  63   messages:  63  {'team': 63}   alarms in them: 63   most messages in one morning: 21
   ours   alarms sent in:  63   messages:  25  {'moraa': 23, 'phone': 2}   alarms in them: 42   most messages in one morning: 2
      mistakes in these messages: [1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19] 18 | only on the health page: [7] | in none: [20] | told a day or more later: [(19, '18 Nov')]

--- to phone@mabega.example | Wekesa, 1 to fix, morning of 17 Nov 
20 of 20 clinics have wrong amounts. That's one fault, probably ours.
  Reports: finance_report, clinic_statements
  Do: stop the finance report, then look at what they share
  By: 08:00
  Help: https://example.com/mabega/runbooks/WholeDayWrong.md


--- to phone@mabega.example | Moraa, 1 to fix, morning of 18 Nov 
C11: nothing came.
  Reports: finance_report, clinic_statements, visits_by_type, medicines_used
  Do: phone the clinic
  By: 09:00
  Help: https://example.com/mabega/runbooks/ClinicFileStillMissing.md


--- to moraa@mabega.example | Moraa, 1 to fix, morning of 18 Nov 
C17: amounts don't match the price list. The clinic says KSh 188,420.
  Reports: finance_report, clinic_statements
  Do: send the file back, with this reason
  By: 09:00
  Help: https://example.com/mabega/runbooks/FileSentBack.md


--- to moraa@mabega.example | Moraa, 2 to fix, morning of 19 Nov 
C02: not the number of claims the clinic sent. The clinic says KSh 448,450.
  Reports: finance_report, clinic_statements, visits_by_type, medicines_used
  Do: send the file back, with this reason
  By: 09:00
  Help: https://example.com/mabega/runbooks/FileSentBack.md
C17: amounts don't match the price list. The clinic says KSh 212,065.
  Reports: finance_report, clinic_statements
  Do: send the file back, with this reason
  By: 09:00
  Help: https://example.com/mabega/runbooks/FileSentBack.md

   quiet  alarms sent in:  63   messages:  18  {'moraa': 16, 'phone': 2}   alarms in them: 20   most messages in one morning: 2   held back because Moraa was already on it: 22
      mistakes in these messages: [1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19] 18 | only on the health page: [7] | in none: [20] | told a day or more later: [(19, '18 Nov')]
      mornings with a message: 17 of 30. Held back: {"C17 amounts don't match the price list": 12, 'C15 not the number of claims the clinic sent': 5, 'C16 not the number of claims the clinic sent': 5}

   an empty payments file is an alarm: ['2026-10-01', '2026-10-02', '2026-10-03', '2026-11-05']
   the same, from the first payment day (2026-10-04): ['2026-11-05']

   2026-11-01 YES 20 of 20 KSh 0 {}
   2026-11-02 YES 20 of 20 KSh 0 {}
   2026-11-03 yes, but 19 of 20 KSh 235,450 {'C08': 'claims from another day'}
   2026-11-04 yes, but 19 of 20 KSh 444,235 {'C03': 'claims we already have'}
   2026-11-05 YES 20 of 20 KSh 0 {}
   2026-11-06 yes, but 19 of 20 KSh 408,755 {'C04': 'amounts out of range'}
   2026-11-07 YES 20 of 20 KSh 0 {}
   2026-11-08 YES 20 of 20 KSh 0 {}
   2026-11-09 yes, but 19 of 20 KSh 301,540 {'C10': 'claims with no amount'}
   2026-11-10 yes, but 19 of 20 KSh 244,105 {'C09': 'claims from another day'}
   2026-11-11 yes, but 19 of 20 KSh 209,030 {'C12': "member numbers we don't know"}
   2026-11-12 yes, but 19 of 20 KSh 332,805 {'C06': 'the same visits, with new numbers'}
   2026-11-13 yes, but 19 of 20 KSh 301,000 {'C07': "amounts don't match the price list"}
   2026-11-14 YES 20 of 20 KSh 0 {}
   2026-11-15 YES 20 of 20 KSh 0 {}
   2026-11-16 NO 0 of 20 KSh 6,174,170 
   2026-11-17 yes, but 18 of 20 KSh 442,330 {'C11': 'nothing came', 'C17': "amounts don't match the price list"}
   2026-11-18 yes, but 18 of 20 KSh 660,515 {'C02': 'not the number of claims the clinic sent', 'C17': "amounts don't match the price list"}
   2026-11-19 yes, but 18 of 20 KSh 709,725 {'C01': 'nothing came', 'C17': "amounts don't match the price list"}
   2026-11-20 yes, but 18 of 20 KSh 652,645 {'C05': 'a column was renamed', 'C17': "amounts don't match the price list"}
   2026-11-21 yes, but 19 of 20 KSh 186,765 {'C17': "amounts don't match the price list"}
   2026-11-22 yes, but 19 of 20 KSh 67,905 {'C17': "amounts don't match the price list"}
   2026-11-23 yes, but 18 of 20 KSh 483,785 {'C13': 'a visit type nobody agreed', 'C17': "amounts don't match the price list"}
   2026-11-24 yes, but 18 of 20 KSh 423,925 {'C14': "member numbers we don't know", 'C17': "amounts don't match the price list"}
   2026-11-25 NO 17 of 20 KSh 535,195 {'C15': 'not the number of claims the clinic sent', 'C16': 'not the number of claims the clinic sent', 'C17': "amounts don't match the price list"}
   2026-11-26 NO 17 of 20 KSh 587,160 {'C15': 'not the number of claims the clinic sent', 'C16': 'not the number of claims the clinic sent', 'C17': "amounts don't match the price list"}
   2026-11-27 NO 17 of 20 KSh 598,805 {'C15': 'not the number of claims the clinic sent', 'C16': 'not the number of claims the clinic sent', 'C17': "amounts don't match the price list"}
   2026-11-28 NO 17 of 20 KSh 461,380 {'C15': 'not the number of claims the clinic sent', 'C16': 'not the number of claims the clinic sent', 'C17': "amounts don't match the price list"}
   2026-11-29 NO 17 of 20 KSh 243,230 {'C15': 'not the number of claims the clinic sent', 'C16': 'not the number of claims the clinic sent', 'C17': "amounts don't match the price list"}
   2026-11-30 NO 17 of 20 KSh 787,845 {'C15': 'not the number of claims the clinic sent', 'C16': 'not the number of claims the clinic sent', 'C17': "amounts don't match the price list"}
   yes: 7  yes, but: 16  no: 7

   NightDidNotRun           ok
   NoFilesToday             ok
   WholeDayWrong            ok
   ClinicFileMissing        ok
   ClinicFileStillMissing   ok
   FileSentBack             ok
   6 rules, 0 not allowed in
```

## Episodes 7 and 8, Shaquille's Windows PC, 2026-12-28 (Docker, 6 CPUs, 8.0 GB)

Everything matched the workspace, except one part. The fourth replay (`quiet`) sent 0 messages, because Alertmanager was restarted with its old memory, and it doesn't repeat a message it remembers sending. Repeated in the workspace: old memory 0, empty memory 18. Fixed in `run.py`, and `replay.py` now fails when no message arrives. The page also showed "currencyKES", a unit Grafana doesn't know. Both fixes haven't been run on the PC yet.

```
######## mabega-ep07.log

== Docker
   Docker 29.7.2, 8.0 GB, 6 CPUs
   Also running, and using memory: events_celery_beat, events_celery_worker
   ok, 14 s

== Build
   building the image. The first time this takes several minutes
   ok, 236 s

== Start, and make the data
2026-10: 61,677 claims, KSh 150,120,855, 48,069 payments
2026-11: 58,803 claims, KSh 143,114,960, 57,776 payments
   ok, 60 s

== Two months of arrival times into Prometheus
Processing test file: /etc/mabega/rules_test.yml
  SUCCESS
   ok, 209 s

== Three nights

-- Three nights
trace 9aea3fa51cfd95c236bd003cf83330e8
trace 3b80f2d2a42f27bafb4cf368b6d2aa34
trace 23913ed9e95ac8aa25fc1908f13d0ccb

-- Metrics: is something wrong?
   mabega_files_due
      -> [('', 20.0)]
   mabega_files_arrived
      -> [('', 19.0)]
   mabega_files_due - mabega_files_arrived
      -> [('', 1.0)]
   mabega_files_refused
      -> [('', 1.0)]
   time() - mabega_night_last_success_seconds
      -> [('', 6.4)]

-- The trace: where did the time go?
   the night of 2026-11-19: 42.4 s, 61 spans
   load the warehouse           1 times   14.8 s   35%  slowest 14.82 s
   the contract                19 times    9.8 s   23%  slowest 1.16 s
   build the reports (dbt)      1 times    9.7 s   23%  slowest 9.65 s
   the door (GX)               19 times    8.0 s   19%  slowest 0.93 s
   look for files               1 times    0.0 s    0%  slowest 0.00 s

-- Logs: what happened to this file?
   WARN | nothing from C11 by 06:00 | trace 3b80f2d2
   WARN | nothing from C01 by 06:00 | trace 23913ed9
   ERROR | claims_C07.csv set aside: not the list price | trace 9aea3fa5
   ERROR | claims_C17.csv set aside: not the list price | trace 3b80f2d2
   ERROR | claims_C17.csv set aside: not the list price | trace 23913ed9
   span: check file claims_C17.csv, 0.75 s, status {'message': 'not the list price', 'code': 2}
   log:  ERROR claims_C17.csv set aside: not the list price | same trace: True | same span: True

-- A label for every claim
claims that night: 2194
   count(labels_by_clinic)
      -> [('', 20.0)]
   count(labels_by_claim)
      -> [('', 2001.0)]

-- The job ended. A few minutes later
   313 s after
   mabega_files_due - mabega_files_arrived
      -> nothing
   time() - mabega_night_last_success_seconds
      -> nothing
   time() - last_over_time(mabega_night_last_success_seconds[2d])
      -> [('', 314.5)]

Everything worked
   ok, 497 s

== Episodes 2 to 5 first (several minutes)
   ep02_tests/run.py
   ep03_door/run.py
   ep04_contract/run.py
   ep05_compare/compare.py
   ok, 1114 s

== Which rule notices?

-- Two months of arrivals: which rule notices?
1. Rule A: how old is the newest file?
   older than 24 hours                C11: 05:20 | C01: 05:50 | false alarms: 592 ['C01 04 Oct 04:00', 'C01 06 Oct 03:40', 'C01 07 Oct 04:35', 'C01 09 Oct 04:35']
   older than 25 hours                C11: 06:20 | C01: 06:50 | false alarms: 258 ['C02 04 Oct 04:35', 'C02 17 Oct 05:35', 'C02 20 Oct 04:25', 'C02 22 Oct 05:30']
   older than 26 hours                C11: 07:20 | C01: 07:50 | false alarms: 48 ['C09 06 Oct 05:15', 'C09 25 Nov 05:15', 'C14 03 Oct 05:05', 'C14 26 Oct 05:05']
   older than 27 hours                C11: 08:20 | C01: never | false alarms: 0 []
   older than 28 hours                C11: 09:20 | C01: never | false alarms: 0 []
   older than 30 hours                C11: 11:20 | C01: never | false alarms: 0 []

2. Rule B: is today's file here by the time we agreed?
   due by 06:00 (hour() >= 3, UTC)    C11: 06:00 | C01: 06:00 | false alarms: 0 []
   {'C11': '18 Nov 06:00 until 19 Nov 02:55', 'C01': '20 Nov 06:00 until 20 Nov 08:35'}
   the mistake: hour() >= 6           C11: 09:00 | C01: never | false alarms: 0 []

3. Is it late, or never coming?
   still missing at 09:00             C11: 09:00 | C01: never | false alarms: 0 []
   the latest arrivals of two months: ['08:39', '05:59', '05:59', '05:59'] of 1221

4. The target: files here by 06:00
   2026-10: files 620 of 620 = 100.0%   whole days 31 of 31 = 100.0%
   2026-11: files 598 of 600 = 99.7%   whole days 28 of 30 = 93.3%

5. From the bad file landing to the first alarm at 06:00
    1 The payments file arrives with no rows        landed 05:57, first alarm 06 Nov 06:00, 3 minutes, first morning: True
    2 Yesterday's claims, sent under today's name   landed 04:29, first alarm 11 Nov 06:00, 91 minutes, first morning: True
    3 The same claims file, sent twice              landed 05:43, first alarm 05 Nov 06:00, 17 minutes, first morning: True
    4 The same claims, with new claim numbers       landed 05:30, first alarm 13 Nov 06:00, 30 minutes, first morning: True
    5 One clinic sends nothing                      due 06:00, first alarm 18 Nov 06:00, 0 minutes, first morning: True
    6 A file is cut off halfway                     landed 05:05, first alarm 19 Nov 06:00, 55 minutes, first morning: True
    7 A file arrives five hours late                due 06:00, first alarm 20 Nov 06:00, 0 minutes, first morning: True
    8 amount_ksh becomes amount                     landed 04:16, first alarm 21 Nov 06:00, 104 minutes, first morning: True
    9 3 November becomes 11 March                   landed 04:44, first alarm 04 Nov 06:00, 76 minutes, first morning: True
   10 Member numbers lose their leading zeros       landed 03:41, first alarm 12 Nov 06:00, 139 minutes, first morning: True
   11 Medicine amounts in cents, not shillings      landed 04:27, first alarm 14 Nov 06:00, 93 minutes, first morning: True
   12 Every amount from every clinic is doubled     landed 04:14, first alarm 17 Nov 06:00, 106 minutes, first morning: True
   13 Claim amounts below zero                      landed 05:10, first alarm 07 Nov 06:00, 50 minutes, first morning: True
   14 Claims with no amount                         landed 03:49, first alarm 10 Nov 06:00, 131 minutes, first morning: True
   15 A visit type nobody agreed                    landed 04:34, first alarm 24 Nov 06:00, 86 minutes, first morning: True
   16 Claims for members who don't exist            landed 05:46, first alarm 25 Nov 06:00, 14 minutes, first morning: True
   17 Two clinics' codes are swapped                landed 03:36, first alarm 26 Nov 06:00, 144 minutes, first morning: True
   18 Payments larger than their claims             landed 05:37, first alarm 28 Nov 06:00, 23 minutes, first morning: True
   19 Amounts creep up 2% a day                     landed 03:52, first alarm 17 Nov 06:00, 128 minutes, first morning: True
   20 One amount with two digits swapped            not found
   19 mistakes: middle 76 minutes, longest 144

Everything worked
   ok, 16 s

== Memory
mabega-ep07-bench-1  176.3MiB / 2.441GiB
mabega-ep07-collector-1  38.27MiB / 512MiB
mabega-ep07-prometheus-1  72.74MiB / 1GiB
events_celery_beat  0B / 0B
events_celery_worker  0B / 0B
   ok, 2 s

Done: everything worked.
Prometheus: http://localhost:9095
Please send back: C:\Users\ADMIN\OneDrive\Desktop\mabega-ep07.log
Finished with it? python ep07_watch/run.py --clean


######## mabega-ep08.log

== Docker
   Docker 29.7.2, 8.0 GB, 6 CPUs
   Also running, and using memory: events_celery_beat, events_celery_worker
   ok, 2 s

== Build
   building the image. The first time this takes several minutes
   ok, 8 s

== Start, and make the data
2026-10: 61,677 claims, KSh 150,120,855, 48,069 payments
2026-11: 58,803 claims, KSh 143,114,960, 57,776 payments
   ok, 154 s

== November's findings
   taken from the Episode 7 run
   ok, 1 s

== The rules
NightDidNotRun           ok
   NoFilesToday             ok
   WholeDayWrong            ok
   ClinicFileMissing        ok
   ClinicFileStillMissing   ok
   FileSentBack             ok
   6 rules, 0 not allowed in
an empty payments file is an alarm: ['2026-10-01', '2026-10-02', '2026-10-03', '2026-11-05']
   the same, from the first payment day (2026-10-04): ['2026-11-05']
Checking /etc/mabega/prometheus.yml
  SUCCESS: 1 rule files found
 SUCCESS: /etc/mabega/prometheus.yml is valid prometheus config file syntax

Checking /etc/mabega/rules.yml
  SUCCESS: 6 rules found
Checking '/etc/mabega/alertmanager.yml'  SUCCESS
Found:
 - global config
 - route
 - 2 inhibit rules
 - 4 receivers
 - 1 templates
  SUCCESS
   ok, 7 s

== November, four ways
plain  alarms sent in:  97   messages:  97  {'team': 97}   alarms in them: 97   most messages in one morning: 40
      the first one, whole: '[FIRING:1] GX claims_C08.csv 04 Nov GX: wrong day ' 'GX claims_C08.csv\r\n'
file   alarms sent in:  63   messages:  63  {'team': 63}   alarms in them: 63   most messages in one morning: 21
ours   alarms sent in:  63   messages:  25  {'moraa': 23, 'phone': 2}   alarms in them: 42   most messages in one morning: 2
      mistakes in these messages: [1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19] 18 | only on the health page: [7] | in none: [20] | told a day or more later: [(19, '18 Nov')]

--- to phone@mabega.example | Wekesa, 1 to fix, morning of 17 Nov 
20 of 20 clinics have wrong amounts. That's one fault, probably ours.
  Reports: finance_report, clinic_statements
  Do: stop the finance report, then look at what they share
  By: 08:00
  Help: https://example.com/mabega/runbooks/WholeDayWrong.md


--- to phone@mabega.example | Moraa, 1 to fix, morning of 18 Nov 
C11: nothing came.
  Reports: finance_report, clinic_statements, visits_by_type, medicines_used
  Do: phone the clinic
  By: 09:00
  Help: https://example.com/mabega/runbooks/ClinicFileStillMissing.md


--- to moraa@mabega.example | Moraa, 1 to fix, morning of 18 Nov 
C17: amounts don't match the price list. The clinic says KSh 188,420.
  Reports: finance_report, clinic_statements
  Do: send the file back, with this reason
  By: 09:00
  Help: https://example.com/mabega/runbooks/FileSentBack.md


--- to moraa@mabega.example | Moraa, 2 to fix, morning of 19 Nov 
C02: not the number of claims the clinic sent. The clinic says KSh 448,450.
  Reports: finance_report, clinic_statements, visits_by_type, medicines_used
  Do: send the file back, with this reason
  By: 09:00
  Help: https://example.com/mabega/runbooks/FileSentBack.md
C17: amounts don't match the price list. The clinic says KSh 212,065.
  Reports: finance_report, clinic_statements
  Do: send the file back, with this reason
  By: 09:00
  Help: https://example.com/mabega/runbooks/FileSentBack.md
quiet  alarms sent in:  63   messages:   0  {}   alarms in them: 0   most messages in one morning: 21   held back because Moraa was already on it: 0
      mistakes in these messages: [] 0 | only on the health page: [7] | in none: [1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20] | told a day or more later: []
      mornings with a message: 0 of 30. Held back: {}
   ok, 280 s

== Live: a morning with no files
trace 3fba2beff8908320711210f12dd693c7
   waiting 60 s
firing: {'NoFilesToday firing': 1, 'ClinicFileMissing pending': 19, 'ClinicFileStillMissing firing': 19, 'FileSentBack firing': 1}
   messages: 1
   ['phone@mabega.example'] Wekesa, 1 to fix | 19 of 20 clinics have sent nothing today. That's one fault, probably ours.
  Reports: all of them
  Do: check that our own upload page is up
  By: 07:00
  Help: https://example.com/mabega/runbooks/NoFilesToday.md
   ok, 118 s

== Kilonzo's page
Grafana: {'database': 'ok', 'version': '13.4.1', 'commit': '25306c3ca1d6041a9bb335bc5f88594c99587a5f'}
   page: Can I use the report? | can a visitor edit it? False
   Can I use this morning's finance report?: [[0]]
   Clinics in the report, out of 20: [[17]]
   About how much money isn't in it yet: [[787845]]
   Who is on it: (text)
   Not in the report, and why: [[1], [1], [1]]
   The last 30 mornings: [[0]]
   ok, 53 s

== Memory
mabega-ep08-plain-1  12.79MiB / 256MiB
mabega-ep08-alertmanager-1  16.93MiB / 256MiB
mabega-ep08-collector-1  266.3MiB / 512MiB
mabega-ep08-grafana-1  795.5MiB / 1GiB
mabega-ep08-bench-1  66.59MiB / 2.441GiB
mabega-ep08-mailbox-1  16.94MiB / 256MiB
mabega-ep08-prometheus-1  46.8MiB / 1GiB
events_celery_worker  0B / 0B
   ok, 2 s

Done: everything worked.
Kilonzo's page: http://localhost:3060/d/health
Please send back: C:\Users\ADMIN\OneDrive\Desktop\mabega-ep08.log, and a screenshot of that page
Finished with it? python ep08_alerts/run.py --clean
```

## Episode 9, workspace (Linux, 2 cores), 2026-12-28

The checks were fingerprinted (`freeze.py`, 20 files) and `planted_december.yaml` was saved (sha256 57b7db46c2a77a90...) before any check saw December. December: 58,389 claims, KSh 141,795,920, 57,177 payments.

First run, nothing repaired: the door 47 findings (111 s), the contract 7 (132 s). The load with dbt's tests, and the clinic totals, fell over: "Could not convert string '3,000' to INT64". 14 of 30 found.

One repair in `pipeline/load_plain.py`: a file nobody can read stays out, and the others go on. The rules didn't change. Then:

```
first run, half of the checks down: 11 of 20 known kinds, 3 of 10 new ones
after the repair:                    19 of 20 known kinds, 5 of 10 new ones

    1 The payments file arrives with no rows                 the door (GX)
    2 Yesterday's claims, sent under today's name            the door (GX), the load and dbt tests, clinic totals
    3 The same claims file, sent twice                       the load and dbt tests, clinic totals
    4 The same claims, with new claim numbers                the load and dbt tests, clinic totals
    5 One clinic sends nothing                               clinic totals
    6 A file is cut off halfway                              clinic totals
    7 A file arrives five hours late                         clinic totals
    8 amount_ksh becomes amount                              the door (GX), the contract, the load and dbt tests
    9 Day and month change places                            the door (GX)
   10 Member numbers lose their leading zeros                the door (GX), the contract, the load and dbt tests
   11 Medicine amounts in cents, not shillings               the door (GX), clinic totals
   12 Every amount from every clinic is doubled              the door (GX), clinic totals
   13 Claim amounts below zero                               the door (GX), the contract, the load and dbt tests, clinic totals
   14 Claims with no amount                                  the door (GX), the contract, the load and dbt tests, clinic totals
   15 A visit type nobody agreed                             the contract
   16 Claims for members who don't exist                     the load and dbt tests
   17 Two clinics' codes are swapped                         clinic totals
   18 Payments larger than their claims                      the load and dbt tests
   19 Amounts creep up 2% a day                              the door (GX)
   20 One amount with two digits swapped                     -- NOT FOUND --
   21 Six rows of another clinic in the file                 clinic totals
   22 Amounts written 1,200 and not 1200                     the door (GX), the contract, the load and dbt tests, clinic totals
   23 The last row of a file is lost                         clinic totals
   24 The quantity and amount columns change places          the door (GX), the contract, the load and dbt tests, clinic totals
   25 Dental visits written down as lab visits               the door (GX)
   26 10 packs typed, and not 1                              -- NOT FOUND --
   27 The claim is on another member's number                -- NOT FOUND --
   28 A day's payments sent again, with new numbers          -- NOT FOUND --
   29 Last week's claims again, with new dates and numbers   -- NOT FOUND --
   30 The clinic makes its file before closing time          -- NOT FOUND --

   findings: 144 {'the door (GX)': 47, 'the contract': 7, 'the load and dbt tests': 19, 'clinic totals': 71}
   found by one check only: the door (GX) [1, 9, 19, 25]
   found by one check only: the contract [15]
   found by one check only: the load and dbt tests [16, 18]
   found by one check only: clinic totals [5, 6, 7, 17, 21, 23]
   false alarms: 13 [('2026-12-02', 'claims_C10.csv'), ('2026-12-08', 'claims_C16.csv'), ('2026-12-16', 'claims_C05.csv'), ('2026-12-21', 'payments.csv'), ('2026-12-23', 'payments.csv'), ('2026-12-24', 'payments.csv'), ('2026-12-25', 'claims_C16.csv'), ('2026-12-25', 'claims_C17.csv'), ('2026-12-25', 'claims_C18.csv'), ('2026-12-25', 'claims_C19.csv'), ('2026-12-25', 'claims_C20.csv'), ('2026-12-25', 'payments.csv'), ('2026-12-26', 'payments.csv')]
   the 14th: ['GX: not the list price', 'contract: claim_id, member_no, clinic_code, visit_date, visit_type, medicine_code, quantity, amount_ksh, ', 'the load stopping', 'clinic totals: only one of the two came']
```

What would have caught the misses (written after seeing them):

```
a claim is paid twice                    2026-11: flags   0, finds [], false alarms 0 
   a claim is paid twice                    2026-12: flags   1, finds [28], false alarms 0 
   more packs than October ever saw (6)     2026-11: flags   0, finds [], false alarms 0 
   more packs than October ever saw (6)     2026-12: flags   2, finds [24, 26], false alarms 0 
   rows unusual: over 25%, and over 15      2026-11: flags  25, finds [3, 4, 5, 6, 7, 17], false alarms 9 {'01': 3, '14': 1, '15': 4, '22': 1}
   rows unusual: over 25%, and over 15      2026-12: flags  86, finds [3, 4, 5, 6, 7, 10, 17, 19, 21, 22, 29, 30], false alarms 59 {'06': 1, '12': 18, '13': 3, '20': 1, '25': 17, '26': 17, '27': 2}

   the false alarms of the frozen checks:
      2026-12-02 claims_C10.csv | dbt: same visit, new number
      2026-12-08 claims_C16.csv | dbt: same visit, new number
      2026-12-16 claims_C05.csv | dbt: same visit, new number
      2026-12-21 payments.csv | dbt: larger than its claim
      2026-12-23 payments.csv | dbt: larger than its claim
      2026-12-24 payments.csv | dbt: larger than its claim
      2026-12-25 payments.csv | dbt: larger than its claim
      2026-12-26 payments.csv | dbt: larger than its claim
      2026-12-25 claims_C16.csv | clinic totals: nothing came
      2026-12-25 claims_C17.csv | clinic totals: nothing came
      2026-12-25 claims_C18.csv | clinic totals: nothing came
      2026-12-25 claims_C19.csv | clinic totals: nothing came
      2026-12-25 claims_C20.csv | clinic totals: nothing came
```

The incident through the real monitoring: 63 spans, red ones: the night, `check file claims_C09.csv`, `load the warehouse`. The night after the repair took 19.5 s. NightDidNotRun rings at 08:00, the new NightNotFinished at 06:15 (`promtool test rules after_test.yml`).

Two corrections were made to the scoreboard (not to the checks) after the first run: the swapped clinics don't count as found on the doubled day, and a payments mistake only counts on a payments file. Both made the score lower.
