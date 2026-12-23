import pytest

from legal_kg.ontology import (DOCUMENT_ROLES, LAW_ROLES, ONTOLOGY_VERSION, RULES, classify, conclusion,
                               role_of, to_turtle)
from legal_preprocessing.manifest import DOCUMENTS

LAW, DECREE, SANCTION = "doc-01/article-98/clause-3", "doc-02/article-57", "doc-08/article-17/clause-2"


def test_every_corpus_document_has_exactly_one_known_role():
    assert set(DOCUMENT_ROLES) == {spec.document_id for spec in DOCUMENTS}
    assert role_of(LAW) == "BoLuat" and role_of("doc-05/article-1") == "Luat" and role_of(SANCTION) == "NghiDinhXuPhat"
    assert set(LAW_ROLES) <= set(DOCUMENT_ROLES.values())


@pytest.mark.parametrize("kind,direction,current,new,rule", [
    ("PARENT_ARTICLE", "up", LAW, "doc-01/article-98", "R1"),
    ("GUIDES", "in", LAW, DECREE, "R2"),
    ("DETAILS", "out", DECREE, LAW, "R2b"),
    ("INHERITED_GUIDANCE", "in", LAW, DECREE, "R2c"),
    ("REFERS_TO", "out", LAW, "doc-01/article-97", "R3"),
    ("REFERS_TO", "in", LAW, DECREE, "R4"),           # a guiding decree citing the law is not a sanction
    ("REFERS_TO", "in", LAW, SANCTION, "R5"),         # the sanction decree citing a law provision
    ("REFERS_TO", "in", DECREE, SANCTION, "R4"),      # R5 needs a law provision on the other side
    ("TITLE_MATCH", "in", "doc-01/article-98", SANCTION, "R6"),
    ("HAS_CHUNK", "out", LAW, "c1", None),
])
def test_each_step_is_licensed_by_one_rule(kind, direction, current, new, rule):
    assert classify(kind, direction, current, new) == rule


def test_rules_carry_weights_constraints_and_vietnamese_conclusions():
    assert {r: RULES[r].weight for r in RULES} == {"R1": 1.0, "R2": 1.0, "R2b": 1.0, "R2c": 1.0, "R3": .9,
                                                   "R4": .7, "R5": .9, "R6": .7}
    assert [r for r in RULES if RULES[r].reverse] == ["R4"] and [r for r in RULES if RULES[r].terminal] == ["R6"]
    assert conclusion("R2", cur="BLLĐ › Điều 98", new="NĐ 145 › Điều 57", kind="DETAILS") == (
        "NĐ 145 › Điều 57 quy định chi tiết BLLĐ › Điều 98.")
    assert conclusion("R5", cur="BLLĐ › Điều 98", new="NĐ 12 › Điều 17") == "NĐ 12 › Điều 17 viện dẫn BLLĐ › Điều 98. Cần kiểm tra hành vi và điều kiện xử phạt."
    assert "“tiền lương làm thêm giờ”" in conclusion("R6", cur="K3", new="NĐ 12", article="Điều 98",
                                                       phrase="tiền lương làm thêm giờ")


def test_turtle_holds_classes_rules_and_documents_with_roles():
    ttl = to_turtle(DOCUMENTS)
    assert ttl.startswith("@prefix : <urn:hocmaynangcao:legal-onto#> .")
    assert f'owl:versionInfo "{ONTOLOGY_VERSION}"' in ttl
    assert ":partOf a owl:ObjectProperty, owl:TransitiveProperty" in ttl
    assert ":NghiDinhXuPhat a owl:Class ; rdfs:subClassOf :LegalDocument" in ttl
    assert all(f":{rule} a owl:NamedIndividual, :InferenceRule ;" in ttl for rule in RULES)
    assert ":doc_08 a owl:NamedIndividual, :NghiDinhXuPhat ;" in ttl
    assert '"Bộ luật Lao động 2019"@vi' in ttl
    try:
        import rdflib
    except ImportError:
        return
    graph = rdflib.Graph().parse(data=ttl, format="turtle")
    assert len(graph) > 50
