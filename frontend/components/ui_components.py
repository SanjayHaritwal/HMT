"""
UI Components for AHP Humility Interview Assistant.

This module provides reusable Gradio components with consistent styling
matching the screenshot design (dark theme with orange accents).
"""

import gradio as gr
from typing import Dict, List, Optional


def create_header() -> gr.HTML:
    """
    Create the application header with dark gradient background.

    Returns:
        gr.HTML: Header component with title and subtitle
    """
    header_html = """
    <div class="app-header">
        <h1><� AHP Humility Interview Assistant</h1>
        <p>AI-powered interview analysis system for humility assessment</p>
    </div>
    """
    return gr.HTML(header_html)


def create_voice_selector() -> tuple:
    """
    Create voice selection components for ElevenLabs TTS.

    Returns:
        tuple: (voice_dropdown, custom_voice_id, info_message)
    """
    # Common ElevenLabs voices
    voices = [
        ("Rachel - Calm Female", "21m00Tcm4TlvDq8ikWAM"),
        ("Drew - Well-rounded Male", "29vD33N1CtxCmqQRPOHJ"),
        ("Clyde - Middle-aged Male", "2EiwWnXFnvU5JabPnv8n"),
        ("Paul - Conversational Male", "5Q0t7uMcjvnagumLfvZi"),
        ("Domi - Strong Female", "AZnzlk1XvdvUeBnXmlld"),
        ("Dave - British Male", "CYw3kZ02Hs0563khs1Fj"),
        ("Fin - Mature Male", "D38z5RcWu1voky8WS1ja"),
        ("Sarah - Soft Female", "EXAVITQu4vr4xnSDxMaL"),
        ("Antoni - Young Male", "ErXwobaYiN019PkySvjV"),
        ("Thomas - Mature American", "GBv7mTt0atIp3Br8iCZE"),
        ("Custom Voice ID", "custom")
    ]

    voice_dropdown = gr.Dropdown(
        choices=voices,
        value="21m00Tcm4TlvDq8ikWAM",
        label="<� Select Voice",
        info="Choose a voice for reading questions aloud"
    )

    custom_voice_id = gr.Textbox(
        label="Custom Voice ID",
        placeholder="Enter custom ElevenLabs voice ID",
        visible=False,
        info="Only visible if 'Custom Voice ID' is selected above"
    )

    info_message = gr.Markdown(
        """
        **9 TTS Configuration:**
        - Set `ELEVEN_API_KEY` in `.env` to enable ElevenLabs TTS
        - Without API key, questions will be displayed as text only
        - Get your API key from [ElevenLabs Dashboard](https://elevenlabs.io)
        """,
        visible=True
    )

    return voice_dropdown, custom_voice_id, info_message


def create_interview_panel() -> tuple:
    """
    Create the main interview control panel.

    Returns:
        tuple: (candidate_name, start_btn, stop_btn, next_btn)
    """
    with gr.Column(elem_classes=["interview-panel"]) as panel:
        gr.Markdown("### =� Interview Controls", elem_classes=["panel-header"])

        candidate_name = gr.Textbox(
            label="Candidate Name",
            placeholder="Enter candidate's full name",
            value="",
            max_lines=1
        )

        with gr.Row():
            start_btn = gr.Button(
                "� Start Interview",
                variant="primary",
                elem_classes=["start-interview-btn", "orange-button"],
                size="lg"
            )

        with gr.Row():
            stop_btn = gr.Button(
                "� Stop Recording",
                variant="secondary",
                elem_classes=["stop-recording-btn"],
                visible=False
            )

        with gr.Row():
            next_btn = gr.Button(
                "� Next Question",
                variant="secondary",
                elem_classes=["next-question-btn"],
                visible=False
            )

    return candidate_name, start_btn, stop_btn, next_btn


def create_progress_panel() -> tuple:
    """
    Create the live progress display panel.

    Returns:
        tuple: (progress_display, cumulative_score, factor_table, transcript_area)
    """
    with gr.Column(elem_classes=["progress-panel"]) as panel:
        gr.Markdown("### =� Live Progress", elem_classes=["panel-header"])

        # Progress summary
        progress_display = gr.Markdown(
            "**Status:** Not Started",
            elem_classes=["text-center"]
        )

        # Cumulative score (large display)
        cumulative_score = gr.HTML(
            """
            <div class="cumulative-score progress-display">
                <div style="color: #9CA3AF; font-size: 14px; font-weight: 400;">Overall Humility Score</div>
                <div style="margin-top: 8px;">--</div>
            </div>
            """,
            elem_classes=["cumulative-score"]
        )

        # Factor scores table
        gr.Markdown("#### Factor Scores")
        factor_table = gr.HTML(
            """
            <table class="factor-table score-table">
                <thead>
                    <tr>
                        <th>Factor</th>
                        <th>Score</th>
                        <th>Confidence</th>
                        <th>Evidence</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td colspan="4" style="text-align: center; color: #9CA3AF;">No data yet</td>
                    </tr>
                </tbody>
            </table>
            """
        )

        # Generated transcript
        gr.Markdown("#### Live Transcript")
        transcript_area = gr.Textbox(
            label="",
            placeholder="Transcript will appear here as you speak...",
            lines=6,
            max_lines=10,
            interactive=False
        )

    return progress_display, cumulative_score, factor_table, transcript_area


def create_question_display() -> tuple:
    """
    Create the question display component with audio player.

    Returns:
        tuple: (question_box, audio_player)
    """
    with gr.Column(elem_classes=["question-box"]) as panel:
        question_box = gr.Markdown(
            """
            ### Question 1

            Click "Start Interview" to begin.
            """,
            elem_classes=["question-box"]
        )

        audio_player = gr.Audio(
            label="🔊 Question Audio (TTS)",
            type="filepath",
            visible=False,
            elem_classes=["audio-player"],
            autoplay=True
        )

    return question_box, audio_player


