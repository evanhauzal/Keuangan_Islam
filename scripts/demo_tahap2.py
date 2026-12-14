"""Live SPARQL evidence: WR44 positive/negative and teardown, no materialization."""
import json
import uuid

from engine.jena_service import JenaService, KBR
from engine.warisan import build_individual_facts
from tests.test_tahap2 import sample


def main():
    service = JenaService()
    for enabled in (True, False):
        case = 'urn:hikmah:case:' + uuid.uuid4().hex
        data = sample()
        if not enabled:
            del data['fakta_kasus']['kondisiNenekSudahDiverifikasi']
        try:
            service.insert_facts(build_individual_facts(data, case))
            query = f'''PREFIX k: <{KBR}>
            SELECT DISTINCT ?relative ?class WHERE {{
              <{case}> k:memilikiKerabatKandidat ?relative .
              ?relative a ?class . FILTER (?class = k:BagianNenekSeperenamKandidat)
            }}'''
            bindings = service.execute_query(query)['results']['bindings']
            print(json.dumps({'condition_verified': enabled, 'query': query,
                              'bindings': bindings}, indent=2))
        finally:
            service.delete_case(case)
        gone = service.execute_query(f'ASK {{ <{case}> ?p ?o }}')['boolean']
        print(json.dumps({'case':case,'exists_after_cleanup':gone}))
        if gone:
            raise RuntimeError('Cleanup failed')


if __name__ == '__main__':
    main()
