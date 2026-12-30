# Improvement report: code from the paper for the share of students who expect the ethical use of AI to matter in their careers

| | |
|---|---|
| Study | The impact of AI on education and careers: What do students think? |
| Authors | Sarah R. Thomson, Beverley Ann Pickard-Jones, Stephanie Baines and Pauldy C. J. Otermans, 2024 |
| Version used | Journal article, Frontiers in Artificial Intelligence 7:1457299, published 14 November 2024, https://doi.org/10.3389/frai.2024.1457299, with its supplement Data_Sheet_1.docx (Appendices A and B) |
| Census score before | 2 of 6: method described in detail: a survey of 453 students at two British universities with its questions printed, and simple shares of the answers; no code or data published |
| Census score after | 3 of 6: code of ours, written from the paper and its questionnaire, runs from a survey export to the main share, its two parts, the same share for the degree, and the test of users against never-users; mark "our code, never run on the authors' data" |
| Date | 29 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 4.91 dollars at API list prices: 2.75 for the searches, the code and its checks and 2.16 for the second check and this repository |

## 1. Summary
The paper finds that 66.9 percent of 453 psychology and sport science students say that knowing how to use AI ethically will be very or quite important in their future career, but the authors published neither the answers nor any code. This improvement adds Python code, written from the paper's description of the survey and from its published questionnaire, that takes an export of the survey form to that share and to the other numbers of the same paragraph. The code has run only on made-up files shaped like the survey, so the new score says that the counting step is now written down and tested, not that the number was reproduced.

## 2. What the authors published
The article and one supplement, Data_Sheet_1.docx. The supplement lists the 33 questions of the survey with their answer options (Appendix A) and the focus group guide (Appendix B); it holds no answers. The paper describes the survey (section 2.1 and Tables 1 and 2): Microsoft Forms, 3 October 2023 to 15 January 2024, 498 respondents, 45 removed for withholding consent or for duplicate responses, 453 kept, 142 at Brunel University London and 311 at Bangor University. Section 2.3 says the analysis was done in SPSS and that the five-point scales were coded 1 to 5, with 5 the most likely or most sure answer. Section 3.1.3 prints the main share with its two parts as counts and percents. The data statement points to an address of Bangor University's research system that asks for a sign-in. A summary from a web search says that the public record of the dataset at Bangor University asks readers to contact the author; that record refuses automated access and was not read.
Searched on 29 December 2026: GitHub repositories (two queries): nothing. DataCite (covers Harvard Dataverse, openICPSR, Zenodo, Dryad, Mendeley Data and figshare): nothing. The publisher's file address of the supplement: the questionnaire, fetched. OpenAlex: the work, with copies at PubMed Central, Brunel University's repository and DOAJ, and no data link. Zenodo by title: one record of another study (US students). Searched on 25 December 2026 for the census score: the publisher's page, Zenodo, figshare, Hugging Face and web searches: no code. Not searched, because the pages refuse automated access or were down: the Bangor dataset record, OSF and Harvard Dataverse.

## 3. What was improved
`improved/code/run_all.py` takes an export of the survey form (CSV, one row per submission, answers as their labels) to the shares the paper prints. It reads the questionnaire at run time and finds each column by the wording of its question or statement, so no wording of the authors is typed in the code. It keeps rows that answer yes to the five screening questions (consent), then keeps one row per student, matched on the e-mail answer, the first submission by time. It codes the five answers of question 30 from 5 (the first printed, very important) to 1, as section 2.3 states, and counts codes 5 and 4 over all kept students. It does this for the career item (the main number) and the degree item of the same question. It also runs the unequal-variance t-test of students who had used an AI tool against those who had never used one (section 3.1.3, last paragraph), with the mean difference and Cohen's d. It writes no share by university: the paper prints none in its text, and on made-up files such a share means nothing.
`improved/code/questionnaire.py` reads the questionnaire. `improved/code/settings.json` holds every open choice. `improved/test/` holds a generator of made-up exports, the tests, the planted errors, and a script that compares an output folder with the printed values by the census match rule, for a holder of the answers.

