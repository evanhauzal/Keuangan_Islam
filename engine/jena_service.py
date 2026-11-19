"""Klien SPARQL lokal; tidak melakukan inferensi di Python."""
import base64
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from rdflib import Graph, URIRef

CASE_PATTERN = re.compile(r"urn:hikmah:case:[0-9a-f]{32}\Z")
KBR = "http://kbr.quran.expert/ontology#"


class JenaError(Exception):
    """Operasi atau respons Fuseki gagal."""


class JenaConnectionError(JenaError):
    """Fuseki tidak dapat dihubungi."""


class JenaService:
    def __init__(self, base_url=None):
        self.base_url = (base_url or os.getenv('FUSEKI_URL', 'http://127.0.0.1:3032/hikmah')).rstrip('/')
        password = os.getenv('FUSEKI_ADMIN_PASSWORD', 'hikmah-local-only')
        self.auth = 'Basic ' + base64.b64encode(f'admin:{password}'.encode()).decode()

    def _request(self, endpoint, **params):
        headers = {'Accept': 'application/sparql-results+json'}
        if endpoint == 'update':
            headers['Authorization'] = self.auth
        request = Request(f'{self.base_url}/{endpoint}', data=urlencode(params).encode(), headers=headers)
        try:
            with urlopen(request, timeout=30) as response:
                return response.read().decode('utf-8')
        except HTTPError as exc:
            raise JenaError(f'Fuseki {endpoint}: {exc}') from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise JenaConnectionError(f'Fuseki {endpoint}: {exc}') from exc

    def execute_query(self, query):
        try:
            return json.loads(self._request('query', query=query))
        except (ValueError, KeyError) as exc:
            raise JenaError(f'Respons SPARQL tidak valid: {exc}') from exc

    def execute_update(self, update):
        return self._request('update', update=update)

    def check_connection(self):
        return bool(self.execute_query('ASK {}')['boolean'])

    def insert_facts(self, triples):
        if not isinstance(triples, Graph):
            raise TypeError('Fakta harus berupa RDFLib Graph')
        self.execute_update('INSERT DATA {\n' + triples.serialize(format='nt') + '\n}')

    def get_inferences(self, case_uri):
        self._validate_case(case_uri)
        subject = URIRef(case_uri).n3()
        query = f'''PREFIX k: <{KBR}>
        SELECT DISTINCT ?class ?code ?ketentuan ?kodeAyat ?teksArab ?terjemahan WHERE {{
          {subject} a ?class .
          OPTIONAL {{ ?class k:kodeAturan ?code ; k:ketentuan ?ketentuan ; k:didukungOleh ?ayat .
                     ?ayat k:kodeAyat ?kodeAyat ; k:teksArab ?teksArab ; k:terjemahanIndo ?terjemahan . }}
        }} ORDER BY ?class ?kodeAyat'''
        return [{key: value['value'] for key, value in row.items()}
                for row in self.execute_query(query)['results']['bindings']]

    @staticmethod
    def _validate_case(case_uri):
        if not isinstance(case_uri, str) or not CASE_PATTERN.fullmatch(case_uri):
            raise ValueError('URI kasus tidak valid')

    def delete_case(self, case_uri):
        self._validate_case(case_uri)
        # Exact UUID-owned URI prefix, never ontology URIs or another case.
        prefix = URIRef(case_uri).n3()
        self.execute_update(f'''DELETE {{ ?s ?p ?o }} WHERE {{
          ?s ?p ?o . FILTER (?s = {prefix} || STRSTARTS(STR(?s), CONCAT(STR({prefix}), ":")))
        }}''')
