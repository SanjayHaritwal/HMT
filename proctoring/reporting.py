#reporting.py
from __future__ import annotations
from typing import Dict, List, Tuple
from collections import defaultdict
import html, os, json

SEV_ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}

def _esc(x) -> str:
    return html.escape(str(x))

def _sev_badge(s: str) -> str:
    cls = {"low":"sev-low","medium":"sev-medium","high":"sev-high","critical":"sev-critical"}.get(s,"")
    return f'<span class="badge {cls}">{_esc(s.upper())}</span>' if cls else "-"

BASE_CSS = """
*{box-sizing:border-box}
body{font-family:system-ui,-apple-system,Segoe UI,Roboto;margin:0;background:#1e1e1e;color:#e5e5e5}
.wrap{max-width:1100px;margin:24px auto;padding:0 12px}
.card{background:#2a2a2a;border:1px solid #333;border-radius:12px;box-shadow:0 1px 2px rgba(0,0,0,.6);margin-bottom:16px}
.hdr{padding:18px 20px;border-bottom:1px solid #444}.hdr h1{margin:0;font-size:22px;color:#f0f0f0}
.sec{padding:16px 20px}
table{width:100%;border-collapse:collapse}
th,td{padding:10px 8px;border-bottom:1px solid #444;text-align:left}
th{font-size:13px;letter-spacing:.02em;color:#f9f9f9;background:#333}
.kv td:first-child{width:42%;color:#bbb}
.badge{display:inline-block;padding:2px 8px;border-radius:999px;font-size:12px;border:1px solid #555}
.sev-low{background:#1e3a5f;color:#60a5fa}
.sev-medium{background:#5f370e;color:#f6ad55}
.sev-high{background:#742a2a;color:#fca5a5}
.sev-critical{background:#7f1d1d;color:#fecaca;font-weight:600}
ul{margin:8px 0 0 18px}
code{background:#333;padding:2px 6px;border-radius:6px;color:#f0f0f0}
small{color:#999}
"""

def _tables_from_report(report: Dict):
    summary = report.get("proctoring_summary", {})
    stats   = report.get("technical_statistics", {})
    vsum    = stats.get("violation_summary", {})
    vb      = dict(report.get("violation_analysis", {}).get("violation_breakdown", {}))
    events  = report.get("detailed_events", [])
    audio   = report.get("detection_summary", {}).get("audio_vad", {}) or {}

    # merge frame-based totals as violations if no event was logged
    frame_to_event = {
        "no_face_violations": "no_face_detected",
        "multiple_face_violations": "multiple_faces",
        "excessive_movement_violations": "excessive_movement",
        "phone_detection_violations": "phone_detected",
        "background_person_violations": "background_person",
    }
    for k, v in vsum.items():
        if v > 0:
            etype = frame_to_event.get(k)
            if etype and etype not in vb:
                vb[etype] = v  # show it with count=v frames

    # audio-only violations
    if audio.get("speech_no_face_frames", 0) > 0 and "speech_no_mouth_motion" not in vb:
        vb["speech_no_mouth_motion"] = audio["speech_no_face_frames"]
    if audio.get("lip_sync_suspect_frames", 0) > 0 and "lip_sync_suspect" not in vb:
        vb["lip_sync_suspect"] = audio["lip_sync_suspect_frames"]

    # factors
    factors: List[Tuple[str, str]] = [
        ("Verdict", summary.get("verdict", "")),
        ("Suspicion score", f"{summary.get('suspicion_score', 0)}/100"),
        ("Duration", summary.get("monitoring_duration", "")),
        ("Frames analyzed", stats.get("total_frames_processed", 0)),
        ("Face visibility", summary.get("face_visibility_rate", "0%")),
        ("Attention rate", summary.get("attention_rate", "0%")),
        ("Session locked", summary.get("session_locked", False)),
        ("Termination reason", summary.get("termination_reason", "-")),
        ("Phone detections (frames)", vsum.get("phone_detection_violations", 0)),
        ("No-face frames", vsum.get("no_face_violations", 0)),
        ("Multiple-face frames", vsum.get("multiple_face_violations", 0)),
        ("Excessive movement", vsum.get("excessive_movement_violations", 0)),
        ("Background persons", vsum.get("background_person_violations", 0)),
        ("Speech no mouth motion", audio.get("speech_no_face_frames", 0)),
        ("Lip-sync suspects", audio.get("lip_sync_suspect_frames", 0)),
    ]

    # highest severity by type
    sev_by_type = defaultdict(lambda: defaultdict(int))
    for e in events:
        sev_by_type[e["event_type"]][e["severity"]] += 1

    viol_summary_rows: List[Tuple[str, int, str]] = []
    for etype, count in sorted(vb.items(), key=lambda x: x[1], reverse=True):
        sev_counts = sev_by_type.get(etype, {})
        highest = max(sev_counts.keys(), key=lambda k: SEV_ORDER.get(k, -1)) if sev_counts else "low"
        viol_summary_rows.append((etype, count, highest))

    log_rows = [{
        "ts": e["timestamp"],
        "sev": e["severity"],
        "type": e["event_type"],
        "desc": e.get("description", ""),
        "meta": e.get("metadata", {})
    } for e in events]

    return factors, viol_summary_rows, log_rows, report.get("recommendations", [])


