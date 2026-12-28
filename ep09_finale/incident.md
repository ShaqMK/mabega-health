# 15 December 2026: the report was 40 minutes late

*A write-up for everybody. It says what happened and what we change. It doesn't say whose fault it was, because that isn't what broke.*

The people and the clock times in this story are invented. The files, the crash, the alarm times, the numbers and the repair are real: `python ep09_finale/first_run.py`, `second_run.py`, and `promtool test rules after_test.yml`.

**What people felt.** The five reports are usually ready at 08:00. They came at 08:40, without one clinic. Kilonzo opens his at 09:00, so this was a near miss.

**What happened**

| Time | What |
|---|---|
| 05:50 | C09's file for 14 December lands. Its amounts are written `3,000` and not `3000` |
| 06:00 | The night starts. The door rejects the file, as it should, and logs it |
| 06:00 | The load opens every file, also the rejected one. It can't read `3,000`, and stops. No clinic is loaded. dbt and the clinic totals never run |
| 08:00 | First alarm: NightDidNotRun. It waits for 26 hours without a success |
| 08:05 | The trace shows one red step, "load the warehouse". The log shows one rejected file, C09 |
| 08:25 | The repair: a file that can't be read stays out, and the others go on |
| 08:40 | The night has run again. 19 of 20 clinics are in. C09's 128 claims, KSh 292,665, are waiting for a new file |

**Why it happened.** The door and the load didn't talk to each other. One file could stop all twenty. We had tested a renamed column, so we believed that the load could handle a strange file.

**Why it took so long to notice.** The alarm measured hours since the last success, and not "is tonight's run finished?".

**What went well.** The door and the contract both rejected the file. The trace pointed at the step. No wrong number reached anybody.

**What we change**

| Change | Owner | Done |
|---|---|---|
| A file that can't be read stays out, and the others go on | Wekesa | yes |
| New alarm NightNotFinished: rings at 06:15, not 08:00 | Wekesa | yes, tested |
| The load skips every file the door rejected | Wekesa | no |
| Add "amounts are plain numbers, with no commas" to the contract's description | Moraa | no |
