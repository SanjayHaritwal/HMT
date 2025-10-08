#gradio_integration.py
from __future__ import annotations
import os, json
import gradio as gr
from datetime import datetime
from typing import Dict, List
from .core import VideoProctoringEngine
from .reporting import save_html_report, render_summary_html, render_log_html

def _toast_html(events: List[Dict]) -> str:
    if not events:
        return ""
    sev_color = {"low":"#3b82f6","medium":"#f59e0b","high":"#ef4444","critical":"#dc2626"}
    sev_icon  = {"low":"ℹ️","medium":"⚠️","high":"🚨","critical":"🔴"}
    blocks = []
    for e in events[-5:]:
        c = sev_color.get(e.get("severity",""), "#6b7280")
        ic = sev_icon.get(e.get("severity",""), "📋")
        ts = e.get("timestamp","")
        et = e.get("event_type","")
        desc = e.get("description","")
        blocks.append(
            f"""<div style="border-left:4px solid {c};background:#fff;border-radius:8px;box-shadow:0 4px 12px rgba(0,0,0,.12);margin:8px;padding:10px 12px">
                   <div style="display:flex;justify-content:space-between;align-items:center">
                      <div><span>{ic}</span> <b>{e.get("severity","").upper()}</b></div>
                      <small style="color:#6b7280">{ts}</small>
                   </div>
                   <div style="color:#374151;margin-top:6px"><code>{et}</code>: {desc}</div>
                 </div>"""
        )
    return f'<div style="position:fixed;top:12px;right:12px;z-index:1000;width:360px">{ "".join(blocks) }</div>'

