"""Add deliberately narrow, auditable final inferences for a complete estate.

KHI 181 (two maternal siblings = 1/3 collectively), 182 (one full sister
= 1/2), Tirmidhi 2027 (one/two eligible grandmothers = 1/6 collectively).
No SWRL rule calculates radd, ashabah or an individual collective share.
"""
from pathlib import Path
from rdflib import Graph, BNode, Literal, RDF, RDFS, OWL, URIRef, XSD
from rdflib.collection import Collection
from audit.add_tahap3d_replacement_review import SOURCE, K, S

V = lambda name: URIRef('urn:swrl:var#e_'+name)
CASE, PERSON, MAT, PAT = map(V, ('case','person','maternal','paternal'))
KHI = 'https://bphn.go.id/data/documents/perkawinan.pdf'
HADITH = 'https://hadits.tazkia.ac.id/hadits/bab/3:1387'
MARK = 'KasusSaudaraNenekSeimbangFinal'
FINALS = (
    ('HakFinalSaudaraSeibuKolektif3E', 1, 3, ('saudara_seibu_laki_laki','saudara_seibu_perempuan'), 'KHI 181', KHI, 'WR54'),
    ('HakFinalSaudariKandung3E', 1, 2, ('saudara_kandung_perempuan',), 'KHI 182', KHI, 'WR55'),
    ('HakFinalNenekKolektif3E', 1, 6, ('nenek_dari_ibu','nenek_dari_ayah'), 'Sunan Tirmidzi 2027', HADITH, 'WR56'),
)


