"""Idempotent, narrowly scoped jumhur-radd OWL/SWRL migration.

Reuses existing fixed-share / WR15 recipient classes. Never converts a KHI
interpretation into a universally final jumhur entitlement.
"""
from pathlib import Path
from rdflib import Graph, Namespace, RDF, RDFS, OWL, URIRef, Literal, XSD

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'HIKMAH_SROIQD_Warisan_Tahap2.owl'
K = Namespace('http://kbr.quran.expert/ontology#')
S = Namespace('http://www.w3.org/2003/11/swrl#')
B = Namespace('http://www.w3.org/2003/11/swrlb#')
N = Namespace('urn:hikmah:tahap5c:')
V = Namespace('urn:hikmah:tahap5c:variables#')
REFERENCE = 'https://ejournal.uinsatu.ac.id/index.php/ahkam/article/view/2824'
SOURCE_NOTE = 'Jumhur: radd kepada penerima furudh nasab sesuai bagian awal; suami/istri dikecualikan. Bukan tafsir tunggal KHI 193.'


def atom(graph, rule, index, spec):
    kind, *args = spec
    node = N[f'{rule}:atom:{index}']
    if kind == 'class':
        graph.add((node, RDF.type, S.ClassAtom))
        graph.add((node, S.classPredicate, K[args[0]]))
        graph.add((node, S.argument1, V[args[1]]))
    elif kind == 'data':
        graph.add((node, RDF.type, S.DatavaluedPropertyAtom))
        graph.add((node, S.propertyPredicate, K[args[0]]))
        graph.add((node, S.argument1, V[args[1]]))
        graph.add((node, S.argument2, args[2] if isinstance(args[2], Literal) else V[args[2]]))
    elif kind == 'builtin':
        graph.add((node, RDF.type, S.BuiltinAtom))
        graph.add((node, S.builtin, B[args[0]]))
        graph.add((node, S.arguments, make_list(graph, rule, f'builtin:{index}',
                 [V[args[1]], args[2] if isinstance(args[2], Literal) else V[args[2]]])))
    else:
        raise ValueError(kind)
    return node


def make_list(graph, rule, name, members):
    nodes = [N[f'{rule}:{name}:list:{i}'] for i in range(len(members))]
    for i, node in enumerate(nodes):
        graph.add((node, RDF.first, members[i]))
        graph.add((node, RDF.rest, nodes[i+1] if i+1 < len(nodes) else RDF.nil))
    return nodes[0] if nodes else RDF.nil


def rule(graph, name, body, head):
    resource = N[f'rule:{name}']
    graph.add((resource, RDF.type, S.Imp))
    graph.add((resource, RDFS.label, Literal(name)))
    graph.add((resource, S.body, make_list(graph, name, 'body',
              [atom(graph, name, i, part) for i, part in enumerate(body)])))
    graph.add((resource, S.head, make_list(graph, name, 'head',
              [atom(graph, name, len(body), ('class', head, 'case'))])))


def eq(prop, value):
    return ('data', prop, 'case', Literal(value, datatype=XSD.boolean if isinstance(value, bool) else XSD.integer))


def decision(graph, name, kind, code, group=None, count=None):
    cls = K[name]
    for p, value in [(RDF.type, OWL.Class), (K.jenisKeputusanHukum, Literal(kind)),
                     (K.statusKeputusan, Literal('FINAL')), (K.kodeAturan, Literal(code)),
                     (K.dasarHukumFikih, Literal(SOURCE_NOTE)),
                     (K.rujukanKebijakan, Literal(REFERENCE)),
                     (K.profilKeputusanRadd, Literal('SUNNI_JUMHUR_RADD'))]:
        graph.add((cls, p, value))
    if group:
        graph.add((cls, K.idKelompokKeputusan, Literal(group)))
    if count:
        graph.add((cls, K.propertiJumlahPenerima, K[count]))


