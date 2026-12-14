"""Idempotently add KHI 185's predeceased-parent premise to WR52's body."""
from rdflib import BNode, Graph, Literal, Namespace, RDF, RDFS, URIRef, XSD
from rdflib.collection import Collection
from audit.add_tahap3d_replacement_review import SOURCE, S, K, P


def main():
    ontology = Graph().parse(SOURCE)
    rule = next((r for r in ontology.subjects(RDF.type,S.Imp)
                 if str(ontology.value(r,RDFS.label)) == 'WR52_PenggantiGarisPutriKHI185Review'), None)
    if not rule:
        raise ValueError('WR52 absent; OWL unchanged')
    body = ontology.value(rule,S.body)
    prior = list(Collection(ontology,body))
    if any(ontology.value(a,S.propertyPredicate) == K.hidupSaatPewarisWafat
           and ontology.value(a,S.argument1) == P for a in prior):
        print('WR52 already checks deceased parent')
        return
    atom = BNode()
    ontology.add((atom,RDF.type,S.DatavaluedPropertyAtom))
    ontology.add((atom,S.propertyPredicate,K.hidupSaatPewarisWafat))
    ontology.add((atom,S.argument1,P))
    ontology.add((atom,S.argument2,Literal(False,datatype=XSD.boolean)))
    Collection(ontology,body).clear()
    Collection(ontology,body,prior+[atom])
    ontology.serialize(SOURCE,format='xml')
    print(f'WR52 requires predeceased mother; {len(ontology)} triples')


if __name__=='__main__':
    main()
