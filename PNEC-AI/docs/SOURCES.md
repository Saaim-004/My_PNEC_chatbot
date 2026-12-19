# PNEC dataset and references

The file in `data/pnec_dataset.csv` retains the original six fields and 599 IDs in order. Some questions intentionally share an answer. There are 417 distinct answer strings. Topics help the assistant resolve follow-ups. Aliases provide alternate wording, including Roman Urdu and Urdu. Answers remain in their original language.

The importer separates the paired source links at IDs 30, 50, 51 and 52. The active dataset has 603 link occurrences and 43 distinct URLs. Each row retains its original source note. The app and terminal show these notes with the answer. The current contents of the linked pages have not been checked for this conversion. A university domain alone does not establish that the answer is official or current.

## Entries to review

These warnings report differences within the supplied records. They do not decide which policy applies today. Other rows may need review as well.

| Topic | Record IDs | What to confirm |
|---|---|---|
| Attendance | 37, 169–171 | General 80% guidance versus a 75% per-subject exam requirement in the joining instructions. Ask the department which rule applies. |
| Weekday hours | 86, 329–331 | Opening and closing times differ. Confirm the current library schedule. |
| Weekends | 87, 332–334 | Sources disagree about normal weekend opening. Check for exam exceptions. |
| Borrowing | 89, 137 | The entries mention one book or seven. Check the circulation limit for the student category. |

When you confirm a policy, update the relevant answers and links together. Record the check date in `reviewed` and remove obsolete warnings only after reconciling the entries. Restart the app after saving the CSV. Keep ID values stable so evaluation cases continue to reference the intended records.

## Category counts

| Category | Questions |
|---|---:|
| Academic | 84 |
| Admissions | 156 |
| Career | 20 |
| Computer Science | 50 |
| Contact | 35 |
| Departments | 54 |
| General | 18 |
| Library | 52 |
| Student Life | 119 |
| Transport | 11 |

## Link directory

Follow a link to review the source. The ID column points back to the CSV.

