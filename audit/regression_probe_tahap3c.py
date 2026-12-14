"""Read-only diagnostic except UUID-scoped temporary facts; never decides entitlement.

Records every Jena-inferred WR class and optional fixed-share stage for the
historical regression fixtures. All inserted UUIDs are deleted in finally.
"""
import json
import uuid
from pathlib import Path
from fractions import Fraction

from rdflib import Graph, Literal, URIRef, XSD
from engine.jena_service import JenaService, KBR
from engine.warisan import build_rdf_facts, K
from tests.test_warisan import IntegrationLanjutan


def probe(service=None):
    service = service or JenaService()
    results = []
    cases = IntegrationLanjutan()
    # Values below are diagnostic sums of explicitly inferred fractions, not
    # a new decision policy. Stages lacking a verified sum remain stage-one.
    sums = {1: Fraction(1, 3), 2: Fraction(2, 3), 3: Fraction(1, 2),
            4: Fraction(2, 3), 5: Fraction(5, 8), 6: Fraction(2, 3),
            7: Fraction(15, 12), 8: Fraction(2, 3)}
    for number in range(1, 9):
        data, uri = cases.case(number), 'urn:hikmah:case:' + uuid.uuid4().hex
        case = URIRef(uri)
        try:
            service.insert_facts(build_rdf_facts(data, uri, extended=True))
            first = [r for r in service.get_inferences(uri) if r.get('code', '').startswith('WR')
                     or r.get('class', '').rsplit('#', 1)[-1] in ('KasusUmariyatainKHI', 'RaddKHI193TanpaPasangan')]
            fraction = sums[number]
            graph = Graph()
            graph.add((case, K.bagianTetapSelesai, Literal(True, datatype=XSD.boolean)))
            graph.add((case, K.pembilangBagianTetap, Literal(fraction.numerator, datatype=XSD.nonNegativeInteger)))
            graph.add((case, K.penyebutBagianTetap, Literal(fraction.denominator, datatype=XSD.nonNegativeInteger)))
            service.insert_facts(graph)
            second = [r for r in service.get_inferences(uri) if r.get('code', '').startswith('WR')
                      or r.get('class', '').rsplit('#', 1)[-1] in ('KasusUmariyatainKHI', 'RaddKHI193TanpaPasangan')]
            def described(row):
                return (row.get('code') or row.get('dasarHukumKHI') or 'NO_CODE') + ':' + row['class'][len(KBR):]
            results.append({'case': number, 'facts': data['keluarga'], 'fixed_diagnostic': str(fraction),
                            'stage1': sorted({described(r) for r in first}),
                            'stage2_new': sorted({described(r) for r in second} - {described(r) for r in first})})
        finally:
            service.delete_case(uri)
            if service.execute_query(f'ASK {{ {case.n3()} ?p ?o }}')['boolean']:
                raise RuntimeError(f'UUID {uri} belum dibersihkan')
    return results


if __name__ == '__main__':
    output = Path(__file__).resolve().parent.parent / 'hasil_uji' / 'audit' / 'TAHAP3C_REGRESSION_LIVE.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(probe(), indent=2, ensure_ascii=False), encoding='utf-8')
    print(output)
