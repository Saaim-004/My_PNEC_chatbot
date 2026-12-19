# PNEC AI • University information assistant

Find a cited answer, ask a follow-up, or read a printed form on your own computer. The default search and form reader work without Gemini, an API key, Ollama or a GPU. Install the Python packages once while online.

**Scope.** This student project covers Pakistan Navy Engineering College, NUST Karachi. It searches a curated collection and can decline unsupported questions. It has no access to live university systems, personal records or room allocations. The packaged models specialise in retrieval and ranking. There is no claim of GLM 5.3 equivalence.

## Use the included data

The project already contains the 599 questions in `data/pnec_dataset.csv`. Run the app once to build the index. No separate import, API key or training command is required. Replace the CSV in that location to use another version. In a browser-based development environment, open the terminal in the folder containing `app.py` and run the two commands below. Use the private preview for port 8501.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.headless true
```

## Start on Windows

1. Extract the whole ZIP to a writable folder. Keep `models`, `data`, `pnec` and `.streamlit` beside `app.py`.
2. Install 64-bit Python 3.12 if needed. Double-click `start_windows.bat`. It creates a project-only environment and installs dependencies on the first run.
3. Open the local address printed in the terminal if your browser does not open automatically. Leave the window running while using the app. Stop it with Ctrl+C.

If the launcher fails, open PowerShell in the extracted folder and run the following commands. No activation or PowerShell policy change is required.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

## Start on Linux or macOS

Use a 64-bit Python 3.12 environment and run the following commands inside the project folder.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

The tested environment was Linux x86-64 with Python 3.12. The Windows launcher and other operating systems have not been run here. The ONNX exports target AVX2 CPUs. If the neural runtime cannot load, a warning announces lexical mode. On an older CPU use the lightweight setup below.

## Demo in two minutes

1. In **Ask PNEC**, switch on **Show ranking**. Type `Librrary timngs?`. Inspect the corrected query, stems, category and three candidates.
2. Ask `What's its number?`. The answer should stay with the library. Ask `How can I contact the hostel?` to change topic.
3. Ask `Library ka number aur timings?`. The app handles both requests and deduplicates the shared source link. Answers are in English. Roman Urdu and Urdu support cover common campus phrases.
4. Ask `Can I borrow a laptop from the library?`. The book policy cannot verify a laptop loan, so the bot should decline.
5. In **Form reader**, upload a blank form with printed labels such as `Student Name`, `Father's Occupation` and `Date of Birth`. Select **Read this form**. Review uncertain labels and correct the extracted text if necessary.
6. In **Browse answers**, search by keyword or category to inspect the underlying sources.

## Terminal, training and tests

Use the virtual environment's Python for every command. In PowerShell replace `python` with `.\.venv\Scripts\python.exe`. On Linux and macOS use `.venv/bin/python`.

```bash
python main.py
python main.py --explain "Can I study Computer Science at PNEC?"
python main.py --json "How do I contact the hostel?"
python main.py --image blank-form.png
python train_model.py
python -m unittest discover -s tests -v
python evaluate.py
python evaluate.py --cases data/challenge.tsv
python evaluate.py --cases data/audit.tsv
```

The image command takes your own file path. Inside the interactive chat, `/clear` resets memory and `/exit` closes the session. The app automatically builds the index and fits the category classifier from the CSV. `train_model.py` reports what it built. It does not modify the bundled pretrained weights or create an executable pickle.

### Lightweight terminal setup

Use this option if you only need text search. Install `requirements-core.txt` in a clean virtual environment, then use `python main.py --lexical`. This keeps BM25, stemming, aliases, character and word TF-IDF, and the category classifier. It omits Streamlit, OCR and neural inference. Set `PNEC_LEXICAL_ONLY=1` to choose lexical mode with the full app installed.

## Where the data comes from

The active file contains **599 question and answer rows across 10 categories** from the supplied PNEC CSV. The 250 added phrasings bring the search index to 849 variants in 64 topics. All original IDs, questions, answers, categories, source URLs and notes are preserved. The 78 example rows in the previous distribution are excluded from this index. The application reads the original answer and may prepend a warning about conflicting entries.

