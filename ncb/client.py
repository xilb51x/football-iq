#!/usr/bin/env python3
"""Minimal NoCodeBackend client for BOX-side Football IQ jobs (not for Notte: Notte blocks `os`; Notte functions
take ncb_api_key / ncb_instance as run inputs instead — see code/notte/_shared/helpers.py).

Config comes ONLY from the environment (never hard-code, never commit, never print):
    NOCODEBACKEND_API_KEY   NCB secret key for the DEDICATED football instance (CTO provisions it)
    NCB_INSTANCE            NCB instance id
API conventions (same as the trading-system Notte functions): base https://api.nocodebackend.com,
GET /read/<table>?Instance=..&page=..&limit<=500 (metadata.hasMore), POST /create/<table>,
PUT /update/<table>/<id>, DELETE /delete/<table>/<id>, header Authorization: Bearer <key>.
[VERIFY] the `page` query parameter name on the football instance with one read before the first sync."""
import os, time, json
import requests

BASE = "https://api.nocodebackend.com"
PAGE = 500
TEXT_MAX = 60000


class NCB:
    def __init__(self, key=None, instance=None, dry=False):
        self.key = key if key is not None else os.environ.get("NOCODEBACKEND_API_KEY", "")
        self.instance = instance if instance is not None else os.environ.get("NCB_INSTANCE", "")
        self.dry = dry
        self.calls = 0
        if not dry and not (self.key and self.instance):
            raise SystemExit("NCB: set NOCODEBACKEND_API_KEY and NCB_INSTANCE in the environment (values are never printed)")

    def _req(self, method, path, params=None, body=None):
        p = {"Instance": self.instance}
        p.update(params or {})
        for attempt in range(4):
            self.calls += 1
            r = requests.request(method, BASE + path, params=p, json=body, timeout=30,
                                 headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(2 * (attempt + 1)); continue
            if r.status_code >= 400:
                raise RuntimeError(f"ncb {method} {path} {r.status_code}: {r.text[:300]}")
            return r.json() if r.text.strip() else {}
        raise RuntimeError(f"ncb {method} {path}: retries exhausted")

    @staticmethod
    def rows(res):
        if isinstance(res, dict):
            for k in ("data", "rows", "records"):
                if isinstance(res.get(k), list):
                    return res[k]
        return res if isinstance(res, list) else []

    def read_all(self, table, filters=None, max_pages=200):
        out, page = [], 1
        filters = filters or {}
        while page <= max_pages:
            res = self._req("GET", f"/read/{table}", dict(filters, page=page, limit=PAGE))
            out += [r for r in self.rows(res) if all(str(r.get(k)) == str(v) for k, v in filters.items())]
            if not (isinstance(res, dict) and (res.get("metadata") or {}).get("hasMore")):
                break
            page += 1
        return out

    def index(self, table, key):
        """{key value: NCB id} for the whole table (one paged read; used by the sync to avoid one GET per row)."""
        return {str(r.get(key)): r.get("id") for r in self.read_all(table) if r.get(key) is not None}

    def upsert(self, table, key, record, idx=None):
        if self.dry:
            return "dry"
        rid = (idx or {}).get(str(record[key])) if idx is not None else None
        if rid is None and idx is None:
            found = self.read_all(table, {key: record[key]}, max_pages=2)
            rid = found[-1].get("id") if found else None
        if rid is not None:
            self._req("PUT", f"/update/{table}/{rid}", body=record); return "updated"
        self._req("POST", f"/create/{table}", body=record); return "created"

    def bulk_create(self, table, records, chunk=500):
        """POST /bulk/create/<table> in chunks of <= 500 (NCB limit). Returns (sent, failed). Dry mode sends nothing."""
        sent = failed = 0
        for i in range(0, len(records), chunk):
            part = records[i:i + chunk]
            if self.dry:
                sent += len(part); continue
            res = self._req("POST", f"/bulk/create/{table}", body={"records": part})
            bad = 0
            if isinstance(res, dict):
                summ = res.get("summary") or {}
                bad = int(summ.get("failed") or summ.get("failures") or 0)
            sent += len(part) - bad; failed += bad
        return sent, failed
