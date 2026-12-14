"""Repair structurally shared SWRL atom blank nodes (OWLAPI consumes each atom once).

Does not change rule bodies/heads, RDF terms, predicates or rule labels. A backup
must exist before this script can update the ontology source.
"""
from collections import Counter
from pathlib import Path
import subprocess
import tempfile

from rdflib import BNode, Graph, RDF
from rdflib.collection import Collection

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'HIKMAH_SROIQD_Warisan_Tahap2.owl'
BACKUP = ROOT / 'audit/backups/tahap2-pre-integration/HIKMAH_SROIQD_Warisan_Tahap2.owl'
S = 'http://www.w3.org/2003/11/swrl#'


def main():
    if not BACKUP.exists():
        raise RuntimeError('Backup required')
    from rdflib import Namespace
    swrl = Namespace(S)
    g = Graph().parse(SOURCE, format='xml')
    firsts = []
    for rule in g.subjects(RDF.type, swrl.Imp):
        for predicate in (swrl.body, swrl.head):
            node = g.value(rule,predicate)
            while node != RDF.nil:
                firsts.append((node,g.value(node,RDF.first)))
                node = g.value(node,RDF.rest)
    counts = Counter(atom for _,atom in firsts)
    seen = set()
    changed = 0
    for listnode, atom in firsts:
        if atom in seen:
            clone = BNode()
            for predicate,obj in list(g.predicate_objects(atom)):
                g.add((clone,predicate,obj))
            g.set((listnode,RDF.first,clone))
            changed += 1
        seen.add(atom)
    if not changed:
        print('No shared atoms')
        return
    jar = Path.home()/'AppData/Local/Temp/opencode/robot-1.9.8.jar'
    with tempfile.TemporaryDirectory(prefix='hikmah_shared_atoms_') as directory:
        temp = Path(directory)/'corrected.owl'
        g.serialize(temp,format='xml')
        if jar.is_file():
            report = Path(directory)/'profile.txt'
            run = subprocess.run(['java','-jar',str(jar),'validate-profile','--input',str(temp),
                                  '--profile','DL','--output',str(report)],capture_output=True,text=True,timeout=120)
            if 'Cannot translate SWRL Atom' in run.stderr:
                raise RuntimeError('OWLAPI still cannot load SWRL: '+run.stderr[:600])
            print('Full source profile exit:',run.returncode)
            if report.exists():
                output = ROOT/'hasil_uji'/'audit'/'TAHAP2_FULL_PROFILE.txt'
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_text(report.read_text(encoding='utf-8'),encoding='utf-8')
        SOURCE.write_bytes(temp.read_bytes())
    print('Cloned shared atom references:',changed,'(of',sum(n>1 for n in counts.values()),'shared atom nodes)')


if __name__ == '__main__':
    main()
