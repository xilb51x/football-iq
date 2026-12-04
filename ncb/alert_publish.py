#!/usr/bin/env python3
"""One football NCB load_log row when a publish/refresh fails.

The live Netlify slate is not touched by this script. Keys come from the environment
(NOCODEBACKEND_API_KEY, NCB_INSTANCE) and are never printed. If those are unset, the
red GitHub Actions run is the alert and this exits 0.
"""
import datetime as dt, json, os, sys, zoneinfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def main():
    reason = os.environ.get('IN_ALERT') or (sys.argv[1] if len(sys.argv) > 1 else 'publish failed')
    reason = str(reason)[:500]
    instance = os.environ.get('NCB_INSTANCE', '')
    key = os.environ.get('NOCODEBACKEND_API_KEY', '')
    print(f'FOOTBALL ALERT: {reason}; previous published slate kept')
    if not key or not instance:
        print('NCB env not set; alert is the red workflow run only')
        return 0
    if 'football' not in instance.lower():
        print('FAIL NCB_INSTANCE is not the football instance; alert not written')
        return 0
    try:
        from client import NCB
    except Exception as exc:
        print(f'NCB client unavailable ({type(exc).__name__}); alert is the red workflow run only')
        return 0
    ts = dt.datetime.now(zoneinfo.ZoneInfo('America/New_York')).replace(microsecond=0).isoformat()
    rec = {'ts_et': ts, 'tbl': 'gh:publish-alert', 'mode': 'auto', 'n': 1,
           'note': json.dumps({'alert': reason, 'kept_previous_slate': True})}
    if os.environ.get('DRY'):
        print('DRY would write load_log gh:publish-alert')
        return 0
    NCB()._req('POST', '/create/load_log', body=rec)
    print('alert row written to NCB load_log (gh:publish-alert)')
    return 0

if __name__ == '__main__':
    sys.exit(main())
