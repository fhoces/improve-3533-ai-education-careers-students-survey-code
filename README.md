# Improvement of "The impact of AI on education and careers: What do students think?" (Thomson, Pickard-Jones, Baines and Otermans)

Frontiers in Artificial Intelligence 7:1457299, November 2024.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
and its published questionnaire by the census project, that takes an export of the survey form to the share of students who say that knowing
how to use AI ethically will be very or quite important in their future career (section 3.1.3 of the paper), with its two parts, the same share
for the degree, and the t-test of users against never-users. The code has run only on made-up files. Everything is in `improved/`. It holds none
of the authors' materials and no data.

## Where to get the original materials

- **The paper**: https://doi.org/10.3389/frai.2024.1457299 (open access). The authors published no code. Section 2 of the report lists the
  places searched.
- **The questionnaire** (Appendix A of the supplement, public): `Data_Sheet_1.docx`, in the supplementary material of the article on the
  publisher's page, file address
  https://www.frontiersin.org/api/v4/articles/1457299/file/Data_Sheet_1.docx/1457299_data-sheet_1/1 (sha256 in `improved/inputs/SOURCES.tsv`).
  Place it in `improved/inputs/` under that name. The code reads the question wordings and the answer labels from it; none is typed in the code.
- **The survey answers**: not public. They are held by the authors at Bangor University. The paper's data statement names the university's
  research system; the public record of the dataset is reported to ask readers to contact the author. A holder of the answers saves the
  Microsoft Forms export as CSV, names it `survey_export.csv` and places it in `improved/inputs/`.

## Running

Python 3 (standard library) for the main code; numpy and scipy for the tests. From `improved/`, with the questionnaire in `inputs/`:

    python3 test/test_all.py inputs/Data_Sheet_1.docx       # 261 checks on made-up exports
    python3 test/plant_errors.py inputs/Data_Sheet_1.docx   # 11 planted errors, each must make the checks fail
    python3 test/compare_printed.py arith                   # arithmetic on the printed counts only
    python3 code/run_all.py inputs out_run                  # needs the authors' export in inputs/
    python3 test/compare_printed.py match out_run           # the census match rule, for a holder of the answers

Every open choice is a switch in `improved/code/settings.json`; `improved/out/choices.tsv` gives the place in the paper of each.
