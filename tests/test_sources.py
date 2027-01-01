import json
import pathlib
import tempfile
import types
import unittest
from unittest.mock import patch
from career_agent.sources import fetch, normalize, NoRedirect, MAX_BYTES
from career_agent.cli import live_fetch
from test_screening import NOW

class Response:
    status=200
    def __init__(self,body): self.body=body
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def read(self,n): return self.body[:n]

class SourceTests(unittest.TestCase):
    def test_source_shapes(self):
        inputs = {
            'remotive':{'jobs':[dict(id=1,title='Market Research Specialist',company_name='Example',url='https://example.org/jobs/1',description='Research markets',candidate_required_location='Worldwide',publication_date=NOW.isoformat())]},
            'arbeitnow':{'data':[dict(slug='one',title='Market Research Specialist',company_name='Example',url='https://example.org/jobs/1',description='Research markets',remote=True,location='Germany',created_at=NOW.timestamp())]},
            'jobicy':{'jobs':[dict(id=1,jobTitle='Market Research Specialist',companyName='Example',url='https://example.org/jobs/1',jobDescription='Research markets',jobGeo='USA',pubDate=NOW.isoformat(),salaryMin=5000,salaryCurrency='USD')]},
        }
        for source,payload in inputs.items():
            with self.subTest(source=source):
                row=normalize(source,payload,NOW)[0]
                self.assertEqual(row['source'],source)
                self.assertFalse(row['availability_verified'])
                self.assertIsNone(row['active'])
                self.assertEqual(row['application_url'],row['source_url'])

    def test_unexpected_schema_is_not_success(self):
        with self.assertRaises(ValueError): normalize('jobicy',{'error':'blocked'},NOW)

    def test_unsupported_url_cannot_be_fetched(self):
        with self.assertRaises(ValueError): fetch('https://localhost/private')

    def test_no_redirects(self):
        self.assertIsNone(NoRedirect().redirect_request(None,None,302,'redirect',{},'https://example.org'))

    def test_bounded_response(self):
        opener=types.SimpleNamespace(open=lambda *a,**k:Response(b'x'*(MAX_BYTES+1)))
        with self.assertRaises(ValueError): fetch('jobicy',opener)

    def test_fetch_uses_one_get_and_no_auth(self):
        calls=[]
        def open_(req,timeout):
            calls.append((req,timeout));return Response(b'{"jobs":[]}')
        self.assertEqual(fetch('jobicy',types.SimpleNamespace(open=open_)),{'jobs':[]})
        self.assertEqual(len(calls),1)
        self.assertEqual(calls[0][0].get_method(),'GET')
        self.assertNotIn('Authorization',dict(calls[0][0].header_items()))
        self.assertEqual(calls[0][1],20)

    def test_terms_and_cooldown_before_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            args=types.SimpleNamespace(source='jobicy',output=str(pathlib.Path(tmp)/'out'),accept_source_terms=False)
            with self.assertRaises(ValueError): live_fetch(args,NOW)
            args.accept_source_terms=True
            with patch('career_agent.cli.fetch',return_value={'jobs':[]}) as mocked:
                self.assertEqual(live_fetch(args,NOW),[])
                with self.assertRaises(ValueError): live_fetch(args,NOW)
                self.assertEqual(mocked.call_count,1)

    def test_429_is_not_retried(self):
        import urllib.error
        count=[]
        def open_(*a,**k):
            count.append(1);raise urllib.error.HTTPError('https://jobicy.com/api/jobs',429,'limited',{},None)
        with self.assertRaises(urllib.error.HTTPError):fetch('jobicy',types.SimpleNamespace(open=open_))
        self.assertEqual(len(count),1)

if __name__ == '__main__': unittest.main()
