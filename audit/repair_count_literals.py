"""Correct demonstrably ill-typed count guards in WR27–WR31, with backup.

Only boolean false in the body of a swrl:DatavaluedPropertyAtom whose
propertyPredicate is a declared `jumlah*` numeric property is converted to
"0"^^xsd:integer. No absent facts are synthesized and no SWRL heads change.
"""
from pathlib import Path
import shutil

from rdflib import Graph, Literal, RDF, RDFS, XSD, Namespace
from rdflib.collection import Collection

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT/'HIKMAH_SROIQD_Warisan_Tahap2.owl'
BACKUP = ROOT/'audit/backups/tahap2-pre-integration/HIKMAH_SROIQD_Warisan_Tahap2.after-atom-repair.owl'
S = Namespace('http://www.w3.org/2003/11/swrl#')
KBR = 'http://kbr.quran.expert/ontology#'


def repair(graph):
    changes = []
    for rule in graph.subjects(RDF.type,S.Imp):
        label = str(graph.value(rule,RDFS.label))
        for atom in Collection(graph,graph.value(rule,S.body)):
            if (atom,RDF.type,S.DatavaluedPropertyAtom) not in graph:
                continue
            predicate, value = graph.value(atom,S.propertyPredicate), graph.value(atom,S.argument2)
            if not str(predicate).startswith(KBR+'jumlah') or value != Literal(False,datatype=XSD.boolean):
                continue
            if not label.startswith(('WR27_','WR28_','WR29_','WR30_','WR31_')):
                raise RuntimeError(f'Unexpected numeric boolean in {label}: {predicate}')
            graph.set((atom,S.argument2,Literal(0,datatype=XSD.integer)))
            changes.append((label,str(predicate)))
    return changes


def main():
    graph = Graph().parse(SOURCE,format='xml')
    changes = repair(graph)
    if len(changes) != 17:
        raise RuntimeError(f'Expected 17 wrong numeric guards, found {len(changes)}: {changes}')
    if BACKUP.exists():
        raise RuntimeError(f'Backup already exists; refusing to overwrite: {BACKUP}')
    shutil.copy2(SOURCE,BACKUP)
    graph.serialize(SOURCE,format='xml')
    print('Corrected guards:',len(changes))
    for row in changes:
        print(*row)
    print('Backup:',BACKUP)


if __name__ == '__main__':
    main()