| Source | Record IDs |
|---|---|
| [pnec.nust.edu.pk · home](https://pnec.nust.edu.pk/) | 1, 3–4, 25–27, 31–47, 85–93, 102–110, 116–118, 122, 511–513, 529, 545–547, 558–560, 575, 578, 586, 588–589 |
| [pnec.nust.edu.pk · contact](https://pnec.nust.edu.pk/contact/) | 2, 16–19, 71, 111–112, 114, 403–422 |
| [pnec.nust.edu.pk · department-of-computer-science](https://pnec.nust.edu.pk/departments/department-of-computer-science/) | 5–6, 8–9, 11, 30, 49–60, 62, 115, 251–268 |
| [pnec.nust.edu.pk · programs](https://pnec.nust.edu.pk/programs/) | 7, 28, 30, 48, 61, 64–68, 119–121, 131–135, 269–277 |
| [pnec.nust.edu.pk · departments](https://pnec.nust.edu.pk/departments/) | 10, 12–15, 63, 69–70, 123–130, 278–301 |
| [pnec.nust.edu.pk · joining-instructions-folder-for-new-ug-students](https://pnec.nust.edu.pk/downloads/joining-instructions-folder-for-new-ug-students/) | 20–24, 50–52, 79–80, 83–84, 94–101, 113, 145–148, 188, 190–192, 376–378 |
| [pnec.nust.edu.pk · administrative-management](https://pnec.nust.edu.pk/administrative-management/) | 29, 172–174 |
| [ugadmissions.nust.edu.pk · home](https://ugadmissions.nust.edu.pk/) | 72–74, 76–78, 81–82, 202, 212, 219, 441–446 |
| [nust.edu.pk · subjects-included-in-net-with-weightings](https://nust.edu.pk/admissions/undergraduates/subjects-included-in-net-with-weightings/) | 75 |
| [pnec.nust.edu.pk · pnec-library](https://pnec.nust.edu.pk/pnec-library/) | 136–139, 141–142, 144, 326–328, 520–523 |
| [pnec.nust.edu.pk · e-resources](https://pnec.nust.edu.pk/collaboration/e-resources/) | 140, 344–355 |
| [pnec.nust.edu.pk · pnec-library](https://pnec.nust.edu.pk/downloads/pnec-library/) | 143 |
| [pnec.nust.edu.pk · student-affairs](https://pnec.nust.edu.pk/downloads/student-affairs/) | 149–151, 176–177, 179, 187, 189, 368–375 |
| [pnec.nust.edu.pk · student-societies-clubs](https://pnec.nust.edu.pk/about-us/student-societies-clubs/) | 152–168, 200, 379–402, 567–574, 579 |
| [pnec.nust.edu.pk · Joining-Instructions-Booklet-2024-.pdf](https://pnec.nust.edu.pk/wp-content/uploads/2020/10/Joining-Instructions-Booklet-2024-.pdf) | 169–171, 178, 180, 508–510 |
| [pnec.nust.edu.pk · examinations-ohts](https://pnec.nust.edu.pk/downloads/examinations-ohts/) | 175, 186 |
| [pnec.nust.edu.pk · cms](https://pnec.nust.edu.pk/downloads/cms/) | 181–185, 197, 359–367 |
| [pnec.nust.edu.pk · downloads](https://pnec.nust.edu.pk/downloads/) | 193–194, 196, 198–199, 356–358, 505–507, 514–519 |
| [pnec.nust.edu.pk · Joining-Instructions-for-UG-Civilian-Students-2.pdf](https://pnec.nust.edu.pk/wp-content/uploads/2020/10/Joining-Instructions-for-UG-Civilian-Students-2.pdf) | 195, 536, 539–540, 550–552, 557, 562–564, 566, 580–585, 587, 590–595, 599 |
| [nust.edu.pk · undergraduates](https://nust.edu.pk/admissions/undergraduates/) | 201, 210–211, 218 |
| [nust.edu.pk · eligibility-criteria-for-ug-programmes](https://nust.edu.pk/admissions/undergraduates/eligibility-criteria-for-ug-programmes/) | 203–208, 423–428 |
| [nust.edu.pk · salient-features](https://nust.edu.pk/admissions/undergraduates/salient-features/) | 209 |
| [nust.edu.pk · merit-criteria-for-admission-on-net-basis](https://nust.edu.pk/admissions/undergraduates/merit-criteria-for-admission-on-net-basis/) | 213–217, 429–440 |
| [nust.edu.pk · ug-admission-application-processing-fee](https://nust.edu.pk/admissions/undergraduates/ug-admission-application-processing-fee/) | 220 |
| [nust.edu.pk · undergraduate-selection-process](https://nust.edu.pk/admissions/undergraduates/undergraduate-selection-process/) | 221–225 |
| [nust.edu.pk · undergraduate-financial-matters](https://nust.edu.pk/admissions/fee-structure/undergraduate-financial-matters/) | 226–232, 447–463 |
| [nust.edu.pk · scholarships](https://nust.edu.pk/admissions/scholarships/) | 233 |
| [nust.edu.pk · frequently-asked-questions-faqs](https://nust.edu.pk/admissions/scholarships/frequently-asked-questions-faqs/) | 234, 239, 249, 482–483 |
| [nust.edu.pk · need-based-financial-aid](https://nust.edu.pk/admissions/scholarships/need-based-financial-aid/) | 235–236, 238, 241–243, 247–248, 250, 464–481, 484–492 |
| [nust.edu.pk · guidelines-to-access-and-submit-need-based-financial-aid-application-form-nfaaf](https://nust.edu.pk/admissions/scholarships/guidelines-to-access-and-submit-need-based-financial-aid-application-form-nfaaf/) | 237 |
| [fao.nust.edu.pk · documentation-requirement-for-nust-need-based-scholarship](https://fao.nust.edu.pk/documentation-requirement-for-nust-need-based-scholarship/) | 240 |
| [nust.edu.pk · interest-free-loan-ihsan-trust](https://nust.edu.pk/admissions/scholarships/interest-free-loan-ihsan-trust/) | 244 |
| [nust.edu.pk · financial-assistance-for-undergraduate-students](https://nust.edu.pk/admissions/scholarships/financial-assistance-for-undergraduate-students/) | 245 |
| [nust.edu.pk · other-opportunities](https://nust.edu.pk/admissions/scholarships/other-opportunities/) | 246 |
| [pnec.nust.edu.pk · faculty](https://pnec.nust.edu.pk/faculty/) | 302–307 |
| [pnec.nust.edu.pk · research-labs](https://pnec.nust.edu.pk/research/research-labs/) | 308–325 |
| [pnec.nust.edu.pk · contact-us](https://pnec.nust.edu.pk/collaboration/contact-us/) | 329–343 |
| [prl.pnec.nust.edu.pk · contact.html](https://prl.pnec.nust.edu.pk/contact.html) | 493–504 |
| [pnec.nust.edu.pk · Joining-Instructions-Booklet.pdf](https://pnec.nust.edu.pk/wp-content/uploads/2020/10/Joining-Instructions-Booklet.pdf) | 524–528 |
| [campuslife.nust.edu.pk · NUST-Hostel-Rules.pdf](https://campuslife.nust.edu.pk/wp-content/uploads/2022/08/NUST-Hostel-Rules.pdf) | 530–535, 537–538, 541–544, 548–549, 553–556, 561 |
| [nust.edu.pk · UG-Student-Handbook.pdf](https://nust.edu.pk/wp-content/uploads/2020/03/UG-Student-Handbook.pdf) | 565, 596–598 |
| [tribune.com.pk · entertainment](https://tribune.com.pk/story/1516226/entertainment) | 576 |
| [site-association.org · national-university-of-science-technology-nust-organized-open-house-career-fair](https://site-association.org/event/national-university-of-science-technology-nust-organized-open-house-career-fair) | 577 |
