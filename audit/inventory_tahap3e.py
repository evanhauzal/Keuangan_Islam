"""Generate a reproducible audit of exact SWRL body/head atoms; no rule changes."""
import json
from pathlib import Path
from rdflib import Graph, RDF, RDFS, Namespace
from rdflib.collection import Collection

ROOT = Path(__file__).resolve().parent.parent
S = Namespace('http://www.w3.org/2003/11/swrl#')


def atom(graph, node):
    predicate = graph.value(node, S.classPredicate) or graph.value(node, S.propertyPredicate) or graph.value(node, S.builtin)
    first, second = graph.value(node, S.argument1), graph.value(node, S.argument2)
    if second is None:
        values = graph.value(node, S.arguments)
        if values is not None:
            second = ','.join(str(v) for v in Collection(graph, values))
    return {'predicate': str(predicate).rsplit('#', 1)[-1], 'arg1': str(first), 'arg2': str(second)}


def main():
    g = Graph().parse(ROOT / 'HIKMAH_SROIQD_Warisan_Tahap2.owl')
    selected = []
    for rule in g.subjects(RDF.type, S.Imp):
        name = str(g.value(rule, RDFS.label))
        if name.startswith(tuple(f'WR{i}' for i in range(18,39)) + ('WR44_', 'WR51')):
            selected.append({'name': name,
                'body': [atom(g, a) for a in Collection(g, g.value(rule,S.body))],
                'head': [atom(g, a) for a in Collection(g, g.value(rule,S.head))]})
    selected.sort(key=lambda item:item['name'])
    path = ROOT / 'hasil_uji' / 'audit' / 'TAHAP3E_RULE_INVENTORY.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(selected, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'{len(selected)} auditable SWRL rule bodies in {path}')


if __name__=='__main__':
    main()