The [source directory and review notes](docs/SOURCES.md) describe the 43 distinct links and 14 flagged rows. Some entries reflect student experience or older guidance. The references and campus policies have not been independently checked for this conversion. Check current fee schedules, eligibility rules and timetables with the appropriate office.

To test a different file, pass `python main.py --data my_data.csv` or point `PNEC_DATA` to it before starting the app. In PowerShell use `$env:PNEC_DATA = "C:\path\my_data.csv"`. The index cache is invalidated when the path or modification timestamp changes. Start a new chat after a content change.

| Column | How it is used |
|---|---|
| `question`, `answer`, `category` | Required non-empty values. UTF-8 with or without a BOM is accepted. Quote CSV cells containing commas or line breaks. |
| `id` | Stable unique ID for evaluation. A row-based ID is assigned when absent. |
| `source` | HTTP or HTTPS reference. The loader also accepts `source_url`, `source_link`, `source link`, `url` or `link`. |
| `topic` | A subject such as `library` or `hostel` that helps resolve follow-ups. |
| `aliases` | Alternate questions separated by a vertical bar. Keep each alias unique to one answer. |
| `source_url` | Original import field, including both links where provided. Keep it for traceability. |
| `source_2` | Separate second link for entries with two sources. |
| `source_note` | Original information about the basis and limitations of the answer. |
| `caution` | A visible warning about conflicting information. |
| `reviewed` | Date of an independent source check, if available. Left empty on import. |

Use trusted files. Duplicate questions with conflicting answers and incomplete records produce actionable errors. For a new CSV, create a matching tab-separated evaluation file with columns `expected` and `question`. Use a record ID for a covered question, `|` to separate acceptable alternatives, or `-` when the bot should abstain. Pass `--data my_data.csv --cases my_cases.tsv` to the evaluator.

## Optional local language model

Leave **Use local Ollama** off for the tested default. A separately installed local model may simplify the wording of an accepted answer. The example tag is `qwen3:1.7b`. Those weights are not included. There is no key to configure. If you already use Ollama, download the model once with `ollama pull qwen3:1.7b`, configure the server for local-only inference, and select that installed tag. Use `python main.py --model qwen3:1.7b` for the same option in the terminal.

The adapter calls the loopback endpoint at `127.0.0.1:11434`. It sends only the matched question fragment and evidence sentences. It rejects cloud-labelled tags and checks sentence alignment, numbers, acronyms, contacts and qualifications. A failed or unchanged rewrite returns the original. Checks cannot prove every paraphrase preserves meaning. Compare a generated reply with its original wording. The adapter's final validation used simulated responses. The optional server operates separately and has its own network settings. For a strictly offline demonstration, leave it off.

## Handling forms and privacy

The reader uses OCR models shipped in the pinned RapidOCR wheel. It corrects EXIF orientation, handles transparent backgrounds, limits size, deskews small tilts, increases local contrast and retries weak scans with adaptive thresholding. It matches **44 types of label** to a local glossary. It does not determine which fields are mandatory, interpret arbitrary instructions, verify identities, or reliably recognise handwriting and checked boxes.

Use a blank or redacted form. Images are processed on the computer hosting Streamlit. If hosted remotely, the upload travels to that server. The app does not write uploads to disk or send them to a language model. The optional text review and download may contain personal data. Clear the page when finished. Browser downloads persist until you remove them. Chat history is limited to ten exchanges in session memory. Clicking a reference opens an external site.

## Project guide

- [AI, DSA and viva notes](docs/VIVA.md) explains the implementation and complexity.
- [Tests and measurements](docs/RESULTS.md) compares the baseline, lexical and hybrid modes, including misses.
- [Model provenance](models/NOTICE.md) records upstream revisions, licences and verification hashes.
- [Tested Python packages](docs/tested-linux.txt) lists the main versions used in the Linux compatibility tests. Use `requirements.txt` for normal installation.

## Team

| Name | Roll number |
|---|---|
| Azmatullah | 546014 |
| Saim Iqbal | 573559 |
| Muhammad Umar | 545034 |

An academic prototype. Verify consequential decisions directly with PNEC or NUST.
