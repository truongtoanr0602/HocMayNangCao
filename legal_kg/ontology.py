"""Structural legal ontology with named inference rules (legal-onto-v1).

The ontology formalises the KG that already exists: document roles, legal units, part-of and
citation relations. On top of it sit named rules: each traversal step of the ontology reasoner
(``onto_reasoner``) is licensed by exactly one rule, which supplies a weight and a Vietnamese
conclusion sentence. Document roles live here, not in the corpus manifest, so the snapshot hash,
cached vectors and Neo4j snapshots are unaffected.

    python -m legal_kg.ontology --export output/kg/ontology/legal_kg.ttl   # open in Protégé
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

ONTOLOGY_VERSION = "legal-onto-v1"
NAMESPACE = "urn:hocmaynangcao:legal-onto#"

LAW_ROLES = ("BoLuat", "Luat")
ROLE_LABELS = {
    "BoLuat": "Bộ luật",
    "Luat": "Luật",
    "NghiDinhQuyDinhChiTiet": "Nghị định quy định chi tiết, hướng dẫn",
    "ThongTuHuongDan": "Thông tư hướng dẫn",
    "NghiDinhXuPhat": "Nghị định xử phạt vi phạm hành chính",
}
DOCUMENT_ROLES = {
    "doc-01": "BoLuat",                  # Bộ luật Lao động 2019
    "doc-02": "NghiDinhQuyDinhChiTiet",  # NĐ 145/2020
    "doc-03": "ThongTuHuongDan",         # TT 10/2020
    "doc-04": "NghiDinhQuyDinhChiTiet",  # NĐ 293/2025 (lương tối thiểu)
    "doc-05": "Luat",                    # Luật BHXH 2024
    "doc-06": "NghiDinhQuyDinhChiTiet",  # NĐ 158/2025
    "doc-07": "NghiDinhQuyDinhChiTiet",  # NĐ 135/2020
    "doc-08": "NghiDinhXuPhat",          # NĐ 12/2022
}
UNIT_CLASSES = {"Article": "Điều", "Clause": "Khoản", "Point": "Điểm", "Appendix": "Phụ lục", "Table": "Bảng"}
PROPERTIES = {
    # name: (label, domain, range, transitive)
    "partOf": ("thuộc về", "LegalUnit", "LegalUnit", True),
    "refersTo": ("viện dẫn", "LegalUnit", "LegalUnit", False),
    "guides": ("hướng dẫn", "LegalUnit", "LegalUnit", False),
    "details": ("quy định chi tiết", "LegalUnit", "LegalUnit", False),
    "sanctions": ("quy định chế tài cho", "LegalUnit", "LegalUnit", False),
    "issuedIn": ("thuộc văn bản", "LegalUnit", "LegalDocument", False),
}

# Step kinds produced by the reasoner's neighbourhood (KG relations plus two derived ones).
PARENT, INHERITED, TITLE_MATCH = "PARENT_ARTICLE", "INHERITED_GUIDANCE", "TITLE_MATCH"
VERBS = {"GUIDES": "hướng dẫn", "DETAILS": "quy định chi tiết"}


@dataclass(frozen=True)
class Rule:
    id: str
    name: str
    description: str
    weight: float
    template: str
    reverse: bool = False   # a "backwards" step; two in a row are not chained
    terminal: bool = False  # nothing is expanded from a node reached by this rule


RULES = {r.id: r for r in (
    Rule("R1", "Thuộc về", "Khoản/Điểm thuộc Điều (partOf, bắc cầu): đọc kèm toàn Điều.", 1.0,
         "{cur} là một phần của {new}; đọc kèm toàn Điều."),
    Rule("R2", "Được hướng dẫn", "Văn bản dưới luật hướng dẫn hoặc quy định chi tiết quy định đang xét "
         "(GUIDES/DETAILS, chiều vào).", 1.0, "{new} {verb} {cur}."),
    Rule("R2b", "Hướng dẫn", "Quy định đang xét hướng dẫn hoặc quy định chi tiết một quy định khác "
         "(GUIDES/DETAILS, chiều ra).", 1.0, "{cur} {verb} {new}."),
    Rule("R2c", "Kế thừa hướng dẫn", "Văn bản hướng dẫn Điều cha thì cũng áp dụng cho Khoản/Điểm của Điều đó.",
         1.0, "{new} {verb} {article}, nên áp dụng cho {cur}."),
    Rule("R3", "Viện dẫn", "Quy định đang xét viện dẫn quy định khác (REFERS_TO, chiều ra): cần đọc kèm.", 0.9,
         "{cur} viện dẫn {new}; cần đọc kèm."),
    Rule("R4", "Được viện dẫn", "Quy định khác viện dẫn quy định đang xét (REFERS_TO, chiều vào), trừ "
         "nghị định xử phạt.", 0.7, "{new} viện dẫn {cur}.", reverse=True),
    Rule("R5", "Chế tài", "Điều của nghị định xử phạt viện dẫn quy định của luật: vi phạm quy định đó bị "
         "xử phạt theo điều này.", 0.9, "Vi phạm {cur} bị xử phạt theo {new}."),
    Rule("R6", "Chế tài (khớp tên)", "Hành vi vi phạm trong nghị định xử phạt chứa nguyên cụm tên Điều luật "
         "(cạnh suy ra, đã được duyệt mẫu); Khoản/Điểm kế thừa từ Điều cha.", 0.7,
         "Hành vi “{phrase}” trong {new} liên quan tới {article} (nơi có {cur}).", terminal=True),
)}


def document_of(node: str) -> str:
    return node.split("/", 1)[0]


def role_of(node: str) -> str | None:
    return DOCUMENT_ROLES.get(document_of(node))


def classify(kind: str, direction: str, current: str, new: str) -> str | None:
    """The rule that licenses a step from ``current`` to ``new``, or None when no rule applies.

    ``direction`` follows KHopNeighbourhood: ``out`` = current → new in the KG, ``in`` = new → current.
    """
    if kind == PARENT:
        return "R1"
    if kind == INHERITED:
        return "R2c"
    if kind == TITLE_MATCH:
        return "R6"
    if kind in VERBS:
        return "R2" if direction == "in" else "R2b"
    if kind == "REFERS_TO":
        if direction == "out":
            return "R3"
        if role_of(new) == "NghiDinhXuPhat" and role_of(current) in LAW_ROLES:
            return "R5"
        return "R4"
    return None


def conclusion(rule: str, *, cur: str, new: str, kind: str = "", article: str = "", phrase: str = "") -> str:
    """Fill the rule's Vietnamese sentence; arguments are display addresses, not node IDs."""
    text = RULES[rule].template.format(cur=cur, new=new, verb=VERBS.get(kind, "hướng dẫn"),
                                       article=article or cur, phrase=phrase)
    if rule == "R6" and (not article or article == cur):  # the matched Article itself: no "(nơi có …)"
        text = text.replace(f" (nơi có {cur})", "")
    return text


