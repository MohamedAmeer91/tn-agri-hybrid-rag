import json
import os
import re
from pathlib import Path

import networkx as nx
from dotenv import load_dotenv
from openai import OpenAI

from sections import load_sections

BACKEND = Path(__file__).resolve().parent.parent
GRAPH_FILE = BACKEND / "data" / "graph.json"

load_dotenv(BACKEND / ".env")
MODEL = os.getenv("CHAT_MODEL", "gpt-6-luna")

PROMPT = """Extract facts about one agriculture scheme. Reply in JSON with the keys
"subsidies", "eligibility" and "officials", each a list of short strings.
subsidies: amounts, percentages and benefits. eligibility: who can apply.
officials: job titles or offices to contact.
Use only the given text. Some field labels are wrong, so judge by the meaning.
Use an empty list when the text says nothing."""

# Edge name and node type for each extracted list
RELATIONS = {
    "subsidies": ("OFFERS", "subsidy"),
    "eligibility": ("REQUIRES", "eligibility"),
    "officials": ("CONTACT", "official"),
}
STOPWORDS = set("the and for are what which who how can does with under about tell give "
                "scheme schemes paddy farmer farmers available there any from".split())


def extract_facts(section):
    response = OpenAI().responses.create(
        model=MODEL,
        instructions=PROMPT,
        input="Return JSON.\n\n" + "\n".join(section["lines"]),
        text={"format": {"type": "json_object"}},
    )
    return json.loads(response.output_text)


def build_graph():
    graph = nx.DiGraph()
    sections = load_sections()
    for number, section in enumerate(sections, 1):
        state, scheme = section["state"], section["scheme"]
        print(f"[{number}/{len(sections)}] {state} | {scheme}")
        scheme_id = f"scheme:{state}|{scheme}"
        graph.add_node(scheme_id, type="scheme", label=scheme, state=state)
        graph.add_node(f"state:{state}", type="state", label=state)
        graph.add_edge(scheme_id, f"state:{state}", relation="BELONGS_TO")

        facts = extract_facts(section)
        for key, (relation, kind) in RELATIONS.items():
            for value in facts.get(key, []):
                value = str(value).strip()
                if value:
                    node_id = f"{kind}:{value.lower()}"
                    graph.add_node(node_id, type=kind, label=value)
                    graph.add_edge(scheme_id, node_id, relation=relation)

    data = nx.node_link_data(graph, edges="edges")
    GRAPH_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"Saved {graph.number_of_nodes()} nodes and {graph.number_of_edges()} links")


def load_graph():
    data = json.loads(GRAPH_FILE.read_text(encoding="utf-8"))
    return nx.node_link_graph(data, edges="edges")


def words(text):
    """Lowercase keywords, treating 'mechanization' and 'mechanisation' alike."""
    found = re.findall(r"[a-z]+", text.lower().replace("z", "s"))
    return {w.rstrip("s") for w in found if len(w) > 2 and w not in STOPWORDS}


def search_graph(question, k=3):
    graph = load_graph()
    asked = words(question)
    # Unless another state is named, answer from Tamil Nadu and Central schemes
    named = [s for s in ("Tamil Nadu", "Kerala", "Karnataka") if s.lower() in question.lower()]
    states = set(named or ["Tamil Nadu"]) | {"Central Schemes"}

    matches = []
    for node, info in graph.nodes(data=True):
        if info["type"] != "scheme" or info["state"] not in states:
            continue
        facts = {"subsidies": [], "eligibility": [], "officials": []}
        for _, target, edge in graph.out_edges(node, data=True):
            for key, (relation, _) in RELATIONS.items():
                if edge["relation"] == relation:
                    facts[key].append(graph.nodes[target]["label"])
        all_facts = " ".join(value for values in facts.values() for value in values)
        score = 3 * len(asked & words(info["label"])) + len(asked & words(all_facts))
        if score:
            matches.append({"scheme": info["label"], "state": info["state"], "score": score, **facts})

    return sorted(matches, key=lambda m: m["score"], reverse=True)[:k]


if __name__ == "__main__":
    build_graph()
    for match in search_graph("Who should I contact for farm mechanization subsidy?"):
        print(json.dumps(match, indent=2))