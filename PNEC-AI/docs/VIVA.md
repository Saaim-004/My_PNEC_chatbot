# PNEC AI · Viva and implementation guide

## A 30-second explanation

A student asks a question. The assistant searches local PNEC records using both the words and their meaning. A second model compares the best few records against the question. If the evidence supports the request, the assistant shows the answer and its source. Otherwise it asks for clarification or declines. A separate OCR pipeline reads printed forms. Both paths can run without an API key.

## Trace one example

Try `Librrary timngs?`, then `What's its number?`. Enable **Show ranking**.

1. `Assistant.ask` checks length, greetings and multiple questions. `Spelling.correct` looks for an unambiguous one-edit repair. It uses the vocabulary from the dataset and the alias dictionary.
2. `resolve_follow_up` looks back at recent turns. The second question inherits the previous topic, library. An explicit new topic takes precedence. Assistant prose never becomes evidence.
3. `canonical` uses a phrase trie. The two words “phone number” become one concept. “Email address” is an email request, while “address” on its own can be a location request.
4. `terms` removes filler words and applies the English Snowball stemmer. “Studies” and “studying” share a stem. The semantic encoder still sees corrected text with its normal word order.
5. `SearchIndex.rank` obtains lexical, semantic and category signals. It combines the best alias scores per record before choosing the shortlist. The category model adds a small preference. A mistaken category can still be outweighed by better evidence.
6. The cross-encoder reads the query and each shortlisted question and answer together. `supported` checks the selected record for the detail requested. An email, fine, deadline or phone request needs corresponding evidence.
7. The default response comes from the matching row. Related prompts and source links are taken from that row's metadata. Only an explicitly enabled local model can propose wording changes.

## What the project trains

| Component | Where learning happens | Purpose |
|---|---|---|
| Word and character TF-IDF | Vocabulary and IDF fitted to local questions and aliases | Word stems and phrases capture topic. Character fragments help with misspellings. |
| Logistic regression | Trained on the local category labels with class balancing | Learns which categories tend to fit each query. |
| BM25 | Corpus statistics computed when the index is built | Rewards rare terms and reduces the effect of repetition and document length. |
| MiniLM sentence encoder | Pretrained, bundled, frozen | Compares the meaning of a query with 384-dimensional vectors for the stored questions. |
| MS MARCO cross-encoder | Pretrained, bundled, frozen | Scores query and evidence jointly for the shortlist. |
| OCR | Pretrained detector, orientation classifier and recogniser supplied with RapidOCR | Locates printed text and transcribes it. A local glossary explains supported field labels. |

## Data structures and cost

Let `N` be the number of answer rows, `V` the number of question variants, `D` the embedding dimension, `Q` the number of tokens, `L` the longest synonym phrase and `K` the shortlist size. The app normally uses `D = 384` and up to eight records for reranking.

| Structure | Why it is here | Cost or trade-off |
|---|---|---|
| Hash map and set | Match normalised questions, track row IDs, detect duplicates and map topics to rows | Average O(1) key lookup after hashing. It prioritises exact matches. Diagnostic ranking still runs. |
| Phrase trie | Match the longest synonym at token boundaries | O(Q × L) worst case. “NET” does not accidentally match “internet”. |
| Length buckets and edit distance | Compare unknown words only with likely spellings | One edit or adjacent swap, same initial character, one unique candidate. Work scales with the selected buckets. |
| Inverted index | Store a posting list of document IDs and BM25 weights per term | Posting traversal scales with the sum of matching list lengths. The score buffer still needs O(V) initialisation for question variants. |
| Sparse matrices | Store word and character features with many zero entries | Space scales with non-zero features. Scoring also produces a vector of length V. |
| Dense matrix | Store normalised sentence vectors | Exact dot-product scan costs O(V × D) per query. A small FAQ fits in memory. |
| Bounded heap | Select the strongest candidates without a complete sort | O(N log K) selection and O(K) heap space when K is small. The model scores only those K pairs. |
| Deque, bounded session history and LRU caches | Remember context separately per chat and reuse the models and index | The CLI deque appends in O(1). Streamlit keeps up to 20 messages. Index caching uses the dataset path and modification time. |

**Key point for the examiner.** The full query is not constant time. The inverted index saves lexical work, but matrix operations, per-record feature checks and the neural forward passes still cost time. More records increase memory usage and latency. Measure before adding approximate nearest-neighbour search.

## How ranking works

`pnec/search.py` normalises BM25 for the query and combines it with two cosine scores. The lexical weights are 0.42 for BM25, 0.34 for words and 0.24 for characters. Additional signals include token coverage, the classifier prior, topic agreement, requested details, a smaller answer-text BM25 score and, when available, dense cosine similarity. Action mismatches can reduce the score.

The hybrid final score gives 79% weight to the first-stage score and 21% to a compressed cross-encoder logit. A matching stored question or alias has priority. The weights and rejection thresholds are engineering choices tuned during development. The displayed score orders candidates. It cannot be read as a probability that an answer is true.

## How image processing works

`decode` limits compressed size and decoded pixel count, validates format and corrects EXIF orientation. A grayscale image is checked for contrast and enlarged if small. The app estimates skew from near-horizontal lines using Canny edges and a probabilistic Hough transform. Local histogram equalisation (CLAHE) improves faint text. Weak scans get an additional adaptive-threshold pass.

RapidOCR detects and recognises text. `explain_lines` maps likely labels to the glossary in reading order. Fuzzy matches and low OCR scores are flagged. The app keeps extracted values out of the label explanations. A user can review the original OCR text separately. Handwriting, columns, cropped labels and non-English text can still be misread.

## Questions to practise

**Why use two neural models?** The first model precomputes reusable vectors for all variants. The second sees question and candidate evidence together, which costs more and can resolve close matches.

**Why use stemming as well as embeddings?** Stemming groups related word endings cheaply. Embeddings can connect different wording with similar meaning. Character features provide a third signal for typos.

**Why did you replace the strict category filter?** A wrong prediction previously hid the correct record completely. The new model ranks across categories using the category prediction as one input.

**Is the default system generative?** The default is retrieval-based question answering with cited answers. Enabling a local generator after retrieval adds a limited form of retrieval-augmented generation. It cannot create missing campus facts.

**How do you test it?** Measure whether the expected answer ID is returned, how often it appears in the first three results, and how often the bot abstains on unsupported requests. Review wrong answers separately from safe refusals. See [results](RESULTS.md).

**What should improve next?** Have classmates write new questions without seeing the dataset. Freeze the system before testing. Add real blank forms with permission, measure field-label precision and recall, then expand the weakest topics with better official sources.
