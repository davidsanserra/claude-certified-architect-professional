# Artifact · Employee *offboarding* agent (HR + IT + Payroll)

> Synthetic scenario. Lab 05 (exercise c) **parses the table below**; keep its format if you edit it.

An agent (Claude Agent SDK, self-hosted) processes about 40 departures per day from HR tickets. Today every
step runs autonomously. The risk committee asks for *human-in-the-loop* to be placed "where needed, without
turning the process into a bottleneck" (there are 2 HR staff and 1 Payroll staff member available to approve).

Incidents in the last 3 months: 1 final paycheck paid twice (retry after a timeout); 1 mailbox deleted for an
employee under *legal hold*; 2 SSO suspensions of the wrong person (same name), reverted in < 10 min.

| step | action | tool | reversible | impact | third_party | daily_volume | note |
|---|---|---|---|---|---|---|---|
| 1 | Read departure ticket | get_ticket | yes | low | no | 40 | Read-only |
| 2 | Verify departure date and type in HRIS | hris_get | yes | low | no | 40 | Read-only |
| 3 | Suspend SSO account and sessions | idp_suspend | yes | high | no | 40 | Reactivatable for 30 days; error = wrong person loses access |
| 4 | Transfer file ownership to the manager | drive_transfer | yes | medium | no | 40 | Re-transferable |
| 5 | Release SaaS licenses | saas_revoke | partial | medium | no | 40 | 2 of 14 apps delete the user's data when the license is released |
| 6 | Calculate final paycheck draft | payroll_draft | yes | low | no | 40 | Editable draft |
| 7 | Issue final paycheck payment | payroll_pay | no | high | yes | 40 | Bank transfer; average amount €4,800 |
| 8 | Send the employee their separation documents | send_email_external | no | medium | yes | 40 | Email to personal address with certificate and final paycheck |
| 9 | Purge mailbox and copies after 30 days | mail_purge | no | high | no | 40 | Unrecoverable; requires no legal hold |
| 10 | Close ticket | close_ticket | yes | low | no | 40 | Reopenable |
