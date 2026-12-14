"""A non-final, source-backed KHI 185 marker for maternal-line grandchildren.

The choice is asserted by the caller; neither the rule nor the marker grants a
share. It cannot fire on a paternal-line grandchild or on an unrecorded mother.
"""
from pathlib import Path
from rdflib import BNode, Graph, Literal, Namespace, RDF, RDFS, URIRef, OWL, XSD
from rdflib.collection import Collection

SOURCE = Path(__file__).resolve().parent.parent / 'HIKMAH_SROIQD_Warisan_Tahap2.owl'
K = Namespace('http://kbr.quran.expert/ontology#')
S = Namespace('http://www.w3.org/2003/11/swrl#')
C, G, P = [URIRef('urn:swrl:var#d_'+x) for x in ('case','grandchild','parent')]


def main():
    ontology = Graph().parse(SOURCE)
    marker = K.KasusPenggantiKHI185PerluReview
    if (marker, RDF.type, OWL.Class) in ontology:
        print('WR52 already exists')
        return
    for variable in (C,G,P):
        ontology.add((variable,RDF.type,S.Variable))
    ontology.add((K.kebijakanPasal185Dipilih,RDF.type,OWL.DatatypeProperty))
    ontology.add((K.kebijakanKlasikDipilih,RDF.type,OWL.DatatypeProperty))
    ontology.add((K.statusValidasiKebijakan,RDF.type,OWL.DatatypeProperty))
    ontology.add((marker,RDF.type,OWL.Class))
    ontology.add((marker,K.dasarHukumKHI,Literal('KHI 185')))
    ontology.add((marker,K.statusValidasiKebijakan,Literal('NEEDS_EXPERT_REVIEW')))
    ontology.add((marker,RDFS.comment,Literal(
        'Pilihan ahli waris pengganti untuk cucu dari anak perempuan: kandidat kebijakan, bukan bagian final.',lang='id')))
    ontology.add((marker,K.rujukanKebijakan,Literal('https://bphn.go.id/data/documents/perkawinan.pdf',datatype=XSD.anyURI)))

    def cls(name, argument):
        atom=BNode()
        ontology.add((atom,RDF.type,S.ClassAtom))
        ontology.add((atom,S.classPredicate,K[name]))
        ontology.add((atom,S.argument1,argument))
        return atom

    def prop(name, subject, value, is_object=False):
        atom=BNode()
        ontology.add((atom,RDF.type,S.IndividualPropertyAtom if is_object else S.DatavaluedPropertyAtom))
        ontology.add((atom,S.propertyPredicate,K[name]))
        ontology.add((atom,S.argument1,subject))
        ontology.add((atom,S.argument2,value))
        return atom

    truth=Literal(True,datatype=XSD.boolean)
    premises=[cls('KasusWarisan',C), prop('memilikiKerabatKandidat',C,G,True),
        cls('CucuDariAnakPerempuan',G),prop('hidupSaatPewarisWafat',G,truth),
        prop('hubunganKeluargaTerverifikasi',G,truth),
        prop('melaluiAnakTercatat',G,P,True),cls('AnakPerempuanPewaris',P),
        prop('hubunganKeluargaTerverifikasi',P,truth),
        prop('hidupSaatPewarisWafat',P,Literal(False,datatype=XSD.boolean)),
        prop('generasiKeturunan',G,Literal(2,datatype=XSD.integer)),
        prop('kebijakanPasal185Dipilih',C,truth)]
    rule=URIRef('urn:hikmah:rule:WR52_PenggantiGarisPutriKHI185Review')
    body,head=BNode(),BNode()
    Collection(ontology,body,premises)
    Collection(ontology,head,[cls('KasusPenggantiKHI185PerluReview',C)])
    ontology.add((rule,RDF.type,S.Imp))
    ontology.add((rule,RDFS.label,Literal('WR52_PenggantiGarisPutriKHI185Review')))
    ontology.add((rule,RDFS.comment,Literal('KHI 185; belum tervalidasi ahli; tidak ada bagian final.',lang='id')))
    ontology.add((rule,S.body,body))
    ontology.add((rule,S.head,head))
    ontology.serialize(SOURCE,format='xml')
    print(f'Added 1 review-only SWRL; {len(ontology)} RDF triples')


if __name__=='__main__':
    main()
