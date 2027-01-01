import copy
import unittest
from datetime import datetime, timedelta, timezone
from career_agent.cli import demo_rows
from career_agent.profile import DEFAULT_PROFILE, validate_profile
from career_agent.screening import qualify

NOW = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)

def job(**changes):
    row = demo_rows(NOW)[0]
    row.update(changes)
    return row

class ScreeningTests(unittest.TestCase):
    def decision(self, profile=None, fx=None, **changes):
        return qualify(job(**changes), profile or DEFAULT_PROFILE, fx, NOW)

    def test_verified_fixture_meets_rules(self):
        self.assertEqual(self.decision()['status'], 'qualified')

    def test_four_tracks(self):
        expected = ['market_intelligence', 'applied_ai', 'b2b_lead', 'automation']
        for row, track in zip(demo_rows(NOW), expected):
            with self.subTest(track=track):
                self.assertIn(track, qualify(row, DEFAULT_PROFILE, None, NOW)['tracks'])

    def test_review_boundaries(self):
        cases = [
            ({'salary_min':None}, 'salary_floor_unknown'), ({'tax_basis':'net'}, 'tax_basis_unconfirmed'),
            ({'fixed_base':None}, 'fixed_base_unknown'), ({'salary_period':'hourly'}, 'salary_period_unconfirmed'),
            ({'salary_period':'annual'}, 'monthly_payment_schedule_unknown'),
            ({'allowed_countries':None}, 'country_unknown'), ({'remote':None}, 'remote_unknown'),
            ({'checked_at':None}, 'availability_stale'),
            ({'checked_at':(NOW-timedelta(hours=49)).isoformat()}, 'availability_stale'),
            ({'checked_at':(NOW+timedelta(hours=1)).isoformat()}, 'availability_stale'),
            ({'availability_verified':False}, 'availability_unconfirmed'),
            ({'description_complete':False}, 'description_incomplete'),
            ({'published_at':None}, 'date_missing'), ({'date_kind':'updated'}, 'publication_unconfirmed'),
            ({'source_url':'javascript:alert(1)'}, 'direct_link_missing'),
            ({'source_status_conflict':True}, 'source_status_conflict'),
            ({'salary_min':2500, 'salary_max':5000}, 'salary_range_crosses_floor'),
            ({'salary_min':9000,'salary_max':1000}, 'invalid_salary_range'),
            ({'synthetic':True}, 'synthetic'),
            ({'description':'Market research with prospecting and phone calls.'}, 'outreach_unclear'),
        ]
        for changes, code in cases:
            with self.subTest(code=code):
                d = self.decision(**changes)
                self.assertEqual(d['status'], 'review')
                self.assertIn(code, {r['code'] for r in d['reasons']})

    def test_explicit_exclusions(self):
        cases = [
            ({'active':False}, 'archived'), ({'remote':False}, 'not_fully_remote'),
            ({'allowed_countries':['United States']}, 'country_excluded'),
            ({'salary_min':1000,'salary_max':2000}, 'salary_below_floor'),
            ({'description':'Research competitors. Cold calls are required.'}, 'cold_sales'),
            ({'description':'Research competitors. You must write production code in Python.'}, 'programming_required'),
            ({'description':'Research competitors. Excellent coding skills required.'}, 'programming_required'),
            ({'description':'Research AI and design coding tasks for model evaluation.'}, 'programming_required'),
            ({'description':'Market research with strong Python programming skills for writing tests.'}, 'programming_required'),
            ({'description':'Market research unpaid internship.'}, 'unpaid'),
            ({'description':'Market research. No guaranteed hours.'}, 'no_fixed_guarantee'),
            ({'description':'Market research talent pool for future projects.'}, 'talent_pool'),
            ({'expires_at':NOW.isoformat()}, 'expired'),
            ({'published_at':(NOW-timedelta(days=30,seconds=1)).isoformat()}, 'too_old'),
            ({'title':'Office Receptionist'}, 'role_mismatch'),
            ({'description':'Research markets. Canada-only.' ,'allowed_countries':['United States']}, 'country_excluded'),
            ({'description':'Research markets. US-only.'}, 'text_location_conflict'),
        ]
        for changes, code in cases:
            with self.subTest(code=code):
                d = self.decision(**changes)
                self.assertEqual(d['status'], 'excluded')
                self.assertIn(code, {r['code'] for r in d['reasons']})

    def test_exact_date_and_salary_thresholds(self):
        self.assertEqual(self.decision(salary_min=3000, published_at=(NOW-timedelta(days=30)).isoformat())['status'], 'qualified')
        self.assertEqual(self.decision(published_at=(NOW-timedelta(days=7)).isoformat())['freshness_band'], 'priority')

    def test_configured_country_is_used(self):
        p = dict(DEFAULT_PROFILE, country='Germany', country_aliases=['DE'])
        self.assertEqual(self.decision(profile=p, allowed_countries=['Germany'], description='Research markets. Must be based in Germany.')['status'], 'qualified')
        self.assertEqual(self.decision(description='Research markets. Must be based in Canada.')['status'], 'qualified')

    def test_timezone_requires_configuration(self):
        self.assertEqual(self.decision(timezone_offsets=[-5])['status'], 'review')
        p = dict(DEFAULT_PROFILE, utc_offset=-5)
        self.assertEqual(self.decision(profile=p, timezone_offsets=[-5])['status'], 'qualified')
        self.assertEqual(self.decision(profile=p, timezone_offsets=[2])['status'], 'excluded')

    def test_net_profile_never_estimates_taxes(self):
        p = dict(DEFAULT_PROFILE, tax_basis='net')
        self.assertEqual(self.decision(profile=p)['status'], 'review')
        self.assertEqual(self.decision(profile=p,tax_basis='net')['status'], 'qualified')

    def test_fx_conversion_and_freshness(self):
        fx = dict(base_currency='USD', date=NOW.isoformat(), rates={'EUR':1.1})
        d = self.decision(fx=fx,currency='EUR')
        self.assertEqual(d['monthly_base'],4620)
        for updates in ({'date':'2020-01-01'},{'base_currency':'CAD'},{'rates':{'EUR':0}},{'rates':{'EUR':-1}},{'rates':{'EUR':float('nan')}}):
            with self.subTest(updates=updates):
                self.assertEqual(self.decision(fx=dict(fx, **updates),currency='EUR')['status'], 'review')

    def test_annual_requires_equal_installments(self):
        self.assertEqual(self.decision(salary_min=60000,salary_max=72000,salary_period='annual',payments_per_year=12)['monthly_base'], 5000)

    def test_negated_sales_and_coding_are_allowed(self):
        self.assertEqual(self.decision(description='Research markets. No cold calls. No coding required.')['status'], 'qualified')

    def test_invalid_profile(self):
        for changes in ({'currency':'US'},{'minimum_monthly':-1},{'strong_monthly':1},{'utc_offset':99},{'max_days':1},{'country_aliases':'CA'},{'country':''},{'unknown':True},{'max_days':float('inf')}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_profile(dict(DEFAULT_PROFILE,**changes))

if __name__ == '__main__': unittest.main()
