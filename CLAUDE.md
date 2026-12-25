# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Hybrid KG–RAG assistant for Vietnamese labour law. `legal_preprocessing` converts DOCX to
structured JSONL chunks. `legal_kg` builds a structural graph, supports optional Neo4j loading
and retrieves evidence with node embeddings and KG edges. Extraction is deterministic.
The optional Gemini answer layer checks evidence, citations and privacy. Reviewers confirm
pooling suggestions and questions from `evaluation/seeds_draft.py` before they enter the benchmark.
READMEs, specs and plans are written in Vietnamese. Legal hierarchy terms: Phần (part), Chương (chapter),
Mục (section), Điều (article), Khoản (clause), Điểm (point), Phụ lục (appendix).

## Commands

Run everything from the repo root (CLI default paths are relative to it). The dev shell is Windows PowerShell.

```powershell
python -m pip install -r requirements.txt            # core: python-docx, pytest, neo4j
python -m pip install -r requirements-embedding.txt  # optional: torch, sentence-transformers

python -m pytest -q                                   # full suite, no Neo4j/Docker needed
python -m pytest tests/test_chunk.py -q               # one file
python -m pytest tests/test_chunk.py -k "limit" -q    # one test by name

# Pipeline, in order
python -m legal_preprocessing.cli --output output/preprocessed --max-chars 6000
python -m legal_kg.cli build                          # -> output/kg/structural_graph.json
python -m legal_kg.cli inspect --chunk-id 00e7045e70338c40ac64
python -m legal_kg.cli search --title "BLLĐ 2019"
python -m legal_kg.embedding_text                     # -> output/kg/embedding_text/node_texts.jsonl
python -m legal_kg.embedding_benchmark --model e5-small   # e5-base, bge-m3, vn-embedding, minilm; dev only
python -m legal_kg.retrieval_eval                     # rescore saved runs -> comparison.md (bootstrap CI, thresholds)
python -m legal_kg.ask "câu hỏi" --expect "Điều 113 Bộ luật Lao động 2019" --model e5-base vn-embedding --html output/kg/ask/query.html --open  # try any question; --html shows it on the KG tree, --cypher for Neo4j Browser (exploration, not evaluation); default model/pipeline come from evaluation/frozen_config.json (vn-embedding, p1)
python -m legal_kg.relabel_runs --old <old dev.jsonl>  # after a label-only change: rehash dev runs, recompute metrics
python -m legal_kg.kg_expansion --run output/kg/embedding_benchmark/e5-small   # P1-budget and one-hop P2
python -m legal_kg.ask --pipeline p2 --dev-id q135
python -m streamlit run app.py                       # chat demo (requirements-ui.txt); engine in legal_kg/chat.py
python -m evaluation.study.p2_compare                # offline comparison on DEV
python evaluation/build_questions.py                  # regenerates evaluation/*.jsonl from SEEDS + confirmed drafts (+ pooling review)
# Full evaluation protocol (pooling, freeze, single test run): evaluation/README.md

# Neo4j (legal_kg.cli reads NEO4J_* from .env in the repo root; a value already set in the shell wins)
powershell -NoProfile -File scripts/start-neo4j.ps1 -OpenBrowser   # local Windows install
docker compose up -d neo4j                                          # or Docker (separate database)
python -m legal_kg.cli load
python -m legal_kg.cli lookup --snapshot <source_hash> --chunk-id <id>
python -m legal_kg.cli search-db --snapshot <source_hash> --title "BLLĐ 2019"
python -m legal_kg.cli load-embeddings --run output/kg/embedding_benchmark/<model>   # vectors + cosine index
python -m legal_kg.cli check-ann --run output/kg/embedding_benchmark/<model>         # ANN vs offline top-10

# Real-Neo4j integration test, opt-in
$env:LEGAL_KG_INTEGRATION = '1'; python -m pytest tests/test_kg_integration.py -q
```

## Architecture

**Data flow:** `data/01..08_*.docx` → `legal_preprocessing` → `output/preprocessed/legal_chunks.jsonl`
(+ `by_document/`, `intermediate/*.blocks.json`, `qa_report.*`) → `legal_kg build` →
`output/kg/structural_graph.json` → (optional) Neo4j / embedding text → embedding benchmark.
`output/` is committed, and tests read it: `tests/test_real_output.py` checks the real JSONL. When you change
chunking or metadata, regenerate the output and then rerun `legal_kg.cli build`.

**Preprocessing** (`pipeline.run_pipeline`): `extract` (python-docx blocks; a block is a paragraph or a table
row with cells joined by ` | `) → `clean` → `parse` (builds the Điều/Khoản/Điểm/Phụ lục unit tree) →
`chunk` → `qa.validate_chunks`. The run raises an error and writes no merged output when global QA fails.
- The corpus is fixed to exactly 8 documents in `legal_preprocessing/manifest.py` (`DOCUMENTS`). Document IDs
  `doc-01..08`, titles and `short_title` aliases live there. `data/tuychon` and the PDFs are never used.
  Only `.docx` files are read, and there is no OCR.
