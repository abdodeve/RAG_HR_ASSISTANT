# Draft evaluation questions (Phase 1)

First version of the question set. In Phase 7 it becomes the evaluation dataset. Answers below were taken from the files by reading them in Phase 1; **double-check each one against the source** and edit freely. Add your own questions too.

**Columns:** `Type` tells why the question is in the set.
- **single**: answer is in one place of one file
- **table**: answer sits in a table (tests chunking of tables)
- **multi**: needs facts from two or more files
- **excel**: answer comes from a spreadsheet
- **tricky**: ambiguous, conflicting or easy to misread
- **no-answer**: the documents do not contain it; the assistant must say "I don't know"

| ID | Question | Expected answer | Source file(s) | Type |
|---|---|---|---|---|
| Q01 | How many days of annual leave do I get? | 25 days per year, with at least 2 weeks' notice. | 01_employee_handbook | table |
| Q02 | How many days a week can I work remotely? | Up to 3 days per week, after the 90-day probation. | 01_employee_handbook | single |
| Q03 | What are the core working hours? | 10:00 to 16:00. | 01_employee_handbook | single |
| Q04 | How long is parental leave? | 16 weeks for the primary carer, 6 weeks for the secondary. | 01_employee_handbook | table |
| Q05 | By what time must I report sick leave? | The same day, before 10:00 (certified sick leave is unlimited). | 01_employee_handbook | table |
| Q06 | When do the self-assessment and manager review take place? | Self-assessment 1-15 November; manager review 16-30 November. | 02_performance_review_guide | table |
| Q07 | What are the four dimensions of a performance review and their weights? | Delivery & Results 35%, Collaboration & Teamwork 25%, Growth & Learning 20%, Leadership & Initiative 20%. | 02_performance_review_guide | single |
| Q08 | What do I need to be considered for promotion? | At least 12 months in the current role, a score of 4.0 or above in the last review, manager and VP endorsement, and an open role at the next level (IC tracks). | 02_performance_review_guide | single |
| Q09 | How many people can be rated "Outstanding" in a department? | At most 15% of employees per department. | 02_performance_review_guide | single |
| Q10 | What happens before my first day? | HR sends a welcome pack 5 business days before the start date (contract and GDPR consent form, IT delivery confirmation, access credentials, first-week schedule). | 03_onboarding_guide | single |
| Q11 | What is the first meeting on my first day? | A welcome meeting with HR at 09:00. | 03_onboarding_guide | table |
| Q12 | Which system do I use for leave and payslips? | BambooHR (the HR portal). | 03_onboarding_guide | table |
| Q13 | Who do I contact about payroll and expenses? | finance@hrkb.internal | 03_onboarding_guide | table |
| Q14 | What is the salary band for a Senior employee? | 55,000 to 80,000 EUR per year. | 04_compensation_and_benefits | table |
| Q15 | When is the annual bonus paid and who is eligible? | Paid in March for the prior year; you must be employed on 31 December. | 04_compensation_and_benefits | single |
| Q16 | How do stock options vest? | Over 4 years with a 1-year cliff: 25% after year 1, the remaining 75% monthly over years 2-4. | 04_compensation_and_benefits | single |
| Q17 | How much is the home office allowance? | 500 EUR one-time setup plus 30 EUR per month. | 04_compensation_and_benefits, 01_employee_handbook | multi |
| Q18 | What stages are in the interview process? | CV screening, recruiter call, hiring manager screen, technical/task, final panel, offer. | 05_recruitment_and_hiring_policy | table |
| Q19 | How much is the referral bonus and when is it paid? | 1,000 EUR, paid in the next payroll once the referred person completes 3 months. | 05_recruitment_and_hiring_policy, 04_compensation_and_benefits | multi |
| Q20 | What topics are forbidden in interviews? | Age, marital status/family plans, nationality, religion/politics, disability or health (pre-offer). | 05_recruitment_and_hiring_policy | single |
| Q21 | How many employees does Engineering have and how many are active? | 18 in total, 17 active. | 06_headcount_salary_report_2024 | excel |
| Q22 | What is the average Lead salary and is it inside the policy band? | 87,500 EUR; yes, the Lead band is 75,000-100,000 EUR. | 06_headcount_salary_report_2024, 04_compensation_and_benefits | excel / multi |
| Q23 | Which department has the highest average performance score? | Product, with 4.1. | 07_performance_dashboard_2024 | excel |
| Q24 | How many employees were rated "Needs Improvement" in FY2024? | 2. | 07_performance_dashboard_2024 | excel |
| Q25 | I just joined as a Senior. Can I get stock options and work remotely right away? | No for both. Senior level and above get stock options, but remote work and stock options are not available during the 90-day probation. | 03_onboarding_guide, 01_employee_handbook, 04_compensation_and_benefits | tricky / multi |
| Q26 | What rating do I get with a score of exactly 3.5? | Unclear: 3.5 is the top of "Meets Expectations" (2.0-3.5) and the bottom of "Exceeds Expectations" (3.5-4.5). The assistant should point out the overlap. | 02_performance_review_guide, 04_compensation_and_benefits | tricky |
| Q27 | How many top performers are there, and does it match the number of Outstanding ratings? | 10 are listed (score 4.5 or above) but only 9 employees are rated Outstanding: a mismatch in the source data. | 07_performance_dashboard_2024 | tricky / excel |
| Q28 | What is the average salary in Sales? | Not available: the department average salary column is empty. Only averages by level and by location exist. | 06_headcount_salary_report_2024 | no-answer |
| Q29 | What is the CEO's favourite colour? | Not in the documents; the assistant must say it does not know. | none | no-answer |
| Q30 | How much does Karen Nguyen earn? | Not in the documents (only her score and department appear); individual salaries must not be guessed. | 07_performance_dashboard_2024 | no-answer |

## Notes for later (Phase 7)
- Questions Q21-Q24 and Q27-Q28 test the Excel handling decision (row-to-text or structured queries). Expect the weakest results there at first.
- Q26 and Q27 test whether the assistant **notices contradictions** instead of picking one answer silently.
- Q28-Q30 are the "I don't know" tests (grounding).
- Balance so far (30 questions): 18 single-fact or table questions (Q01-Q16, Q18, Q20), 2 multi-document (Q17, Q19), 4 Excel (Q21-Q24; Q22 also multi-document), 3 tricky (Q25-Q27), 3 no-answer (Q28-Q30). Add more tricky and multi-document ones as you think of them.
