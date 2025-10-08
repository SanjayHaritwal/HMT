from __future__ import annotations
import os
import gradio as gr
from proctoring.gradio_integration import GradioVideoProctoringInterface

if __name__ == "__main__":
    os.makedirs("reports", exist_ok=True)
    ui = GradioVideoProctoringInterface(default_sensitivity="medium")
    with gr.Blocks(title="Video Proctoring", theme=gr.themes.Soft()) as app:
        ui.create_panel()
    app.launch(server_name="localhost", server_port=7860, share=False, show_api=False, debug=False)
