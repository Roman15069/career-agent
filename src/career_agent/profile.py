"""Explicit, portable policy configuration. No tax or immigration advice."""
import copy
import math

DEFAULT_PROFILE = {
    'country': 'Canada', 'country_aliases': ['CA'], 'utc_offset': None,
    'currency': 'USD', 'tax_basis': 'gross',
    'minimum_monthly': 3000, 'preferred_monthly': 4000, 'strong_monthly': 5000,
    'priority_days': 7, 'max_days': 30, 'fx_max_age_days': 7,
    'verification_max_hours': 48,
}

def validate_profile(value):
    if not isinstance(value, dict):
        raise ValueError('Profile must be a JSON object')
    unknown = set(value) - set(DEFAULT_PROFILE)
    if unknown:
        raise ValueError('Unknown profile keys: ' + ', '.join(sorted(unknown)))
    result = copy.deepcopy(DEFAULT_PROFILE)
    result.update(value)
    if not isinstance(result['country'], str) or not result['country'].strip():
        raise ValueError('country must be a nonempty name')
    aliases = result['country_aliases']
    if not isinstance(aliases, list) or any(not isinstance(x, str) or not x.strip() for x in aliases):
        raise ValueError('country_aliases must be a list of nonempty strings')
    if not isinstance(result['currency'], str) or not result['currency'].isascii() or not result['currency'].isalpha() or len(result['currency']) != 3:
        raise ValueError('currency must be a three-letter code')
    result['currency'] = result['currency'].upper()
    if result['tax_basis'] not in ('net', 'gross'):
        raise ValueError('tax_basis must be net or gross')
    for key in ('minimum_monthly', 'preferred_monthly', 'strong_monthly', 'priority_days', 'max_days', 'fx_max_age_days', 'verification_max_hours'):
        v = result[key]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
            raise ValueError(key + ' must be a positive finite number')
    if not result['minimum_monthly'] <= result['preferred_monthly'] <= result['strong_monthly']:
        raise ValueError('Salary thresholds must be ordered')
    if result['priority_days'] > result['max_days']:
        raise ValueError('priority_days must be <= max_days')
    v = result['utc_offset']
    if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not -12 <= v <= 14):
        raise ValueError('utc_offset must be null or between -12 and 14')
    return result
