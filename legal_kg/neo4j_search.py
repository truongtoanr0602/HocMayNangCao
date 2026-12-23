"""Read-only ANN adapter. The ontology and full text stay on the validated snapshot."""
import os
from types import SimpleNamespace

from .cli import _connect, load_neo4j_env
from .repository import embedding_property, vector_search


def connect(stack):
    load_neo4j_env()
    args = SimpleNamespace(uri=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
                           user=os.getenv("NEO4J_USER", "neo4j"))
    try:
        driver = stack.enter_context(_connect(args))
    except Exception as exc:
        raise ValueError(f"Không kết nối được Neo4j ({type(exc).__name__}). Kiểm tra cấu hình NEO4J_*.") from None
    return driver, os.getenv("NEO4J_DATABASE", "neo4j")


def ranking(driver, database, manifest, model, key=None):
    cfg = manifest["config"]
    version = cfg["embedding_version"]
    keys = [key] if key else ([model + "-v2", model] if version == "node-text-v2" else [model])
    expected = f"{cfg['model_id']}@{cfg['revision']};{version};dim={manifest['dimension']}"
    snapshot = cfg["snapshot_id"]
    properties = {name: embedding_property(name) + "_info" for name in keys}

    def search(query, limit):
        try:
            with driver.session(database=database) as session:
                row = session.run(
                    "MATCH (s:KGSnapshot {id:$id,state:'ready',graph_hash:$hash}) "
                    "RETURN [p IN $properties | s[p]] AS versions",
                    id=snapshot, hash=cfg["graph_hash"], properties=list(properties.values())).single()
            if row is None or expected not in row["versions"]:
                raise ValueError(f"Neo4j thiếu chỉ mục tương thích với {model} {version} và đồ thị hiện tại.")
            selected = keys[row["versions"].index(expected)]
            hits = vector_search(driver, snapshot, selected, query, k=limit, database=database)
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(f"Truy vấn vector Neo4j thất bại ({type(exc).__name__}).") from None
        return [(h["id"], 2 * float(h["score"]) - 1) for h in hits]

    return search
