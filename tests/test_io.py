import copy
import json
import pathlib
import sqlite3
import tempfile
import unittest
from datetime import timedelta
from unittest.mock import patch
from career_agent.core import deduplicate, aliases_for, JobStore, canonical_url
from career_agent.cli import csv_safe, validate_jobs, write_run, main
from career_agent.dashboard import encode_payload
from test_screening import NOW, job, DEFAULT_PROFILE

class IOTests(unittest.TestCase):
    def test_tracking_removed(self):
        self.assertEqual(canonical_url('https://example.org/jobs/a?utm_source=x&b=2'), 'https://example.org/jobs/a?b=2')

    def test_credentials_and_scripts_rejected(self):
        for url in ('javascript:alert(1)', 'https://user:pass@example.org/jobs/1', 'file:///secret'):
            with self.subTest(url=url), self.assertRaises(ValueError): validate_jobs([job(source_url=url)])

    def test_missing_ids_do_not_merge_unrelated_urls(self):
        rows = [job(source_id=None, source_url='https://example.org/jobs/'+str(i), application_url=None) for i in (1,2)]
        self.assertEqual(len(deduplicate(rows)),2)

    def test_no_identity_fails_cleanly(self):
        with self.assertRaises(ValueError): deduplicate([job(source_id=None,source_url=None,application_url=None)])

    def test_same_link_coalesces_and_retains_sources(self):
        rows = deduplicate([job(), job(source='other',source_id='other')])
        self.assertEqual(len(rows),1)
        self.assertEqual(len(rows[0]['origins']),2)

    def test_conflicting_status_becomes_unknown(self):
        row = deduplicate([job(),job(source='other',active=False)])[0]
        self.assertTrue(row['source_status_conflict'])
        self.assertIsNone(row['active'])

    def test_similar_title_is_flagged_not_merged(self):
        rows = deduplicate([job(),job(source_id='2',source_url='https://example.org/jobs/2',application_url=None)])
        self.assertEqual(len(rows),2)
        self.assertTrue(rows[0]['possible_duplicate_keys'])

    def test_sqlite_repeated_runs_preserve_identity(self):
        with tempfile.TemporaryDirectory() as tmp, JobStore(pathlib.Path(tmp)/'store.sqlite') as store:
            store.save('first',deduplicate([job()]))
            store.save('second',deduplicate([job(source='new-feed')]))
            self.assertEqual(store.count(),1)
            self.assertEqual(len(store.current('second')[0]['origins']),2)

    def test_html_script_breakout_is_inert(self):
        payload={'title':'</script><script>alert(1)</script>'}
        encoded=encode_payload(payload)
        self.assertNotIn('<',encoded)
        self.assertEqual(json.loads(encoded),payload)

    def test_csv_formula_injection(self):
        for value in ('=1+1','  @SUM(1)','+cmd','-1','\t=cmd'):
            self.assertTrue(csv_safe(value).startswith("'"))
        self.assertEqual(csv_safe('Research Analyst'),'Research Analyst')

    def test_existing_output_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileExistsError): write_run([job()],DEFAULT_PROFILE,None,NOW,tmp)

    def test_full_offline_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=pathlib.Path(tmp)/'demo'
            self.assertEqual(main(['demo','--output',str(out)]),0)
            report=json.loads((out/'results.json').read_text(encoding='utf-8'))
            self.assertTrue(report['demo']); self.assertEqual(len(report['jobs']),12)
            self.assertEqual(set(p.name for p in out.iterdir()), {'index.html','jobs.csv','jobs.sqlite','results.json'})
            self.assertIn('FICTIONAL DEMO',(out/'index.html').read_text(encoding='utf-8'))

    def test_imported_type_errors(self):
        for row in ({'title':[]},job(allowed_countries='US'),job(timezone_offsets=[{}])):
            with self.assertRaises(ValueError): validate_jobs([row])

    def test_demo_label_survives_json_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            report=write_run([job()],DEFAULT_PROFILE,None,NOW,pathlib.Path(tmp)/'out')
            self.assertTrue(report['demo'])

    def test_mixed_demo_and_real_input_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(ValueError):
            write_run([job(),job(is_demo=False,source_id='real',source_url='https://example.org/jobs/real',application_url=None)],DEFAULT_PROFILE,None,NOW,pathlib.Path(tmp)/'out')

if __name__ == '__main__': unittest.main()