- Chunking always splits at the smallest structural level (an article with no clauses stays one chunk,
  a clause with no points stays one chunk, and each point gets its own chunk). The parent's lead-in text
  goes with each child. Only after this structural split does the `--max-chars` limit (6000) apply:
  over-long units are split further and every piece keeps the same legal path. Two sibling units are never
  merged into one chunk.
- Appendices and tables become separate branches/chunks. Tables keep empty columns and merged-cell origins.
- Every chunk carries `structure_path` (a list of `{type, number, title}`, which `legal_kg` consumes directly)
  and `source_spans`, which are Python char offsets into the *cleaned* block text. `page_start`/`page_end`
  are always `null` because DOCX has no stable pagination.

**KG** (`legal_kg`):
- `build.build_graph` turns rows into `GraphPayload` (`models.py`). Node IDs are full paths such as
  `doc-01/chapter-VII/section-2/article-111/clause-1/point-a`. Chunk IDs come from the JSONL.
  Structural edges: `CONTAINS` and `HAS_CHUNK`.
- `references.resolve_references` adds `REFERS_TO`/`GUIDES`/`DETAILS` edges between units, and rolls them up
  between `LegalDocument` nodes. It runs only after the whole corpus is built. Every edge needs
  `evidence_json` entries whose `quote` appears verbatim in the source chunk. Unresolved targets become
  warnings, never placeholder nodes. Version matching is strict: a citation of the 2014 social-insurance law
  must not link to the 2024 law. Rows can also carry explicit `references` metadata for patterns the rules
  miss.
- Snapshots: `source_hash` is computed from the schema version (`SCHEMA_VERSION = "legal-kg-v2"`; the
  `structural-kg-v1` artifacts can still be read), the reference-rule version and the source rows.
  Neo4j keys every node on `(snapshot_id, id)`. Snapshots coexist and are never auto-deleted, so every
  query must filter by `snapshot_id`. `repository.py` validates labels and relationship types against an
  allowlist, then loads the whole graph in a single transaction. In Neo4j only, a Clause whose title repeats its
  Points' text gets `title` = its own lead-in and `full_text` = the original (`own_text_titles`); the graph JSON
  keeps the full title because embedding text and `graph_hash` depend on it.
- `titles.TitleIndex` does exact lookup on normalized (accent- and case-insensitive) title, alias or document
  number.
- `embedding_text.py` rebuilds full per-node body text from the cleaned blocks and spans (`--article-mode v2`
  embeds only heading + lead-in for Articles that have Clauses). `embedding_benchmark.py` embeds that text with
  token windows and weighted-mean pooling (one vector per node), caches vectors per model and writes a *run*:
  `predictions.json` (ranked `top_nodes` per question) + `results.json`. Every pipeline writes this run format,
  and `retrieval_eval.py` is the single scorer (metrics, paired bootstrap CI, abstention threshold).
  `kg_expansion.py` keeps the one-hop baseline. The P2 CLI uses `ontology.py` and
  `onto_reasoner.py` for fixed-depth inference from five seeds (default two hops).
  `--p2-one-hop` selects the prior mapped baseline. R6 relies on the preserved review sample.
  The TTL export describes the rules executed in Python.
  `qa_retrieval.py` uses Text v1 for P1 and folds packed sources repeated verbatim in
  another one (`context_builder.fold`; ranking unchanged). P2 uses Text v2, prunes weak branches and resolves
  IDs to full Text v1 evidence with `p2_context.py`. `router.py` resolves explicit addresses for
  `--expect`. `qa_answer.py` handles optional Gemini generation and verification.
- Test split discipline: the benchmark and scorer refuse `evaluation/test.jsonl` unless
  `evaluation/frozen_config.json` (written by `evaluation/freeze_config.py` after dev decisions) matches its hash;
  question-file hashes are checked everywhere, so editing questions invalidates old runs.
  Benchmark `.npy`/`.npz` files are gitignored. `BAAI/bge-m3` is the one model loaded from `pytorch_model.bin`
  (weights_only); all others must have safetensors.

Historical experiments are kept separately under `output/kg/archives/` on this machine.
`--allow-legacy-metadata` exists only for loading old snapshots.

## Conventions

- Writes are atomic: write a `.tmp` file, then replace the target.
- `.gitattributes` forces LF line endings on `.py/.md/.json/.jsonl/.yaml`.
- Embeddings and any retrieval must use the same chunk set and `source_hash` snapshot as the graph.
- On Python 3.15, `pyyaml` (a transformers dependency) has no wheel; install it first with
  `PYYAML_FORCE_LIBYAML=0 python -m pip install pyyaml`, then `requirements-embedding.txt`.

## Agent skills

### Issue tracker

Issues live in GitHub Issues on truongtoanr0602/HocMayNangCao, via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role vocabulary (needs-triage, needs-info, ready-for-agent, ready-for-human, wontfix). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: root `GLOSSARY.md` + `docs/adr/` (created lazily). See `docs/agents/domain.md`.
