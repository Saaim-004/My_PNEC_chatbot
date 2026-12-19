# Retrieval checks for the supplied PNEC dataset

## Compatibility

The conversion compared each original field against the output. All 599 records retain their original ID, category, question, answer, source URL field and source note. All 849 normalised question and alias keys are distinct. Both lexical and hybrid search returned the designated record for every stored wording in an offline run. The original Naive Bayes training script also loaded the CSV successfully. The 36 automated tests cover the import, dialogue, app interface, local rewriting safeguards and form reader.

Exact matches test the lookup path. They do not establish that an answer is accurate or that every new phrasing will work.

## Questions outside the index

The development and challenge sets guided improvements to the aliases. The audit set was written afterwards and kept separate from the tuning. These are small, manually selected tests. None of the test questions are exact normalised matches to indexed questions or aliases. Multiple IDs are accepted where specified by a vertical bar in the TSV. The first accepted ID provides the reference category for the classification metric.

| Set | Mode | Correct answers | Expected ID in top 3 | Unsupported requests declined |
|---|---|---:|---:|---:|
| Development | TF-IDF | 15/31 | 21/31 | 0/11 |
| Development | Lexical | 28/31 | 31/31 | 11/11 |
| Development | Hybrid | 31/31 | 31/31 | 11/11 |
| Challenge | TF-IDF | 7/17 | 10/17 | 0/9 |
| Challenge | Lexical | 15/17 | 16/17 | 8/9 |
| Challenge | Hybrid | 17/17 | 17/17 | 9/9 |
| Separate audit | TF-IDF | 9/20 | 13/20 | 1/8 |
| Separate audit | Lexical | 9/20 | 17/20 | 8/8 |
| Separate audit | Hybrid | 14/20 | 18/20 | 8/8 |

The separate audit exposed weaknesses. The hybrid model returned a list of programming languages instead of the more specific teaching answer. It confused the total merit formula with one component and returned the borrowing rule for project reports when asked for the collection size. It declined three covered questions about ICS, paying in parts and hostel internet. Inspect the JSON files for each prompt, expected IDs, actual ID and timings. A dash records an abstention or clarification.

## Reproduce the checks

Run these commands in the project directory after installing the full requirements. CPU timings vary by host.

```bash
python train_model.py
python -m unittest discover -s tests -v
python evaluate.py --cases data/evaluation.tsv
python evaluate.py --cases data/challenge.tsv
python evaluate.py --cases data/audit.tsv
```

The form tests use synthetic blank forms. No API key, external model server or live campus connection was used. The app was tested with Streamlit's Python testing interface on Linux.
