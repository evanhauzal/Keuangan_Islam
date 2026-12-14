"""Require a recorded father and verified second-generation lineage in WR39–43.

Preserves rule heads and every existing atom. The resulting class is *candidate*,
never a final entitlement. The parent may be deceased (KHI 185 stays in review).
"""
from pathlib import Path
from rdflib import BNode, Graph, Literal, Namespace, RDF, RDFS, URIRef, XSD
from rdflib.collection import Collection

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'HIKMAH_SROIQD_Warisan_Tahap2.owl'
K = Namespace('http://kbr.quran.expert/ontology#')
S = Namespace('http://www.w3.org/2003/11/swrl#')
TARGET = URIRef('urn:swrl:var#target')
FATHER = URIRef('urn:swrl:var#t3c_parent')


def strengthen():
    g = Graph().parse(SOURCE)
    rules = [r for r in g.subjects(RDF.type, S.Imp) if str(g.value(r, RDFS.label)).startswith(
        ('WR39_', 'WR40_', 'WR41_', 'WR42_', 'WR43_'))]
    if len(rules) != 5:
        raise ValueError('Expected precisely WR39–43, leaving ontology untouched')
    g.add((FATHER, RDF.type, S.Variable))

    def atom(kind, predicate, arg1, arg2):
        node = BNode()
        g.add((node, RDF.type, kind))
        g.add((node, S.classPredicate if kind == S.ClassAtom else S.propertyPredicate, predicate))
        g.add((node, S.argument1, arg1))
        if arg2 is not None:
            g.add((node, S.argument2, arg2))
        return node

    changed = 0
    for rule in rules:
        body = g.value(rule, S.body)
        current = list(Collection(g, body))
        if any(g.value(node, S.propertyPredicate) == K.melaluiAnakTercatat for node in current):
            continue
        additional = [
            atom(S.IndividualPropertyAtom, K.melaluiAnakTercatat, TARGET, FATHER),
            atom(S.ClassAtom, K.AnakLakiLakiPewaris, FATHER, None),
            atom(S.DatavaluedPropertyAtom, K.hubunganKeluargaTerverifikasi, FATHER,
                 Literal(True, datatype=XSD.boolean)),
            atom(S.DatavaluedPropertyAtom, K.generasiKeturunan, TARGET,
                 Literal(2, datatype=XSD.integer)),
        ]
        Collection(g, body).clear()
        Collection(g, body, current + additional)
        changed += 1
    if changed:
        g.serialize(SOURCE, format='xml')
    print(f'Strengthened {changed} rules; {len(g)} triples; no rule heads changed')


if __name__ == '__main__':
    strengthen()
