# Repo freeze checklist (Week 3 Day 5)

```
git checkout main
git pull
git merge origin/dev-vaibhav
python tools\check_repo_hygiene.py
python -m pytest tests -q
python tools\final_check.py
git tag week3-freeze
git push --tags
```
Tick: [ ] README conflict markers gone [ ] requirements.txt matches the results machine [ ] final_results.xlsx and .json committed [ ] every row of claims_register_tarun_rows.csv checked against the workbook [ ] E3 sheet question answered [ ] discrepancies 3, 4, 6 settled. After the tag, code and numbers do not change.
