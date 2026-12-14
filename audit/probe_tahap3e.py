"""Capture actual Fuseki case/relative SPARQL decisions and UUID cleanup."""
import json
import uuid
from pathlib import Path

from engine.jena_service import JenaService, KBR
from engine.warisan import build_individual_facts, calculate_inheritance
from tests.test_tahap3e import balanced


def main():
    service=JenaService()
    evidence=[]
    for lines in (('nenek_dari_ibu',),('nenek_dari_ayah',),
                  ('nenek_dari_ibu','nenek_dari_ayah'),()):
        data=balanced(lines)
        uri='urn:hikmah:case:'+uuid.uuid4().hex
        try:
            service.insert_facts(build_individual_facts(data,uri))
            case=[{k:v for k,v in r.items() if k in ('class','dasarHukumKHI','rujukanKebijakan','statusValidasiKebijakan')}
                  for r in service.get_inferences(uri)
                  if r.get('class')==KBR+'KasusSaudaraNenekSeimbangFinal']
            individual=[{k:v for k,v in r.items() if k in ('relative','class','code','pembilang','penyebut','role','source','reference','status')}
                        for r in service.get_relative_decisions(uri) if r.get('status')=='FINAL_TERBATAS']
        finally:
            service.delete_case(uri)
        result=calculate_inheritance(data,service)
        evidence.append({'grandmothers':list(lines),'case_marker':case,'decisions':individual,
                         'status':result['status'],'nominal':result.get('pembagian_individual'),
                         'cleanup_ask':service.execute_query(f'ASK {{ <{uri}> ?p ?o }}')['boolean'],
                         'product_cleanup_ask':service.execute_query(f'ASK {{ <{result["case_uri"]}> ?p ?o }}')['boolean']})
    path=Path(__file__).resolve().parent.parent / 'hasil_uji' / 'audit' / 'TAHAP3E_LIVE_SPARQL.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(evidence,indent=2,ensure_ascii=False),encoding='utf-8')
    print(path)


if __name__=='__main__':main()