def create_download_section() -> tuple:
    """
    Create the download section with three cards for PDF, HTML, and Audio.

    Returns:
        tuple: (pdf_file, html_file, audio_zip, download_status)
    """
    with gr.Column(elem_classes=["download-section"]) as panel:
        gr.Markdown("### =� Download Reports", elem_classes=["panel-header"])

        with gr.Row():
            # PDF Report Card
            with gr.Column(elem_classes=["download-card"]):
                gr.HTML(
                    """
                    <div class="icon">=�</div>
                    <h4>PDF Report</h4>
                    """
                )
                pdf_file = gr.File(
                    label="",
                    type="filepath",
                    interactive=False
                )
                pdf_btn = gr.Button(
                    "Generate PDF",
                    size="sm",
                    elem_classes=["orange-button"]
                )

            # HTML Report Card
            with gr.Column(elem_classes=["download-card"]):
                gr.HTML(
                    """
                    <div class="icon"><</div>
                    <h4>HTML Report</h4>
                    """
                )
                html_file = gr.File(
                    label="",
                    type="filepath",
                    interactive=False
                )
                html_btn = gr.Button(
                    "Generate HTML",
                    size="sm",
                    elem_classes=["orange-button"]
                )

            # Audio ZIP Card
            with gr.Column(elem_classes=["download-card"]):
                gr.HTML(
                    """
                    <div class="icon"><�</div>
                    <h4>Audio Files</h4>
                    """
                )
                audio_zip = gr.File(
                    label="",
                    type="filepath",
                    interactive=False
                )
                audio_btn = gr.Button(
                    "Package Audio",
                    size="sm",
                    elem_classes=["orange-button"]
                )

        download_status = gr.Markdown("", visible=False)

    return pdf_file, html_file, audio_zip, download_status, pdf_btn, html_btn, audio_btn


def create_recording_interface() -> tuple:
    """
    Create the microphone recording interface.

    Returns:
        tuple: (recording_area, record_btn, upload_area)
    """
    with gr.Column(elem_classes=["microphone-interface"]) as panel:
        gr.Markdown("### <� Your Response")

        recording_area = gr.Audio(
            label="",
            type="filepath",
            source="microphone",
            elem_classes=["audio-player"]
        )

        gr.Markdown("**OR**")

        upload_area = gr.Audio(
            label="Upload pre-recorded audio",
            type="filepath",
            source="upload",
            elem_classes=["audio-player"]
        )

        record_btn = gr.Button(
            "=4 Record",
            elem_classes=["record-btn"],
            visible=True
        )

    return recording_area, record_btn, upload_area


def format_factor_scores_table(cumulative_scores: Dict) -> str:
    """
    Format cumulative factor scores as HTML table.

    Args:
        cumulative_scores: Dictionary of factor scores

    Returns:
        str: HTML table string
    """
    if not cumulative_scores:
        return """
        <table class="factor-table score-table">
            <thead>
                <tr>
                    <th>Factor</th>
                    <th>Score</th>
                    <th>Confidence</th>
                    <th>Evidence</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td colspan="4" style="text-align: center; color: #9CA3AF;">No data yet</td>
                </tr>
            </tbody>
        </table>
        """

    rows = []
    for factor, scores in cumulative_scores.items():
        factor_name = factor.replace('_', ' ').title()
        avg_score = scores.get('average_score', 0)
        avg_conf = scores.get('average_confidence', 0)
        evidence_count = scores.get('total_evidence', 0)

        # Color code scores
        if avg_score >= 7:
            score_color = "#10B981"  # green
        elif avg_score >= 5:
            score_color = "#FBBF24"  # yellow
        else:
            score_color = "#EF4444"  # red

        rows.append(f"""
            <tr>
                <td>{factor_name}</td>
                <td style="color: {score_color}; font-weight: 600;">{avg_score:.1f}</td>
                <td>{avg_conf:.0%}</td>
                <td>{evidence_count}</td>
            </tr>
        """)

    return f"""
    <table class="factor-table score-table">
        <thead>
            <tr>
                <th>Factor</th>
                <th>Score</th>
                <th>Confidence</th>
                <th>Evidence</th>
            </tr>
        </thead>
        <tbody>
            {''.join(rows)}
        </tbody>
    </table>
    """


def format_cumulative_score_display(overall_score: float) -> str:
    """
    Format the overall cumulative score display.

    Args:
        overall_score: Overall humility score (0-10)

    Returns:
        str: HTML string for score display
    """
    # Color code the score
    if overall_score >= 7:
        color = "#10B981"  # green
        label = "Excellent"
    elif overall_score >= 5:
        color = "#FBBF24"  # yellow
        label = "Good"
    else:
        color = "#EF4444"  # red
        label = "Needs Improvement"

    return f"""
    <div class="cumulative-score progress-display">
        <div style="color: #9CA3AF; font-size: 14px; font-weight: 400;">Overall Humility Score</div>
        <div style="margin-top: 8px; color: {color};">{overall_score:.1f}/10</div>
        <div style="font-size: 14px; color: {color}; margin-top: 4px;">{label}</div>
    </div>
    """


def create_status_badge(status: str) -> str:
    """
    Create a status badge HTML.

    Args:
        status: Status text (active, completed, etc.)

    Returns:
        str: HTML badge
    """
    badge_class = "badge-success" if status == "active" else "badge-warning"

    return f"""
    <span class="badge {badge_class}">{status.upper()}</span>
    """