def _literal(text: str) -> str:
    escaped = text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{escaped}"@vi'


def to_turtle(documents) -> str:
    """TBox, the named rules (as annotated individuals) and the corpus documents with their roles."""
    lines = [f"@prefix : <{NAMESPACE}> .", "@prefix owl: <http://www.w3.org/2002/07/owl#> .",
             "@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .",
             "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
             "@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .", "",
             f"<{NAMESPACE.rstrip('#')}> a owl:Ontology ;",
             f'    owl:versionInfo "{ONTOLOGY_VERSION}" ;',
             f"    rdfs:label {_literal('Ontology cấu trúc văn bản pháp luật lao động và BHXH')} .", "",
             f":LegalDocument a owl:Class ; rdfs:label {_literal('Văn bản')} .",
             f":LegalUnit a owl:Class ; rdfs:label {_literal('Đơn vị pháp lý')} .",
             f":InferenceRule a owl:Class ; rdfs:label {_literal('Luật suy diễn')} ."]
    lines += [f":{role} a owl:Class ; rdfs:subClassOf :LegalDocument ; rdfs:label {_literal(label)} ."
              for role, label in ROLE_LABELS.items()]
    lines += [f":{cls} a owl:Class ; rdfs:subClassOf :LegalUnit ; rdfs:label {_literal(label)} ."
              for cls, label in UNIT_CLASSES.items()]
    lines.append("")
    for name, (label, domain, range_, transitive) in PROPERTIES.items():
        kinds = "owl:ObjectProperty, owl:TransitiveProperty" if transitive else "owl:ObjectProperty"
        lines.append(f":{name} a {kinds} ; rdfs:label {_literal(label)} ; rdfs:domain :{domain} ; "
                     f"rdfs:range :{range_} .")
    lines += ["", ":ruleName a owl:AnnotationProperty .", ":ruleWeight a owl:AnnotationProperty .",
              ":conclusionTemplate a owl:AnnotationProperty .", ":reverseStep a owl:AnnotationProperty .",
              ":terminalStep a owl:AnnotationProperty .", ":documentNumber a owl:AnnotationProperty .", ""]
    for rule in RULES.values():
        lines.append(f":{rule.id} a owl:NamedIndividual, :InferenceRule ;")
        lines.append(f"    :ruleName {_literal(rule.name)} ;")
        lines.append(f"    rdfs:comment {_literal(rule.description)} ;")
        lines.append(f'    :ruleWeight "{rule.weight}"^^xsd:decimal ;')
        lines.append(f'    :reverseStep "{str(rule.reverse).lower()}"^^xsd:boolean ;')
        lines.append(f'    :terminalStep "{str(rule.terminal).lower()}"^^xsd:boolean ;')
        lines.append(f"    :conclusionTemplate {_literal(rule.template)} .")
    lines.append("")
    for spec in documents:
        name = spec.document_id.replace("-", "_")
        lines.append(f":{name} a owl:NamedIndividual, :{DOCUMENT_ROLES[spec.document_id]} ;")
        lines.append(f"    rdfs:label {_literal(spec.title)} ;")
        lines.append(f"    :documentNumber {_literal(spec.document_number)} .")
    return "\n".join(lines) + "\n"


def export_turtle(path: Path) -> Path:
    from legal_preprocessing.manifest import DOCUMENTS
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(to_turtle(DOCUMENTS).encode("utf-8"))
    temporary.replace(path)
    return path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--export", type=Path, default=Path("output/kg/ontology/legal_kg.ttl"))
    args = parser.parse_args(argv)
    print(export_turtle(args.export))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
