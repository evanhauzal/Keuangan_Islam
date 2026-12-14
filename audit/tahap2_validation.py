"""Read-only comparison and reproducible OWL-only DL profile check.

SWRL remains in the source. The temporary OWL-only graph is never deployed.
"""
from collections import Counter
from pathlib import Path
import json
import subprocess
import tempfile

from rdflib import BNode, Graph, RDF, RDFS, OWL, Namespace
from rdflib.collection import Collection

ROOT = Path(__file__).resolve().parent.parent
SWRL = Namespace('http://www.w3.org/2003/11/swrl#')
BASE = ROOT / 'audit/backups/quran_kbr_keuangan_islam_swrl.baseline-20261123.owl'
NEW = ROOT / 'HIKMAH_SROIQD_Warisan_Tahap2.owl'
PREDICATES = {'subclass': RDFS.subClassOf, 'equivalent': OWL.equivalentClass,
              'domain': RDFS.domain, 'range': RDFS.range, 'inverse': OWL.inverseOf,
              'subproperty': RDFS.subPropertyOf, 'qualified_cardinality': OWL.qualifiedCardinality,
              'datatype_restriction': OWL.onDatatype}


def snapshot(g):
    return {**{label: {str(s)+' '+str(o) for s,o in g.subject_objects(pred)}
               for label,pred in PREDICATES.items()},
            **{label: {str(s) for s in g.subjects(RDF.type, typ)}
               for label,typ in [('classes',OWL.Class),('object_properties',OWL.ObjectProperty),
                                 ('data_properties',OWL.DatatypeProperty),('individuals',OWL.NamedIndividual)]},
            'swrl': {str(g.value(s,RDFS.label)) for s in g.subjects(RDF.type,SWRL.Imp)}}


def rule_audit(g):
    """Inventory all rule premises without claiming that execution proves legality."""
    lines = ['# Inventaris SWRL Tahap 2 (audit statis)', '',
             'Daftar ini menampilkan premis aktual; bagian/hijab adalah klasifikasi, bukan putusan final. '
             'Sumber hukum individual di OWL untuk aturan WR18–WR48 belum diverifikasi pakar.', '',
             '| Aturan | Premis class / property / built-in | Kesimpulan | Batas aktivasi |',
             '|---|---|---|---|']
    for rule in sorted(g.subjects(RDF.type,SWRL.Imp),key=lambda r:str(g.value(r,RDFS.label))):
        name = str(g.value(rule,RDFS.label))
        def atoms(predicate):
            items = []
            for atom in Collection(g,g.value(rule,predicate)):
                kind = g.value(atom,RDF.type)
                if kind == SWRL.ClassAtom:
                    value = g.value(atom,SWRL.classPredicate)
                elif kind in (SWRL.IndividualPropertyAtom,SWRL.DatavaluedPropertyAtom):
                    value = g.value(atom,SWRL.propertyPredicate)
                elif kind == SWRL.BuiltinAtom:
                    value = g.value(atom,SWRL.builtin)
                else:
                    value = kind
                items.append(str(value).rsplit('#',1)[-1])
            return items
        body,head = atoms(SWRL.body),atoms(SWRL.head)
        flags = ', '.join(x for x in ('hidupSaatPewarisWafat','hubunganKeluargaTerverifikasi',
                    'faktaSilsilahLengkap','kebijakanFikihSunniKlasik') if x in body) or 'lihat OWL'
        lines.append(f'| {name} | {", ".join(body)} | {", ".join(head)} | {flags}; '
                     + ('belum final' if name.startswith('WR') and not name.startswith(('WR01','WR02','WR03','WR04','WR05','WR06','WR07','WR08','WR09','WR10')) else 'cakupan terbatas') + ' |')
    return '\n'.join(lines)+'\n'


def without_swrl(g):
    """Remove only the SWRL syntax graph in a disposable copy, not class axioms."""
    h = Graph()
    h += g
    swrl_prefix = str(SWRL)
    nodes = {s for s,_,o in h.triples((None,RDF.type,None)) if str(o).startswith(swrl_prefix)}
    queue = [o for _,p,o in h if str(p).startswith(swrl_prefix)
             and (isinstance(o,BNode) or str(o).startswith('urn:swrl:var'))]
    while queue:
        node = queue.pop()
        if node in nodes:
            continue
        nodes.add(node)
        queue.extend(o for _,o in h.predicate_objects(node)
                     if isinstance(o,BNode) or str(o).startswith('urn:swrl:var'))
    for node in nodes:
        h.remove((node,None,None))
    for p in set(h.predicates()):
        if str(p).startswith(swrl_prefix):
            h.remove((None,p,None))
    return h


def main():
    old, new = Graph().parse(BASE,format='xml'), Graph().parse(NEW,format='xml')
    a,b = snapshot(old),snapshot(new)
    atoms = Counter(atom for rule in new.subjects(RDF.type,SWRL.Imp)
                    for predicate in (SWRL.body,SWRL.head)
                    for atom in Collection(new,new.value(rule,predicate)))
    print('Shared SWRL atom nodes across lists:',sum(n>1 for n in atoms.values()))
    print('OLD/NEW triples:',len(old),len(new))
    for category in a:
        print(category, 'old',len(a[category]),'new',len(b[category]),
              'removed',sorted(a[category]-b[category])[:15])
    output = ROOT/'hasil_uji'/'audit'/'TAHAP2_DIFF.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({k:{'old':len(a[k]),'new':len(b[k]),
                                  'removed':sorted(a[k]-b[k]),'added':sorted(b[k]-a[k])}
                                  for k in a},indent=2,ensure_ascii=False),encoding='utf-8')
    (output.parent/'TAHAP2_RULE_AUDIT.md').write_text(rule_audit(new),encoding='utf-8')
    if a['swrl']-b['swrl']:
        raise ValueError('Legacy SWRL labels disappeared')
    jar = Path.home()/'AppData/Local/Temp/opencode/robot-1.9.8.jar'
    if not jar.is_file():
        print('OWLAPI/ROBOT: NOT_RUN (jar unavailable)')
        return
    with tempfile.TemporaryDirectory(prefix='hikmah_owl_only_') as directory:
        source, report = Path(directory)/'owl-only.owl', Path(directory)/'profile.txt'
        clean = without_swrl(new)
        clean.serialize(source, format='xml')
        print('OWL-only temporary triples:',len(clean),'SWRL:',len(list(clean.subjects(RDF.type,SWRL.Imp))))
        result = subprocess.run(['java','-jar',str(jar),'validate-profile','--input',str(source),
                                 '--profile','DL','--output',str(report)],capture_output=True,text=True,timeout=120)
        text = report.read_text(encoding='utf-8') if report.exists() else result.stdout+'\n'+result.stderr
        (output.parent/'TAHAP2_OWL_ONLY_PROFILE.txt').write_text(text,encoding='utf-8')
        print('OWL-only ROBOT exit:',result.returncode,'report:',output.parent/'TAHAP2_OWL_ONLY_PROFILE.txt')
        if result.returncode == 0:
            inferred = Path(directory)/'inferred.owl'
            reason = subprocess.run(['java','-jar',str(jar),'reason','--reasoner','HermiT',
                                     '--input',str(source),'--output',str(inferred)],
                                    capture_output=True,text=True,timeout=120)
            (output.parent/'TAHAP2_OWL_ONLY_CONSISTENCY.txt').write_text(
                f'exit={reason.returncode}\n{reason.stdout}\n{reason.stderr}',encoding='utf-8')
            print('OWL-only HermiT exit:',reason.returncode)


if __name__ == '__main__':
    main()
