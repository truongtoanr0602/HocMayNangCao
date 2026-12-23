"""Rebuild all five offline stages. Never request Gemini credentials or issue API calls."""
import os
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "4")

from . import calibrate, graph, pilot, review, security, verify
from legal_kg.qa_index import Index, Settings


def main():
    graph.run()
    calibrate.run()
    pilot.run(real=False)
    security.run()
    index = Index.load(Settings.load())
    review.build(index,review.tasks(index))
    verify.verify()


if __name__=="__main__":
    main()
