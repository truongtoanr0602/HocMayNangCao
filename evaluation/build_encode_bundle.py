"""Pack what the dev/pool encode run on Colab (E1, colab_encode.ipynb) needs into colab_bundle.zip.

Contents: the legal_kg package, the dev/test question files and the v1/v2 node texts. No vectors:
the notebook encodes every model in one GPU environment. Before packing, the node texts must
belong to the current graph and the question files must match evaluation/summary.json, so a
stale or half-rebuilt question set never reaches Colab.
"""
import argparse
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from legal_kg.models import fingerprint  # noqa: E402

QUESTIONS = {'dev': Path('evaluation/dev.jsonl'), 'test': Path('evaluation/test.jsonl')}
CORPORA = (Path('output/kg/embedding_text/node_texts.jsonl'), Path('output/kg/embedding_text_v2/node_texts.jsonl'))
GRAPH = Path('output/kg/structural_graph.json')
SUMMARY = Path('evaluation/summary.json')


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(s) for s in path.read_text(encoding='utf-8').splitlines() if s.strip()]


def check_inputs(root: Path) -> dict:
    """Question counts and hashes after checking snapshots and summary.json; raises SystemExit on mismatch."""
    graph = json.loads((root / GRAPH).read_text(encoding='utf-8'))
    for corpus in CORPORA:
        snapshots = {(r['snapshot_id'], r['graph_hash']) for r in read_jsonl(root / corpus)}
        if snapshots != {(graph['source_hash'], graph['graph_hash'])}:
            raise SystemExit(f'{corpus} does not belong to {GRAPH}; rebuild the embedding text')
    summary = json.loads((root / SUMMARY).read_text(encoding='utf-8'))
    info = {}
    for split, path in QUESTIONS.items():
        questions = read_jsonl(root / path)
        digest = fingerprint(questions)
        if digest != summary[f'{split}_question_hash']:
            raise SystemExit(f'{path} does not match {SUMMARY}; run python evaluation/build_questions.py')
        info[split] = {'questions': len(questions), 'hash': digest}
    return info


def bundle_files(root: Path) -> list[Path]:
    files = sorted(p.relative_to(root) for p in (root / 'legal_kg').glob('*.py'))
    return files + list(QUESTIONS.values()) + list(CORPORA)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--output', type=Path, default=ROOT / 'colab_bundle.zip')
    args = parser.parse_args(argv)
    info = check_inputs(ROOT)
    temporary = args.output.with_suffix('.tmp')
    with zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in bundle_files(ROOT):
            archive.write(ROOT / path, path.as_posix())
    temporary.replace(args.output)
    print(json.dumps(info, indent=2))
    print(f'{args.output} ({args.output.stat().st_size / 2**20:.1f} MB)')


if __name__ == '__main__':
    main()
