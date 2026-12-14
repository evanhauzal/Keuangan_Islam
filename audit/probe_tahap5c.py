"""Reproduce live Jena evidence for the limited explicit jumhur-radd case."""
import json
import uuid
from pathlib import Path

from rdflib import Graph, Literal, URIRef, XSD

from engine.jena_service import JenaService, KBR
from engine.warisan import K, build_individual_facts, calculate_inheritance
from tests.test_tahap5c import fixture


def main():
    service = JenaService()
    data = fixture()
    uri = 'urn:hikmah:case:' + uuid.uuid4().hex
    case = URIRef(uri)
    try:
        service.insert_facts(build_individual_facts(data, uri))
        before = service.get_inferences(uri)
        fixed = {r['class']: {'code': r.get('code'), 'fraction':
                 f"{r.get('pembilang')}/{r.get('penyebut')}",
                 'source': r.get('kodeAyat')} for r in before
                 if r['class'] in {KBR+'BagianIstriSeperdelapan', KBR+'BagianAnakPerempuanTunggal'}}
        second = Graph()
        for prop, value, dtype in ((K.bagianTetapSelesai, True, XSD.boolean),
                                   (K.pembilangBagianTetap, 5, XSD.nonNegativeInteger),
                                   (K.penyebutBagianTetap, 8, XSD.nonNegativeInteger)):
            second.add((case, prop, Literal(value, datatype=dtype)))
        service.insert_facts(second)
        rows = service.get_inferences(uri)
        decisions = list({row['class']: {key: row.get(key) for key in ('class','decisionType','decisionStatus',
                     'decisionPolicy','groupId','dasarHukumFikih','rujukanKebijakan','code')}
                     for row in rows if row.get('class') in {
                     KBR+'RaddJumhurFinal5C', KBR+'PenerimaRaddAnakPerempuan',
                     KBR+'PasanganIstriTidakMenerimaRadd5C'}}.values())
        absent_ashabah = service.execute_query(
            f'ASK {{ <{uri}> a <{KBR}TidakAdaAshabahTercakup> }}')['boolean']
        marker = service.execute_query(
            f'ASK {{ <{uri}> a <{KBR}KasusRaddJumhurTertutup5C> }}')['boolean']
    finally:
        service.delete_case(uri)
    cleanup = not service.execute_query(f'ASK {{ <{uri}> ?p ?o }}')['boolean']
    result = calculate_inheritance(data, service)
    report = {'asserted_policy': data['kebijakan_hukum'], 'fixed': fixed,
              'verified_closed_case': marker, 'no_in_scope_ashabah': absent_ashabah,
              'jena_decisions': decisions, 'output': {'status': result['status'],
              'method': result.get('metode_pembagian'),
              'individual': result.get('pembagian_individual'),
              'groups': result.get('pembagian'), 'trace': result.get('decisions')},
              'cleanup': cleanup and not service.execute_query(
                  f'ASK {{ <{result["case_uri"]}> ?p ?o }}')['boolean']}
    target = Path(__file__).resolve().parent.parent / 'hasil_uji' / 'audit' / 'TAHAP5C_LIVE_SPARQL.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'{report["output"]["status"]} / {len(decisions)} decision rows / cleanup={report["cleanup"]}: {target}')


if __name__ == '__main__':
    main()
