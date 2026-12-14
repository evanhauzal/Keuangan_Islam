"""WR51A/B: two verified grandmothers are *collective candidates* only.

Reference: Sunan Tirmidzi 2027 (https://hadits.tazkia.ac.id/hadits/bab/3:1387).
Not an automatic final sixth; parental hijab and other recipients still matter.
"""
from pathlib import Path
from rdflib import BNode, Graph, Literal, Namespace, RDF, RDFS, URIRef, OWL, XSD
from rdflib.collection import Collection

SOURCE = Path(__file__).resolve().parent.parent / 'HIKMAH_SROIQD_Warisan_Tahap2.owl'
K = Namespace('http://kbr.quran.expert/ontology#')
S = Namespace('http://www.w3.org/2003/11/swrl#')
C, T = URIRef('urn:swrl:var#t3c_case'), URIRef('urn:swrl:var#t3c_grandmother')
SOURCE_HADITH = 'https://hadits.tazkia.ac.id/hadits/bab/3:1387'


def main():
    g = Graph().parse(SOURCE)
    if (K.BagianNenekSeperenamKolektifKandidat, RDF.type, OWL.Class) in g:
        print('WR51 already present')
        return
    for var in (C, T):
        g.add((var, RDF.type, S.Variable))
    g.add((K.BagianNenekSeperenamKolektifKandidat, RDF.type, OWL.Class))
    g.add((K.BagianNenekSeperenamKolektifKandidat, RDFS.comment,
           Literal('Sunan Tirmidzi 2027: dua nenek berbagi satu bagian 1/6; kandidat, bukan keputusan final. '+SOURCE_HADITH, lang='id')))

    def class_atom(klass, arg):
        node = BNode()
        g.add((node,RDF.type,S.ClassAtom))
        g.add((node,S.classPredicate,K[klass]))
        g.add((node,S.argument1,arg))
        return node

    def property_atom(kind, prop, arg1, arg2):
        node = BNode()
        g.add((node,RDF.type,kind))
        g.add((node,S.propertyPredicate,K[prop]))
        g.add((node,S.argument1,arg1))
        g.add((node,S.argument2,arg2))
        return node

    for label, grandma in (('WR51A_NenekIbuKolektifKandidat','NenekDariIbu'),
                          ('WR51B_NenekAyahKolektifKandidat','NenekDariAyah')):
        rule = URIRef('urn:hikmah:rule:'+label)
        body = [class_atom('KasusWarisan',C),
            property_atom(S.IndividualPropertyAtom,'memilikiKerabatKandidat',C,T),
            class_atom(grandma,T),
            property_atom(S.DatavaluedPropertyAtom,'hidupSaatPewarisWafat',T,Literal(True,datatype=XSD.boolean)),
            property_atom(S.DatavaluedPropertyAtom,'hubunganKeluargaTerverifikasi',T,Literal(True,datatype=XSD.boolean)),
            property_atom(S.DatavaluedPropertyAtom,'faktaSilsilahLengkap',C,Literal(True,datatype=XSD.boolean)),
            property_atom(S.DatavaluedPropertyAtom,'ibuHidup',C,Literal(False,datatype=XSD.boolean)),
            property_atom(S.DatavaluedPropertyAtom,'jumlahNenekPenerimaLayak',C,Literal(2,datatype=XSD.integer)),
            property_atom(S.DatavaluedPropertyAtom,'kondisiNenekSudahDiverifikasi',C,Literal(True,datatype=XSD.boolean))]
        head = class_atom('BagianNenekSeperenamKolektifKandidat',T)
        body_list, head_list = BNode(),BNode()
        Collection(g,body_list,body)
        Collection(g,head_list,[head])
        g.add((rule,RDF.type,S.Imp))
        g.add((rule,RDFS.label,Literal(label)))
        g.add((rule,RDFS.comment,Literal(SOURCE_HADITH,datatype=XSD.anyURI)))
        g.add((rule,S.body,body_list))
        g.add((rule,S.head,head_list))
    g.serialize(SOURCE,format='xml')
    print(f'Added 2 collective *candidate* rules; {len(g)} triples')


if __name__ == '__main__':
    main()