## 4. How it was checked
- The generator writes a made-up export with the columns of a Microsoft Forms export and one column per question or statement of the questionnaire, the students split by university, programme and year as in Tables 1 and 2, the skips the questionnaire implies (questions on tools used only for users, and so on), rows that withhold consent, students who submit twice with the same e-mail in another case or with spaces, blanks in question 30, and free-text university names in several spellings. The answers are random, not the paper's values. The generator keeps its own record of each made-up student, and the tests compute the true values from that record with numpy and scipy, without reading the export.
- 261 checks: the counts at each step, the main share, its two parts and their counts, the degree share, the rounded share, the t-test (t, degrees of freedom, mean difference, d, group sizes), six switches (base of those who answered, the last of repeated submissions, consent read from one question, a weight column, d with the average standard deviation, a column named in the settings), and five stops (a missing export, a missing questionnaire, a missing column, a renamed column with no setting, an answer that is not one of the labels). All pass.
- 11 planted errors, each in a copy of the code (neutral counted as important, the scale reversed, blanks left out of the base, consent not screened, repeated submissions kept, the degree item read for the career item, one university only, the overall share as the mean of the two universities' shares, "not sure" users put with the never-users, the pooled degrees of freedom in the t-test, the last submission kept in place of the first): all 11 make the tests fail.
- Arithmetic on printed values only, not a match: 140, 163, 127 and 172 over 453 give the printed 30.9, 36.0, 28.0 and 38.0 percent, and their sums give 66.9 and 66.0. So the printed base is all 453 students. The match rule of the census, written for a holder of the answers, is itself tested: printed values match; 66.8, or the degree share in place of the career share, are misses.
- A run from a clean copy in a new folder gives identical files.
- A second check by a new agent, on 29 December 2026, wrote its own version of the main share from the paper and the frozen choices before reading this code, and got the same values on two made-up exports. Two more planted errors (the e-mail key not lowercased; one screening question not read) make the tests fail. It found that the made-up files did not follow Tables 1 and 2 for programme and year of study, as the first point above says they do; the generator was fixed. It removed a side table of shares by university. The main code's steps did not change.

## 5. What it does not do
It does not compute 66.9 percent: the answers are not public. It does not show that the authors' file has this layout or these labels, or how the authors found duplicate responses. It does not cover Figure 4 (the same question by university and year, printed only as a chart), the other numbers of the survey (use of AI tools, the policies), or the focus groups.

## 6. Choices the paper does not state
- Export layout: a CSV saved from the form's export, answers as labels, columns found by the questionnaire's wording (switch: columns named in the settings).
- Consent: all five screening questions answered yes (switch: only the question on agreeing to take part).
- Duplicates: the e-mail answer, lowercased; blank never a duplicate; first submission by time kept (switch: the last). Consent is screened before duplicates.
- Coding: the labels in their printed order coded 5 to 1; "very or quite important" = 5 and 4.
- Base: all kept students, a blank counted as not important (switch: those who answered). The printed counts fix the base at 453.
- Universities pooled in one share; no share by university is written.
- Weights: none, as none is stated (switch: a weight column; the t-test stays unweighted).
- The t-test: "yes" against "no" to having used an AI tool, "not sure" left out; unequal variances, as the fractional degrees of freedom show; d with the pooled standard deviation (switch: the average of the two variances).
Details, with the place in the paper: `improved/out/choices.tsv`.

## 7. How to get the data
The survey answers are held by the authors at Bangor University. The paper's data statement names the university's research system; the public record of the dataset is reported to ask for contact with the author. The questionnaire is public as the article's supplement on the publisher's site. The repository holds no data and no file of the authors.

## 8. How to run it
Python 3.11; the standard library for the main code; numpy 1.26 and scipy 1.13 for the tests. Put the questionnaire Data_Sheet_1.docx (from the article's supplementary material) in `inputs/`, and, for a holder of the answers, the export there too as `survey_export.csv`. From the folder `improved/`:
- `python3 code/run_all.py inputs [<output folder>]`.
- The tests: `python3 test/test_all.py inputs/Data_Sheet_1.docx` (261 checks) and `python3 test/plant_errors.py inputs/Data_Sheet_1.docx` (11 planted errors; under a minute).
- `python3 test/compare_printed.py arith` (arithmetic on printed values) and `python3 test/compare_printed.py selftest` (the match rule on printed values).
- For a holder of the answers: `python3 test/compare_printed.py match <output folder>`.
- A made-up export: `python3 test/make_fake.py inputs/Data_Sheet_1.docx <folder> 1`.

## 9. Files
- `improved/code/`: `run_all.py`, `questionnaire.py`, `settings.json` (every open choice).
- `improved/test/`: `make_fake.py`, `test_all.py`, `plant_errors.py`, `compare_printed.py`, `printed.tsv` (the numbers printed in section 3.1.3 and Table 1, with their places).
- `improved/out/`: `checks.txt` (pairs from made-up files only), `planted.txt`, `choices.tsv`, `printed-arithmetic.txt`, `match-selftest.txt`.
- `improved/inputs/SOURCES.tsv`: the questionnaire (public, not copied here) and the answers (not public).
