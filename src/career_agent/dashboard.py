"""Build a self-contained report: no server, CDN, telemetry or remote assets."""
import json
from importlib.resources import files

def encode_payload(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')

def render(payload):
    static = files('career_agent').joinpath('static')
    template = static.joinpath('index.html').read_text(encoding='utf-8')
    return template.replace('/*STYLE*/', static.joinpath('app.css').read_text(encoding='utf-8')).replace('/*DATA*/', encode_payload(payload)).replace('/*APP*/', static.joinpath('app.js').read_text(encoding='utf-8'))