def render_summary_html(report: Dict) -> str:
    factors, viol_summary_rows, _log_rows, recs = _tables_from_report(report)
    fac_rows = "\n".join(f"<tr><td>{_esc(k)}</td><td><b>{_esc(v)}</b></td></tr>" for k,v in factors)
    vs_rows = "\n".join(f"<tr><td><code>{_esc(ty)}</code></td><td>{cnt}</td><td>{_sev_badge(sev)}</td></tr>"
                        for ty,cnt,sev in viol_summary_rows) or "<tr><td colspan='3'>None.</td></tr>"
    rec_li = "\n".join(f"<li>{_esc(x)}</li>" for x in recs) or "<li>No major issues detected.</li>"

    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Proctoring Report</title><style>{BASE_CSS}</style></head>
<body><div class="wrap">
  <div class="card"><div class="hdr"><h1>Proctoring Report</h1></div>
    <div class="sec">
      <table class="kv"><thead><tr><th>Factor</th><th>Result</th></tr></thead><tbody>{fac_rows}</tbody></table>
    </div>
  </div>
  <div class="card"><div class="hdr"><h1>Violations</h1></div>
    <div class="sec">
      <h3>Summary</h3>
      <table><thead><tr><th>Type</th><th>Count</th><th>Highest level</th></tr></thead><tbody>{vs_rows}</tbody></table>
    </div>
  </div>
  <div class="card"><div class="hdr"><h1>Recommendations</h1></div>
    <div class="sec"><ul>{rec_li}</ul></div>
  </div>
</div></body></html>"""

def render_log_html(report: Dict) -> str:
    _factors, _vs, log_rows, _recs = _tables_from_report(report)
    if not log_rows:
        tbody = "<tr><td colspan='5'>No events.</td></tr>"
    else:
        tbody = "\n".join(
            f"<tr><td>{_esc(r['ts'])}</td><td>{_sev_badge(r['sev'])}</td>"
            f"<td><code>{_esc(r['type'])}</code></td><td>{_esc(r['desc'])}</td>"
            f"<td><small>{_esc(json.dumps(r['meta'])[:180])}</small></td></tr>"
            for r in log_rows
        )
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Proctoring Events</title><style>{BASE_CSS}</style></head>
<body><div class="wrap">
  <div class="card"><div class="hdr"><h1>Detailed Event Log</h1></div>
    <div class="sec">
      <table>
        <thead><tr><th>Time</th><th>Level</th><th>Type</th><th>Description</th><th>Meta</th></tr></thead>
        <tbody>{tbody}</tbody>
      </table>
    </div>
  </div>
</div></body></html>"""

def save_html_report(report: Dict, out_dir: str) -> Dict[str, str]:
    summary_html = render_summary_html(report)
    events_html  = render_log_html(report)
    summary_path = os.path.join(out_dir, "proctoring_report.html")
    events_path  = os.path.join(out_dir, "proctoring_events.html")
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(summary_html)
    with open(events_path, "w", encoding="utf-8") as f:
        f.write(events_html)
    return {"summary_path": summary_path, "events_path": events_path}
