# Code written from the paper for the survey of Thomson, Pickard-Jones, Baines and Otermans (2024)

What this folder adds, how it was checked, and what it does not do: see [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

- `code/`: `run_all.py` (from a survey export to the shares and the t-test), `questionnaire.py` (reads the questionnaire), `settings.json`
  (every open choice).
- `test/`: `make_fake.py` (made-up exports; group sizes from Tables 1 and 2, answers drawn at random), `test_all.py`, `plant_errors.py`,
  `compare_printed.py` and `printed.tsv` (the printed values, used only by `compare_printed.py`).
- `out/`: checks on made-up files, planted errors, choices, arithmetic on printed values. Numbers from made-up files say nothing about the
  students surveyed.
- `inputs/SOURCES.tsv`: where the questionnaire and the answers come from. Place `Data_Sheet_1.docx` (and, for a holder of the answers,
  `survey_export.csv`) in `inputs/`; neither is in this repository.