class GradioVideoProctoringInterface:
    def __init__(self, default_sensitivity: str = "medium"):
        self.default_sensitivity = default_sensitivity

    def create_panel(self):
        with gr.Group():
            gr.HTML("""
            <script>
            (function(){
                function root(){const app=document.querySelector('gradio-app');return app&&app.shadowRoot?app.shadowRoot:document;}
                function emit(kind){
                    const el=root().querySelector('#tab-event-input');
                    if(!el) return;
                    el.value = JSON.stringify({type:kind, timestamp:new Date().toISOString()});
                    el.dispatchEvent(new Event('input', {bubbles:true}));
                }
                document.addEventListener('visibilitychange', ()=>emit(document.hidden?'tab_hidden':'tab_visible'));
                window.addEventListener('blur',  ()=>emit('window_blur'));
                window.addEventListener('focus', ()=>emit('window_focus'));
            })();
            </script>
            """)
            gr.Markdown("### Video Proctoring")
            with gr.Row():
                cam = gr.Image(
                    sources=["webcam"],
                    streaming=True,
                    webcam_options=gr.WebcamOptions(mirror=True),
                    label="Your Camera",
                    height=280
                )
                overlay = gr.Image(label="Live Analysis", height=280)
            with gr.Row():
                mic = gr.Audio(sources=["microphone"], streaming=True, label="Microphone", type="numpy")
            status = gr.Markdown("Proctoring idle")
            counts = gr.JSON(label="Live counts")
            toast = gr.HTML("")
            engine_state = gr.State(None)
            session_locked = gr.State(False)
            last_report = gr.State(None)
            paths_state = gr.State({"summary_path":"", "events_path":""})
            sensitivity = gr.Radio(choices=["lenient","medium","strict"], value=self.default_sensitivity,
                                   label="Sensitivity")
            start_btn = gr.Button("Start Proctoring", variant="primary")
            stop_btn = gr.Button("Stop Proctoring", variant="secondary", interactive=False)
            session_dir_tb = gr.Textbox(label="Session Directory", interactive=False)
            tab_event_input = gr.Textbox(visible=False, elem_id="tab-event-input")

            # Report UI
            report_summary_html = gr.HTML(label="Final Report", visible=False)
            with gr.Row():
                show_log_btn = gr.Button("Show Detailed Events", variant="secondary", visible=False)
                hide_log_btn = gr.Button("Hide Detailed Events", variant="secondary", visible=False)
            report_log_html = gr.HTML(label="Detailed Events", visible=False)
            report_download = gr.File(label="Download HTML Report", visible=False)

        def _mk_session_dir():
            ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            sd = os.path.join("reports", f"session_{ts}")
            os.makedirs(sd, exist_ok=True)
            return sd

        def start(sens: str):
            sdir = _mk_session_dir()
            engine = VideoProctoringEngine(session_dir=sdir, sensitivity=sens)
            return (engine, gr.update(interactive=False), gr.update(interactive=True), sdir, "Proctoring running",
                    False, "", None, {"summary_path":"", "events_path":""},
                    gr.update(visible=False), gr.update(visible=False), gr.update(visible=False))

        def stop(engine: VideoProctoringEngine | None):
            if not engine:
                return (None, "No active session", {}, "", None, {"summary_path":"", "events_path":""},
                        gr.update(visible=False), gr.update(visible=False), gr.update(visible=False))
            rep = engine.finalize(include_events=False)  # <-- hide events in summary
            paths = save_html_report(rep, engine.session_dir)  # still writes both summary and events HTML
            summary_html = render_summary_html(rep)
            return (None,
                    f"Stopped. Report → {paths['summary_path']}",
                    {},
                    _toast_html(rep.get("detailed_events", [])[-5:]),
                    rep,
                    paths,
                    gr.update(value=summary_html, visible=True),
                    gr.update(visible=True),   # Show Detailed Events button
                    gr.update(visible=False),  # Hide Detailed Events button
                    gr.update(value=paths["summary_path"], visible=True))


        def stream_video(frame, engine: VideoProctoringEngine | None, locked: bool):
            if engine is None or frame is None:
                return None, "Engine not started", {}, ""
            ov, st, cnt = engine.process_frame(frame)
            if engine.session_locked or locked:
                st = f"Session terminated by policy: {engine.termination_reason or 'unknown'}"
            return ov, st, cnt, _toast_html(engine.pop_recent_events())

        def stream_audio(audio, engine: VideoProctoringEngine | None, locked: bool):
            if engine is None or audio is None or locked:
                return ""
            try:
                engine.process_audio_chunk(audio)
            except Exception:
                pass
            return _toast_html(engine.pop_recent_events())

        def on_tab_event(ev_json: str, engine: VideoProctoringEngine | None, locked: bool):
            if not engine or not ev_json:
                return locked, ""
            try:
                data = json.loads(ev_json)
            except Exception:
                return locked, ""
            engine.record_tab_event(str(data.get("type","")))
            t = _toast_html(engine.pop_recent_events())
            if engine.session_locked:
                return True, t
            return False, t

        def show_log(rep: Dict, paths: Dict[str,str]):
            if not rep:
                return gr.update(visible=False), gr.update(visible=False), gr.update(visible=False)
            # load full events from file even if summary hid them
            events_path = (paths or {}).get("events_path", "")
            try:
                if events_path and os.path.exists(events_path):
                    with open(events_path, "r", encoding="utf-8") as f:
                        events = json.load(f)
                    rep_full = dict(rep)
                    rep_full["detailed_events"] = events
                    html = render_log_html(rep_full)
                else:
                    html = render_log_html(rep)
            except Exception:
                html = render_log_html(rep)
            return gr.update(value=html, visible=True), gr.update(visible=False), gr.update(visible=True)


        def hide_log():
            return gr.update(visible=False), gr.update(visible=True), gr.update(visible=False)

        start_btn.click(
            start,
            inputs=[sensitivity],
            outputs=[engine_state, start_btn, stop_btn, session_dir_tb, status,
                     session_locked, toast, last_report, paths_state,
                     report_summary_html, show_log_btn, report_download]
        )

        stop_btn.click(
            stop,
            inputs=[engine_state],
            outputs=[engine_state, status, counts, toast, last_report, paths_state,
                     report_summary_html, show_log_btn, hide_log_btn, report_download]
        )

        cam.stream(
            stream_video,
            inputs=[cam, engine_state, session_locked],
            outputs=[overlay, status, counts, toast],
            concurrency_limit=1
        )

        mic.stream(
            stream_audio,
            inputs=[mic, engine_state, session_locked],
            outputs=[toast],
            concurrency_limit=3
        )

        tab_event_input.change(
            on_tab_event,
            inputs=[tab_event_input, engine_state, session_locked],
            outputs=[session_locked, toast]
        )

        show_log_btn.click(
            show_log,
            inputs=[last_report, paths_state],
            outputs=[report_log_html, show_log_btn, hide_log_btn]
        )
        hide_log_btn.click(
            hide_log,
            inputs=[],
            outputs=[report_log_html, show_log_btn, hide_log_btn]
        )

        return {
            "cam": cam, "mic": mic, "overlay": overlay, "status": status, "counts": counts,
            "toast": toast, "engine_state": engine_state, "start_btn": start_btn, "stop_btn": stop_btn,
            "sensitivity": sensitivity, "session_dir_tb": session_dir_tb,
            "report_summary_html": report_summary_html, "report_log_html": report_log_html,
            "report_download": report_download, "show_log_btn": show_log_btn, "hide_log_btn": hide_log_btn
        }
