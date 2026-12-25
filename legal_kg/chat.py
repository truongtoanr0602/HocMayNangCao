"""In-process question answering for the Streamlit demo. One index and one encoder for P1 and P2."""
from dataclasses import dataclass, replace
from pathlib import Path

from .answer_formatter import stopped
from .context_builder import omit_signatures
from .qa_answer import generate
from .qa_index import PIPELINES, Index, Settings
from .qa_retrieval import retrieve
from .query_view import KGTree, rule_explanations
from .security_guard import prepare

UNAVAILABLE = "SERVICE_UNAVAILABLE"


@dataclass(frozen=True)
class Turn:
    """One pipeline's published answer, or only its sources when Gemini is off or unavailable."""
    pipeline: str
    sources: tuple = ()
    answer: dict | None = None
    notice: str = ""


def _sources(result, tree, answer):
    routes = rule_explanations(result, tree)
    cited = {s["id"] for s in answer["sources"]} if answer else set()
    quotes = {}
    for claim in answer["claims"] if answer else ():
        for key, quote in zip(claim.get("quote_evidence_ids", ()), claim.get("quotes", ())):
            quotes.setdefault(key, []).append(quote)
    return tuple({"id": s["id"], "address": tree.address(s["node_id"]),
                  "title": tree.title(s["node_id"]) or tree.title(tree.article(s["node_id"]) or s["node_id"]),
                  "lead": s["lead"], "body": s["body"], "cited": s["id"] in cited,
                  "quotes": tuple(quotes.get(s["id"], ())), "routes": tuple(routes.get(s["node_id"], ()))}
                 for s in result["context"]["items"])


class Engine:
    def __init__(self, index, encoder, settings):
        self.index, self.encoder, self.settings = index, encoder, settings
        self.tree = KGTree(index.graph)

    @classmethod
    def load(cls):
        from .ask import Retriever
        settings = Settings.load()
        index = Index.load(settings)
        encoder = Retriever(settings.model, Path("output/kg/embedding_benchmark"), "cpu")
        if encoder.snapshot != index.snapshot:
            raise ValueError("Mô hình và chỉ mục không cùng phiên bản dữ liệu.")
        return cls(index, encoder, settings)

    def ask(self, question, pipelines=("p2",), client=None):
        """Yield one Turn per pipeline. Preparation and encoding are shared, so both see the same input."""
        notice = ""
        prepared = prepare(question, client)
        if prepared.guard.stopped:
            answer = stopped(prepared.guard.action, prepared.guard.category)
            if answer["status_code"] != UNAVAILABLE:
                yield Turn("", answer=answer)
                return
            # Gemini is down. The local filter still applies before showing any provision.
            notice, client = answer["text"], None
            prepared = prepare(question)
            if prepared.guard.stopped:
                yield Turn("", answer=stopped(prepared.guard.action, prepared.guard.category))
                return
        clean = prepared.guard.question
        vector = self.encoder.encode(clean)
        for name in pipelines:
            result = retrieve(self.index, clean, vector, replace(self.settings, variant=PIPELINES[name]),
                              issues=prepared.issues, trace=False, local_scores=client is None)
            omit_signatures(result["context"])
            answer, warning = None, notice
            if client is not None:
                client.calls.clear()
                answer = generate(result, client, prepared=prepared)
                if answer["status_code"] == UNAVAILABLE:
                    answer, warning = None, answer["text"]
                elif answer["status"] in ("blocked", "out_of_scope"):
                    yield Turn(name, answer=answer)
                    continue
            yield Turn(name, _sources(result, self.tree, answer), answer, warning)