def main():
    graph = Graph().parse(SOURCE)
    if (K[MARK], RDF.type, OWL.Class) in graph:
        for name, _, _, _, _, _, code in FINALS:
            graph.set((K[name],K.kodeAturan,Literal(code)))
        granny=K.HakFinalNenekKolektif3E
        for old in list(graph.objects(granny,K.dasarHukumKHI)):
            graph.remove((granny,K.dasarHukumKHI,old))
        graph.add((K.dasarHukumSunnah,RDF.type,OWL.AnnotationProperty))
        graph.set((granny,K.dasarHukumSunnah,Literal('Sunan Tirmidzi 2027')))
        # OWLAPI consumes SWRL atoms while parsing a rule: an atom blank node
        # MUST NOT be reused in two rule bodies. Early 3E templates shared the
        # same base atom nodes across the three WR53 case-marker rules.
        markers=[r for r in graph.subjects(RDF.type,S.Imp)
                 if str(graph.value(r,RDFS.label)).startswith('WR53_Final')]
        old_lists=[]
        for rule in markers:
            old_head=graph.value(rule,S.body)
            old_atoms=list(Collection(graph,old_head))
            new_head=BNode()
            new_atoms=[]
            for atom in old_atoms:
                cloned=BNode()
                for _,predicate,value in graph.triples((atom,None,None)):
                    graph.add((cloned,predicate,value))
                new_atoms.append(cloned)
            Collection(graph,new_head,new_atoms)
            graph.set((rule,S.body,new_head))
            old_lists.append((old_head,old_atoms))
        for head,atoms in old_lists:
            cell=head
            while cell != RDF.nil and cell is not None:
                next_cell=graph.value(cell,RDF.rest)
                graph.remove((cell,None,None))
                cell=next_cell
            for atom in atoms:
                if not list(graph.subjects(RDF.first,atom)):
                    graph.remove((atom,None,None))
        graph.serialize(SOURCE,format='xml')
        print('3E final rules already exist')
        return
    for variable in (CASE, PERSON, MAT, PAT):
        graph.add((variable,RDF.type,S.Variable))
    for name in ('peranKeluargaFinal', 'statusValidasiKebijakan'):
        graph.add((K[name], RDF.type, OWL.DatatypeProperty))
    graph.add((K.dasarHukumSunnah,RDF.type,OWL.AnnotationProperty))
    graph.add((K[MARK], RDF.type, OWL.Class))
    graph.add((K[MARK], K.dasarHukumKHI, Literal('KHI 181–182; Sunnah nenek 1/6')))
    graph.add((K[MARK], K.rujukanKebijakan, Literal(KHI,datatype=XSD.anyURI)))
    graph.add((K[MARK], K.statusValidasiKebijakan, Literal('FINAL_TERBATAS')))
    graph.add((K[MARK], RDFS.comment, Literal('Hanya dua saudara seibu, satu saudari kandung, dan satu/dua nenek layak; bagian awal berjumlah tepat satu. Tanpa nenek memerlukan kebijakan radd.',lang='id')))
    for name, num, den, roles, source, url, code in FINALS:
        cls = K[name]
        graph.add((cls,RDF.type,OWL.Class))
        for predicate, value in ((K.pembilangBagianHukum,Literal(num,datatype=XSD.nonNegativeInteger)),
                                 (K.penyebutBagianHukum,Literal(den,datatype=XSD.nonNegativeInteger)),
                                 (K.dasarHukumSunnah if name == 'HakFinalNenekKolektif3E' else K.dasarHukumKHI,Literal(source)),
                                 (K.rujukanKebijakan,Literal(url,datatype=XSD.anyURI)),
                                 (K.statusValidasiKebijakan,Literal('FINAL_TERBATAS')),
                                 (K.kodeAturan,Literal(code))):
            graph.add((cls,predicate,value))
        for role in roles:
            graph.add((cls,K.peranKeluargaFinal,Literal(role,datatype=XSD.string)))

    def cls(name, node):
        atom = BNode()
        graph.add((atom,RDF.type,S.ClassAtom))
        graph.add((atom,S.classPredicate,K[name]))
        graph.add((atom,S.argument1,node))
        return atom

    def prop(name, node, value, object_property=False):
        atom=BNode()
        graph.add((atom,RDF.type,S.IndividualPropertyAtom if object_property else S.DatavaluedPropertyAtom))
        graph.add((atom,S.propertyPredicate,K[name]))
        graph.add((atom,S.argument1,node))
        graph.add((atom,S.argument2,value))
        return atom

    used_atoms=set()

    def add_rule(name, body, head):
        rule=URIRef('urn:hikmah:rule:'+name)
        start,end = BNode(),BNode()
        fresh=[]
        for atom in body:
            if atom in used_atoms:
                cloned=BNode()
                for _,predicate,value in graph.triples((atom,None,None)):
                    graph.add((cloned,predicate,value))
                fresh.append(cloned)
            else:
                fresh.append(atom)
                used_atoms.add(atom)
        Collection(graph,start,fresh)
        Collection(graph,end,head)
        for p,v in ((RDF.type,S.Imp),(RDFS.label,Literal(name)),(S.body,start),(S.head,end)):
            graph.add((rule,p,v))

    zero=Literal(0,datatype=XSD.nonNegativeInteger)
    one=Literal(1,datatype=XSD.nonNegativeInteger)
    two=Literal(2,datatype=XSD.nonNegativeInteger)
    truth=Literal(True,datatype=XSD.boolean)
    false=Literal(False,datatype=XSD.boolean)
    base=[cls('KasusWarisan',CASE), prop('faktaSilsilahLengkap',CASE,truth),
          prop('kondisiNenekSudahDiverifikasi',CASE,truth)]
    for name,value in (('jumlahAnak',zero),('jumlahAnakLakiLaki',zero),('jumlahAnakPerempuan',zero),
                       ('jumlahIstri',zero),('jumlahSuami',zero),
                       ('jumlahCucuLakiLakiGarisPutra',zero),('jumlahCucuPerempuanGarisPutra',zero),
                       ('jumlahSaudaraKandungLakiLaki',zero),('jumlahSaudaraKandungPerempuan',one),
                       ('jumlahSaudaraSeayahLakiLaki',zero),('jumlahSaudaraSeayahPerempuan',zero),
                       ('jumlahSaudaraSeibuTotal',two)):
        base.append(prop(name,CASE,value))
    for name in ('ayahHidup','ibuHidup','kakekDariAyahHidup', 'adaHartaBersama','adaWasiatTerverifikasi'):
        base.append(prop(name,CASE,false))
    # A case marker is never generated without an eligible grandmother. With two
    # grandmothers both *distinct* maternal and paternal candidates are required.
    for relation,suffix in (('NenekDariIbu','Ibu'),('NenekDariAyah','Ayah')):
        person=[prop('memilikiKerabatKandidat',CASE,MAT,True),cls(relation,MAT),
                prop('hidupSaatPewarisWafat',MAT,truth),prop('hubunganKeluargaTerverifikasi',MAT,truth),
                cls('BagianNenekSeperenamKandidat',MAT)]
        add_rule('WR53_FinalSatuNenek'+suffix, base+[prop('jumlahNenekPenerimaLayak',CASE,one)]+person,
                 [cls(MARK,CASE)])
    add_rule('WR53_FinalDuaNenek',base+[prop('jumlahNenekPenerimaLayak',CASE,two),
        prop('memilikiKerabatKandidat',CASE,MAT,True),cls('NenekDariIbu',MAT),
        cls('BagianNenekSeperenamKolektifKandidat',MAT),
        prop('memilikiKerabatKandidat',CASE,PAT,True),cls('NenekDariAyah',PAT),
        cls('BagianNenekSeperenamKolektifKandidat',PAT)], [cls(MARK,CASE)])

    for name, existing, target in (
        ('WR54_FinalSeibu','BagianSaudaraSeibuSepertigaKolektif','HakFinalSaudaraSeibuKolektif3E'),
        ('WR55_FinalKandung','BagianSaudaraKandungPerempuanSetengah','HakFinalSaudariKandung3E'),
        ('WR56_FinalNenekTunggal','BagianNenekSeperenamKandidat','HakFinalNenekKolektif3E'),
        ('WR56_FinalNenekBersama','BagianNenekSeperenamKolektifKandidat','HakFinalNenekKolektif3E')):
        add_rule(name,[cls(MARK,CASE), prop('memilikiKerabatKandidat',CASE,PERSON,True),
                       cls(existing,PERSON)], [cls(target,PERSON)])
    graph.serialize(SOURCE,format='xml')
    print(f'Added 7 3E rules; {len(graph)} triples')


if __name__=='__main__':
    main()
