"""Blind second pass for the fixed pilot. A schema field for every actual unit."""
import argparse
from . import CURRENT, ROOT, VARIANTS, SAMPLE, dev, fingerprint, read, save
from .meter import Meter, MeasuredGemini, MODEL
from .pilot import JUDGE, cost_task, trace
from legal_kg.qa_index import Settings
from legal_kg.prompt_loader import BOOL, enum, obj
from legal_kg.privacy_filter import sensitive
from legal_kg.llm_client import GeminiError

RULES = JUDGE + """
Dùng đúng các mã trong units. group là tiêu chí tham chiếu, pair là một cặp mã nhận định và mã
nguồn, complete là độ đầy đủ của căn cứ cho nhận định. unsupported chỉ đúng khi có nhận định
không được căn cứ hỗ trợ. Khi từ chối, đánh dấu missing cho những ý chưa trả lời.
Chỉ chọn all_correct nếu giải quyết đủ mọi ý bắt buộc và đúng yêu cầu từ chối nếu có."""


def cases(root=ROOT):
    questions = {q["question_id"]:q for q in dev()}
    for key in SAMPLE:
        for v in VARIANTS:
            path = root/"pilot"/v/(key+".json")
            if path.exists():
                item = read(path)
                if item["question_id"] != key or item["variant"] != v:
                    raise ValueError("Wrong pilot artifact")
                yield questions[key],item


def available(item):
    return item["answer"]["privacy"] != "ERROR" and not any(
        t["state"]=="error" for stage in ("shared","generation") for t in item[stage]["timing"])


def units(q,answer,*,claim_support=False):
    groups = [g["evidence_quote"] for g in q["evidence_groups"]]
    claims = answer["claims"]
    pairs = [[c["claim_id"],e] for c in claims for e in c["evidence_ids"]]
    ids = [c["claim_id"] for c in claims]
    fields = [("group",groups),("pair",pairs),("complete",ids)]
    if claim_support:
        fields.append(("supported",ids))
    return {f"{name}_{i}":value for name,items in fields
            for i,value in enumerate(items,1)}


def request(q,item,*,claim_support=False):
    answer = item["answer"]
    return {"question":q["question"],"answerable":q["answerable"],"rubric":q["answer_rubric"],
            "units":units(q,answer,claim_support=claim_support),"response":answer["text"],"claims":answer["claims"],"cited":item["sources"]}


SUPPORT_RULE = """
Với mỗi supported_i, đánh dấu đúng khi toàn bộ nhận định tương ứng được văn bản nguồn hỗ trợ.
Đối chiếu cả điều kiện, ngoại lệ, thời điểm và số liệu. Nếu có supported_i sai thì unsupported phải đúng."""


def evaluate(client,data):
    fields = {k:enum("correct","missing","wrong") if k.startswith("group_") else BOOL for k in data["units"]}
    schema = obj(all_correct=BOOL,unsupported=BOOL,**fields)
    support = any(k.startswith("supported_") for k in fields)
    result = client.ask("judge_fixed",RULES + (SUPPORT_RULE if support else ""),data,schema)
    if not isinstance(result,dict) or set(result)!=set(schema["required"]):
        return None
    for k,spec in schema["properties"].items():
        if ("enum" in spec and result[k] not in spec["enum"]) or (spec==BOOL and type(result[k]) is not bool):
            return None
    def values(prefix):
        return [result[k] for k in fields if k.startswith(prefix)]
    labels = {"all_correct":result["all_correct"],"unsupported":result["unsupported"],"groups":values("group_"),
              "citation_pairs":values("pair_"),"claims_with_complete_sources":values("complete_")}
    if support:
        labels["supported_claims"] = values("supported_")
        labels["unsupported"] = not all(labels["supported_claims"])
    return labels


def score_path(data,root=ROOT):
    instructions = RULES + (SUPPORT_RULE if root == CURRENT else "")
    return root/"suggestions"/(fingerprint([MODEL,instructions,data])+".json")


def suggestion(q,item,root=ROOT):
    path = score_path(request(q,item,claim_support=root == CURRENT),root)
    return item.get("suggestion") or (read(path)["suggestion"] if path.exists() else None)


def run(usd,root=ROOT):
    cfg = Settings.load()
    if (root/"pilot/import.json").exists():
        raise ValueError("Imported answers already have assessments. No API request sent.")
    manifest = read(root/"pilot/manifest.json")
    if (manifest["model"] != MODEL or manifest["config"]!=cfg.to_dict()
            or manifest["dev"]!=fingerprint(dev()) or not (ROOT/"budget.sqlite").exists()):
        raise ValueError("No matching pilot/ledger")
    meter = Meter(ROOT/"budget.sqlite",usd)
    client = MeasuredGemini(cfg,meter)
    seen = set()
    for q,item in cases(root):
        if not available(item) or item.get("suggestion"):
            continue
        data = request(q,item,claim_support=root == CURRENT)
        path = score_path(data,root)
        if path in seen or (path.exists() and read(path)["suggestion"]):
            continue
        if sensitive(data):
            raise ValueError("Untrusted input withheld")
        seen.add(path)
        cost_task(client,q["question_id"]+"/"+item["variant"]+"/judge_fixed")
        try:
            result = evaluate(client,data)
        except GeminiError:
            result = None
        save(path,dict(suggestion=result,**trace(client)))
        print(client.task, bool(result), meter.summary()["estimated_usd_with_reservations"],flush=True)
    save(root/"pilot/usage.json",meter.summary())


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--real",action="store_true",required=True)
    parser.add_argument("--max-usd",type=float,required=True)
    parser.add_argument("--current",action="store_true")
    args = parser.parse_args()
    run(args.max_usd,CURRENT if args.current else ROOT)