def main():
    g = Graph().parse(SOURCE)
    # Remove only artifacts created by this migration, not historical OWL work.
    owned = {n for triple in g for n in triple if isinstance(n, URIRef) and str(n).startswith(str(N))}
    for n in owned:
        g.remove((n, None, None)); g.remove((None, None, n))
    for name in ('case', 'n', 'p', 'q', 'spouse'):
        g.add((V[name], RDF.type, S.Variable))
    # The property already exists as an OWL DatatypeProperty; use it for the
    # asserted policy choice and as a class annotation (OWL2 DL punning-free).
    # A separate annotation property records policy provenance on classes.
    g.add((K.profilKeputusanRadd, RDF.type, OWL.AnnotationProperty))
    g.add((K.dasarHukumFikih, RDF.type, OWL.AnnotationProperty))
    g.set((K.RaddKHI193TanpaPasangan, K.profilKeputusanRadd, Literal('KHI_REVIEW')))
    for name, kind, group, count in (
        ('RaddJumhurFinal5C', 'RADD', None, None),
        ('PasanganIstriTidakMenerimaRadd5C', 'RADD_EXCLUDED', 'istri', 'jumlahIstri'),
        ('PasanganSuamiTidakMenerimaRadd5C', 'RADD_EXCLUDED', 'suami', 'jumlahSuami'),
    ):
        decision(g, name, kind, 'WR61', group, count)
    g.add((K.KasusRaddJumhurTertutup5C, RDF.type, OWL.Class))
    g.add((K.KasusRaddJumhurTertutup5C, K.profilKeputusanRadd, Literal('SUNNI_JUMHUR_RADD')))
    base = [('class', 'KasusWarisDalamCakupan', 'case'),
            ('data', 'kebijakanRadd', 'case', Literal('SUNNI_JUMHUR_RADD')),
            eq('faktaSilsilahLengkap', True), eq('rosterKandidatSinkron', True),
            eq('faktaKeluargaLengkap', True), eq('kondisiNenekSudahDiverifikasi', True),
            eq('jumlahNenekPenerimaLayak', 0), eq('ayahHidup', False),
            eq('kakekDariAyahHidup', False), eq('adaHartaBersama', False),
            eq('adaWasiatTerverifikasi', False)]
    for prop in ('jumlahAnakLakiLaki','jumlahCucuLakiLakiGarisPutra',
                 'jumlahCucuPerempuanGarisPutra','jumlahSaudaraKandungLakiLaki',
                 'jumlahSaudaraKandungPerempuan','jumlahSaudaraSeayahLakiLaki',
                 'jumlahSaudaraSeayahPerempuan','jumlahSaudaraSeibuTotal'):
        base.append(eq(prop, 0))
    # Use two spouse alternatives, not a rule tailored to 1 wife and 1 daughter.
    common = base + [('data','jumlahAnakPerempuan','case','n'),
                     ('builtin','greaterThanOrEqual','n',Literal(1,datatype=XSD.integer))]
    for relation, other in (('Istri','Suami'),('Suami','Istri')):
        branch = common + [('data','jumlah'+relation,'case','spouse'),
                           ('builtin','greaterThanOrEqual','spouse',Literal(1,datatype=XSD.integer)),
                           eq('jumlah'+other,0)]
        rule(g,'WR61A_'+relation+'ProfilTertutup',branch,'KasusRaddJumhurTertutup5C')
    stage2 = [('class','KasusRaddJumhurTertutup5C','case'),
              ('class','RaddLayak','case'), ('class','TidakAdaAshabahTercakup','case'),
              eq('bagianTetapSelesai',True),
              ('data','pembilangBagianTetap','case','p'),
              ('data','penyebutBagianTetap','case','q'),
              ('builtin','greaterThan','q','p'),
              ('builtin','greaterThan','p',Literal(0,datatype=XSD.integer))]
    rule(g,'WR61B_RaddFinal',stage2,'RaddJumhurFinal5C')
    for relation in ('Istri','Suami'):
        rule(g,'WR61C_'+relation+'Dikecualikan',
             [('class','RaddJumhurFinal5C','case'),
              ('class','Bagian'+relation+('Seperdelapan' if relation=='Istri' else 'Seperempat'),'case')],
             'Pasangan'+relation+'TidakMenerimaRadd5C')
    g.serialize(SOURCE, format='xml')
    print(f'{len(g)} triples; {len(set(g.subjects(RDF.type,S.Imp)))} SWRL rules')


if __name__ == '__main__':
    main()
