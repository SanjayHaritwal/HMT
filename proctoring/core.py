

#core.py
from __future__ import annotations
import os, cv2, time, json, math, struct
import numpy as np
from dataclasses import dataclass, asdict
from datetime import datetime
from collections import deque, defaultdict
from typing import Dict, List, Optional, Tuple

import mediapipe as mp
import webrtcvad

try:
    from ultralytics import YOLO
except Exception:
    YOLO = None


@dataclass
class ProctoringEvent:
    timestamp: str
    event_type: str
    severity: str
    description: str
    confidence: float
    metadata: dict


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _parse_iso(iso: str) -> float:
    try:
        return datetime.fromisoformat(iso).timestamp()
    except Exception:
        return 0.0


class VideoProctoringEngine:
    """
    Video + audio proctoring.
    Adds:
      - YOLO phone detection (with evidence crops)
      - Head pose + gaze
      - Mic VAD baseline and A/V consistency
      - Lip-sync suspicion (mouth motion without speech)
      - Tab policy: warn then terminate
    """
    def __init__(self,
                 session_dir: str,
                 face_conf_threshold: float = 0.7,
                 eye_dev_thr: float = 0.30,
                 move_thr: float = 50.0,
                 suspicious_window_s: int = 5,
                 sensitivity: str = "medium",
                 use_yolo_phone: bool = True,
                 yolo_model_path: Optional[str] = None,
                 tab_policy: Optional[Dict] = None,
                 save_evidence: bool = True):
        os.makedirs(session_dir, exist_ok=True)
        ev_dir = os.path.join(session_dir, "evidence"); os.makedirs(ev_dir, exist_ok=True)

        self.audio_speech_frames = 0
        self.audio_speech_no_face_frames = 0
        self.lip_sync_suspect_frames = 0

        self.total_no_face_frames = 0
        self.total_multi_face_frames = 0
        self.total_looking_away_frames = 0
        self.total_excessive_movement_frames = 0
        self.total_phone_frames = 0
        self.total_background_person_frames = 0

        self.session_dir = session_dir
        self.evidence_dir = ev_dir
        self.face_conf_threshold = face_conf_threshold
        self.eye_deviation_threshold = eye_dev_thr
        self.movement_threshold = move_thr
        self.suspicious_activity_window = suspicious_window_s
        self.sensitivity = sensitivity
        self.save_evidence = save_evidence
        self.tab_policy = tab_policy or {"warn_after": 1, "terminate_after": 3}

        # MediaPipe
        self.mp_fd = mp.solutions.face_detection.FaceDetection(model_selection=1,
                                                               min_detection_confidence=face_conf_threshold)
        self.mp_fm = mp.solutions.face_mesh.FaceMesh(static_image_mode=False,
                                                     max_num_faces=5,
                                                     refine_landmarks=True,
                                                     min_detection_confidence=face_conf_threshold,
                                                     min_tracking_confidence=0.5)
        self.mp_pose = mp.solutions.pose.Pose(static_image_mode=False,
                                              model_complexity=1,
                                              smooth_landmarks=True,
                                              min_detection_confidence=0.5,
                                              min_tracking_confidence=0.5)
        self.mp_hands = mp.solutions.hands.Hands(static_image_mode=False,
                                                 max_num_hands=2,
                                                 min_detection_confidence=0.5,
                                                 min_tracking_confidence=0.5)

        # YOLO
        self.yolo = None
        self.yolo_phone_cls_ids: List[int] = []
        if use_yolo_phone and YOLO is not None:
            try:
                model_path = yolo_model_path or os.getenv("YOLO_PHONE_MODEL", "yolov8n.pt")
                self.yolo = YOLO(model_path)
                names = self.yolo.model.names if hasattr(self.yolo, "model") else self.yolo.names
                self.yolo_phone_cls_ids = [i for i, n in names.items() if "phone" in n.lower()]
            except Exception:
                self.yolo = None
                self.yolo_phone_cls_ids = []

        # Audio VAD
        self.vad = webrtcvad.Vad(2)            # 0..3; higher = more aggressive
        self.audio_sr = 16000
        self.audio_activity = deque(maxlen=800)   # (t, bool) 20ms frames => up to ~16s
        self.audio_energy = deque(maxlen=800)     # (t, float) normalized energy

        # Visual mouth motion
        self.mouth_motion_hist = deque(maxlen=360)  # ~12s at 30fps
        self._prev_mar = None
        self._prev_mar_t = None

        # State
        self.frame_idx = 0
        self.events_log: List[ProctoringEvent] = []
        self._recent_events = deque(maxlen=20)
        self.previous_pose: Optional[List[Tuple[float,float,float]]] = None
        self.eye_positions = deque(maxlen=60)
        self.brightness_history = deque(maxlen=90)
        self.last_face_bbox_px: Optional[Tuple[int,int,int,int]] = None

        # Counters
        self.face_present_count = 0
        self.no_face_count = 0
        self.multiple_faces_count = 0
        self.looking_away_count = 0
        self.excessive_movement_count = 0
        self.phone_detection_count = 0
        self.background_person_count = 0
        self.tab_blur_count = 0
        self.tab_switch_count = 0

        # Audio counters
        self.audio_speech_frames = 0
        self.audio_speech_no_face_frames = 0
        self.lip_sync_suspect_frames = 0

        # Debounce / cooldown
        self._warned = {"gaze": False, "tab_first": False}
        self._cooldown = {"speech_nomouth": 0.0, "lip_sync": 0.0}

        # Session
        self.session_locked = False
        self.termination_reason: Optional[str] = None

        self.start_ts = time.time()

    # -------- public API ----------
    def process_frame(self, frame_rgb: np.ndarray) -> Tuple[np.ndarray, str, Dict]:
        self.frame_idx += 1
        h, w = frame_rgb.shape[:2]
        overlay = frame_rgb.copy()

        faces = self._analyze_face_presence(frame_rgb, w, h, overlay)
        self._analyze_head_pose(frame_rgb, w, h)
        self._analyze_eye_movement_and_mouth(frame_rgb, w, h)  # includes mouth motion
        self._analyze_body_movement(frame_rgb)
        self._analyze_hands_devices(frame_rgb, w, h, overlay)
        self._analyze_background_activity(frame_rgb)
        self._analyze_brightness(frame_rgb)

        # A/V consistency check every 15 frames
        if self.frame_idx % 15 == 0:
            self._evaluate_av_consistency()

        if self.frame_idx % 90 == 0:
            self._assess_suspicious_patterns()

        status = (f"Proctoring {'LOCKED' if self.session_locked else 'ON'} · "
                  f"Frame:{self.frame_idx} · Faces:{len(faces)} · Events:{len(self.events_log)}")
        cv2.putText(overlay, status, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,0,0), 2)

        if self.session_locked:
            cv2.putText(overlay, f"TERMINATED: {self.termination_reason or 'policy'}",
                        (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,255), 2)

        return overlay, status, self._live_counts()

    def process_audio_chunk(self, audio: np.ndarray | Tuple[int, np.ndarray] | Dict, sample_rate: Optional[int] = None):
        """Accepts (sr, np.ndarray) or dict{'sampling_rate','data'} or np.ndarray with optional sample_rate."""
        if audio is None:
            return
        sr, samples = self._parse_audio_input(audio, sample_rate)
        if samples is None or samples.size == 0:
            return
        pcm16 = self._to_mono16k_pcm(samples, sr)
        if not pcm16:
            return

        # webrtcvad expects 20ms frames at 16kHz => 320 samples => 640 bytes
        frame_bytes = 640
        now = time.time()
        for i in range(0, len(pcm16) - frame_bytes + 1, frame_bytes):
            chunk = pcm16[i:i+frame_bytes]
            speech = self.vad.is_speech(chunk, 16000)
            self.audio_activity.append((now, speech))
            if speech:
                self.audio_speech_frames += 1
            # energy proxy from PCM
            s = np.frombuffer(chunk, dtype=np.int16).astype(np.float32) / 32768.0
            eng = float(np.sqrt(np.mean(s*s)) if s.size else 0.0)
            self.audio_energy.append((now, eng))

        # opportunistic A/V check when audio comes in
        self._evaluate_av_consistency()

    def record_tab_event(self, kind: str):
        hidden_k = {
            "blur","hidden","tab_hidden","window_blur","visibility_hidden",
            "pagehide","freeze","focusout","heartbeat_hidden","raf_stall"
        }
        visible_k = {
            "focus","visible","tab_visible","window_focus","visibility_visible",
            "pageshow","resume","focusin","heartbeat_visible"
        }

        if kind in hidden_k:
            self.tab_blur_count += 1
            self.tab_switch_count += 1

        if self.tab_switch_count >= self.tab_policy.get("terminate_after", 3):
            if not self.session_locked:
                self._log("tab_switch_termination", "critical",
                          "Session terminated due to repeated tab switching.", 0.99,
                          {"count": self.tab_switch_count, "policy": self.tab_policy, "kind": kind})
            self.session_locked = True
            self.termination_reason = "repeated_tab_switch"
            return

        if self.tab_switch_count >= self.tab_policy.get("warn_after", 1) and not self._warned.get("tab_first", False):
            self._log("tab_switch_warning", "medium",
                      "Tab switched. Final warning. Further switches will terminate.", 0.9,
                      {"count": self.tab_switch_count, "policy": self.tab_policy, "kind": kind})
            self._warned["tab_first"] = True

        elif kind in visible_k:
            self._log("tab_returned", "low", "Tab focused again.", 0.4, {"count": self.tab_switch_count, "kind": kind})
        else:
            self._log("tab_event", "low", f"Tab event: {kind}", 0.4, {"kind": kind})

    def pop_recent_events(self, n: int = 5) -> List[Dict]:
        return [asdict(e) for e in list(self._recent_events)[-n:]]

    # change signatures:
    def finalize(self, include_events: bool = True) -> Dict:
        """
        include_events=False → omit 'detailed_events' from the returned/saved summary.
        Full event log is still saved separately to proctoring_events.json.
        """
        return self.generate_proctoring_report(include_events=include_events)

    def generate_proctoring_report(self, include_events: bool = True) -> Dict:
        stats = self.get_proctoring_statistics()
        events_full = [asdict(e) for e in self.events_log]
        critical_events = [e for e in events_full if e['severity'] == 'critical']
        high_events = [e for e in events_full if e['severity'] == 'high']
        medium_events = [e for e in events_full if e['severity'] == 'medium']
        recs = self._recommendations(stats, events_full)
        verdict = self._verdict(stats['suspicion_score'])

        detection_summary = {
            "phone_detections": {
                "total_frames": stats['violation_summary'].get("phone_detection_violations", 0),
            "gesture_fallback_used": int(self.yolo is None),
            "evidence_dir": os.path.relpath(self.evidence_dir, self.session_dir)
        },
        "face_tracking": {
            "no_face_violations": stats['violation_summary'].get("no_face_violations", 0),
            "multiple_face_violations": stats['violation_summary'].get("multiple_face_violations", 0),
            "presence_consistency": round(stats['face_presence_rate'], 1)
        },
        "behavioral_analysis": {
            "excessive_movement": stats['violation_summary'].get("excessive_movement_violations", 0),
            "looking_away_incidents": int(stats['looking_away_rate'] * stats['total_frames_processed'] / 100.0),
            "background_activity": stats['violation_summary'].get("background_person_violations", 0)
        },
        "audio_vad": {
            "speech_frames": self.audio_speech_frames,
            "speech_no_face_frames": self.audio_speech_no_face_frames,
            "lip_sync_suspect_frames": self.lip_sync_suspect_frames
        }
        }

    # Summary object
        report = {
        "proctoring_summary": {
            "monitoring_duration": f"{stats['monitoring_duration_seconds']:.1f} seconds",
            "suspicion_score": stats['suspicion_score'],
            "verdict": verdict,
            "face_visibility_rate": f"{stats['face_presence_rate']:.1f}%",
            "attention_rate": f"{100 - stats['looking_away_rate']:.1f}%",
            "total_frames_analyzed": stats['total_frames_processed'],
            "analysis_timestamp": datetime.now().isoformat(timespec="seconds"),
            "session_locked": self.session_locked,
            "termination_reason": self.termination_reason
        },
        "violation_analysis": {
            "total_violations": stats['total_events'],
            "critical_violations": len(critical_events),
            "high_violations": len(high_events),
            "medium_violations": len(medium_events),
            "violation_breakdown": stats['events_by_type']
        },
        "detection_summary": detection_summary,
        # Hide events in summary when include_events=False
        "detailed_events": events_full if include_events else [],
        "recommendations": recs,
        "technical_statistics": stats
        }

    # Always persist: summary and a separate full events log
        summary_path = os.path.join(self.session_dir, "proctoring_report.json")
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)

        events_path = os.path.join(self.session_dir, "proctoring_events.json")
        try:
            with open(events_path, "w", encoding="utf-8") as f:
                json.dump(events_full, f, indent=2)
        except Exception:
            pass

        return report



    def get_proctoring_statistics(self) -> Dict:
        total_frames = max(self.frame_idx, 1)
        dur_s = (time.time() - self.start_ts)
        events_by_type = defaultdict(int); events_by_sev = defaultdict(int)
        for e in self.events_log:
            events_by_type[e.event_type] += 1
            events_by_sev[e.severity] += 1
        face_presence_rate = (self.face_present_count / total_frames) * 100
        looking_away_rate = (self.total_looking_away_frames / total_frames) * 100  # use cumulative
        suspicion = self._suspicion_score()

        return {
            "monitoring_duration_seconds": dur_s,
            "total_frames_processed": self.frame_idx,
            "face_presence_rate": face_presence_rate,
            "looking_away_rate": looking_away_rate,
            "total_events": len(self.events_log),
            "events_by_type": dict(events_by_type),
            "events_by_severity": dict(events_by_sev),
            "suspicion_score": suspicion,
            "violation_summary": {
                "no_face_violations": self.total_no_face_frames,
                "multiple_face_violations": self.total_multi_face_frames,
                "excessive_movement_violations": self.total_excessive_movement_frames,
                "phone_detection_violations": self.total_phone_frames,
                "background_person_violations": self.total_background_person_frames,
                # audio totals included under detection_summary.audio_vad
            }
        }



    # -------- internals ----------
    def _log(self, etype, sev, desc, conf, meta=None):
        ev = ProctoringEvent(
            timestamp=_now_iso(),
            event_type=etype, severity=sev, description=desc,
            confidence=float(conf), metadata=meta or {}
        )
        self.events_log.append(ev)
        self._recent_events.append(ev)
        if len(self.events_log) > 2000:
            self.events_log[:] = self.events_log[-1000:]

    def _live_counts(self) -> Dict:
        return {
        "faces_present_frames": self.face_present_count,
        "no_face_frames": self.no_face_count,
        "multi_face_frames": self.multiple_faces_count,
        "looking_away_frames": self.looking_away_count,
        "excessive_movement_frames": self.excessive_movement_count,
        "phone_gesture_frames": self.phone_detection_count,
        "background_person_frames": self.background_person_count,
        "audio_speech_frames": self.audio_speech_frames,
        "audio_speech_no_face_frames": self.audio_speech_no_face_frames,
        "lip_sync_suspect_frames": self.lip_sync_suspect_frames,
        "session_locked": self.session_locked,
    }


    def _analyze_face_presence(self, rgb, w, h, overlay):
        res = self.mp_fd.process(rgb)
        faces = res.detections or []
        self.last_face_bbox_px = None

        if not faces:
            self.no_face_count += 1
            self.total_no_face_frames += 1          # <— cumulative
            self.face_present_count = max(0, self.face_present_count - 1)
            if self.no_face_count > 30:
                self._log("no_face_detected", "high", "Candidate not visible", 0.9,
                        {"duration_frames": self.no_face_count})
        else:
            self.face_present_count += 1
            self.no_face_count = 0
            mx_area = 0; primary_bb = None
            for d in faces:
                bb = d.location_data.relative_bounding_box
                x1, y1 = int(bb.xmin*w), int(bb.ymin*h)
                x2, y2 = int((bb.xmin+bb.width)*w), int((bb.ymin+bb.height)*h)
                area = max(1, (x2-x1)*(y2-y1))
                if area > mx_area:
                    mx_area = area; primary_bb = (x1,y1,x2,y2)
                cv2.rectangle(overlay, (x1,y1), (x2,y2), (0,255,0), 2)
            self.last_face_bbox_px = primary_bb

            if len(faces) > 1:
                self.multiple_faces_count += 1
                self.total_multi_face_frames += 1     # <— cumulative
                if self.multiple_faces_count > 15:
                    self._log("multiple_faces", "critical",
                            f"Multiple people detected: {len(faces)}", 0.95,
                            {"face_count": len(faces), "duration_frames": self.multiple_faces_count})
            else:
                self.multiple_faces_count = max(0, self.multiple_faces_count - 1)
        return faces


    def _analyze_eye_movement_and_mouth(self, rgb, w, h):
        res = self.mp_fm.process(rgb)
        tnow = time.time()
        if not res.multi_face_landmarks:
            self.mouth_motion_hist.append({"t": tnow, "mar": 0.0, "moving": 0.0, "face": 0})
            self._warned["gaze"] = False
            return

        lms = res.multi_face_landmarks[0].landmark
        left_outer, left_inner  = 33, 133
        right_inner, right_outer = 362, 263
        iris_left, iris_right = 473, 468

        def ratio(px, a, b):
            denom = max(1e-6, (b - a)); return (px - a) / denom

        lx0, lx1 = lms[left_outer].x,  lms[left_inner].x
        rx0, rx1 = lms[right_inner].x, lms[right_outer].x
        ilx, irx = lms[iris_left].x,   lms[iris_right].x
        gaze_h = (ratio(ilx, lx0, lx1) + ratio(irx, rx0, rx1)) / 2.0

        if self.sensitivity == "strict": lo, hi = 0.22, 0.78
        elif self.sensitivity == "lenient": lo, hi = 0.15, 0.85
        else: lo, hi = 0.18, 0.82

        if gaze_h < lo or gaze_h > hi:
            self.looking_away_count += 1
            self.total_looking_away_frames += 1       # <— cumulative
            if self.looking_away_count == 30 and not self._warned["gaze"]:
                self._log("gaze_warning", "medium", "Eyes off screen. Please focus back.", 0.8,
                        {"gaze_h": float(gaze_h)})
                self._warned["gaze"] = True
            if self.looking_away_count > 45:
                self._log("excessive_looking_away", "medium",
                        "Frequently looking away", 0.85,
                        {"gaze_h": float(gaze_h), "duration_frames": self.looking_away_count})
        else:
            self.looking_away_count = max(0, self.looking_away_count - 1)
            if self.looking_away_count == 0: self._warned["gaze"] = False

        # MAR / mouth motion (unchanged below, ensure it remains)
        L, R, U, D = 78, 308, 13, 14
        lx, ly = lms[L].x*w, lms[L].y*h
        rx, ry = lms[R].x*w, lms[R].y*h
        ux, uy = lms[U].x*w, lms[U].y*h
        dx, dy = lms[D].x*w, lms[D].y*h
        horiz = max(1e-3, math.hypot(rx - lx, ry - ly))
        vert  = math.hypot(dx - ux, dy - uy)
        mar = float(vert / horiz)
        moving = 0.0
        if self._prev_mar is not None and self._prev_mar_t is not None:
            dt = max(1e-3, tnow - self._prev_mar_t)
            vel = abs(mar - self._prev_mar) / dt
            moving = 1.0 if (vel > 0.15) or (mar > 0.5) else 0.0
        self._prev_mar, self._prev_mar_t = mar, tnow
        self.mouth_motion_hist.append({"t": tnow, "mar": mar, "moving": moving, "face": 1})


    def _analyze_head_pose(self, rgb, w, h):
        res = self.mp_fm.process(rgb)
        if not res.multi_face_landmarks:
            return
        lms = res.multi_face_landmarks[0].landmark
        idxs = {"nose":1, "chin":199, "le":33, "re":263, "lm":61, "rm":291}
        pts_2d = np.array([
            [lms[idxs["nose"]].x*w, lms[idxs["nose"]].y*h],
            [lms[idxs["chin"]].x*w, lms[idxs["chin"]].y*h],
            [lms[idxs["le"]].x*w,   lms[idxs["le"]].y*h],
            [lms[idxs["re"]].x*w,   lms[idxs["re"]].y*h],
            [lms[idxs["lm"]].x*w,   lms[idxs["lm"]].y*h],
            [lms[idxs["rm"]].x*w,   lms[idxs["rm"]].y*h],
        ], dtype=np.float64)
        pts_3d = np.array([
            [0.0, 0.0, 0.0],
            [0.0,-63.6,-12.5],
            [-34.29, 0.0, -26.0],
            [34.29,  0.0, -26.0],
            [-27.5, -28.9, -24.1],
            [27.5,  -28.9, -24.1],
        ], dtype=np.float64)
        focal = w
        cam_mtx = np.array([[focal, 0, w/2],
                            [0, focal, h/2],
                            [0, 0, 1]], dtype=np.float64)
        dist = np.zeros((4,1))
        ok, rvec, _ = cv2.solvePnP(pts_3d, pts_2d, cam_mtx, dist, flags=cv2.SOLVEPNP_ITERATIVE)
        if not ok:
            return
        rot_mtx, _ = cv2.Rodrigues(rvec)
        sy = math.sqrt(rot_mtx[0,0]**2 + rot_mtx[1,0]**2)
        pitch = math.degrees(math.atan2(-rot_mtx[2,0], sy))
        yaw = math.degrees(math.atan2(rot_mtx[1,0], rot_mtx[0,0]))
        yaw_thr = 35 if self.sensitivity != "strict" else 25
        pitch_thr = 25 if self.sensitivity != "strict" else 18
        if abs(yaw) > yaw_thr or abs(pitch) > pitch_thr:
            self.looking_away_count += 1
            if self.looking_away_count > 45:
                self._log("head_pose_away", "medium",
                          f"Head pose away (yaw={yaw:.1f}, pitch={pitch:.1f})", 0.8,
                          {"yaw": yaw, "pitch": pitch, "duration_frames": self.looking_away_count})
        else:
            self.looking_away_count = max(0, self.looking_away_count - 1)

    def _analyze_body_movement(self, rgb):
        res = self.mp_pose.process(rgb)
        if not res.pose_landmarks:
            self.previous_pose = None
            return
        curr = [(lm.x, lm.y, lm.z) for lm in res.pose_landmarks.landmark]
        if self.previous_pose is not None:
            mv = self._movement_mag(curr, self.previous_pose)
            if mv > self.movement_threshold:
                self.excessive_movement_count += 1
                self.total_excessive_movement_frames += 1     # <— cumulative
                if self.excessive_movement_count > 20:
                    self._log("excessive_movement", "medium",
                            "Excessive body movement", 0.7,
                            {"movement_magnitude": float(mv),
                            "duration_frames": self.excessive_movement_count})
            else:
                self.excessive_movement_count = max(0, self.excessive_movement_count - 1)
        self.previous_pose = curr


    def _detect_phones_yolo(self, rgb) -> List[Tuple[Tuple[int,int,int,int], float]]:
        if self.yolo is None or not self.yolo_phone_cls_ids:
            return []
        img_bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        res = self.yolo.predict(img_bgr, imgsz=640, conf=0.35, iou=0.45, verbose=False)
        out: List[Tuple[Tuple[int,int,int,int], float]] = []
        if not res:
            return out
        rr = res[0]
        names = rr.names
        for b in rr.boxes:
            cls_id = int(b.cls[0].item())
            if cls_id in self.yolo_phone_cls_ids or "phone" in names.get(cls_id, "").lower():
                x1,y1,x2,y2 = map(int, b.xyxy[0].tolist())
                conf = float(b.conf[0].item())
                out.append(((x1,y1,x2,y2), conf))
        return out

    @staticmethod
    def _hand_bbox_px(hl, w, h) -> Tuple[int,int,int,int]:
        xs = [lm.x for lm in hl.landmark]; ys = [lm.y for lm in hl.landmark]
        x1 = max(0, int(min(xs)*w)); y1 = max(0, int(min(ys)*h))
        x2 = min(w-1, int(max(xs)*w)); y2 = min(h-1, int(max(ys)*h))
        return x1,y1,x2,y2

    @staticmethod
    def _iou(a, b) -> float:
        ax1,ay1,ax2,ay2 = a; bx1,by1,bx2,by2 = b
        ix1, iy1 = max(ax1,bx1), max(ay1,by1)
        ix2, iy2 = min(ax2,bx2), min(ay2,by2)
        iw, ih = max(0, ix2-ix1), max(0, iy2-iy1)
        inter = iw*ih
        if inter <= 0: return 0.0
        area_a = max(1, (ax2-ax1)*(ay2-ay1))
        area_b = max(1, (bx2-bx1)*(by2-by1))
        return inter / (area_a + area_b - inter)

    def _analyze_hands_devices(self, rgb, w, h, overlay):
        phone_boxes = self._detect_phones_yolo(rgb)
        res = self.mp_hands.process(rgb)
        hand_boxes = []
        if res.multi_hand_landmarks:
            for hl in res.multi_hand_landmarks:
                hand_boxes.append(self._hand_bbox_px(hl, w, h))

        phone_flag = False
        for (px1,py1,px2,py2), pconf in phone_boxes:
            cv2.rectangle(overlay, (px1,py1), (px2,py2), (0,0,255), 2)
            meta = {"yolo_conf": round(pconf,3)}
            near_hand = any(self._iou((px1,py1,px2,py2), hb) > 0.10 for hb in hand_boxes)
            if self.last_face_bbox_px:
                fx1,fy1,fx2,fy2 = self.last_face_bbox_px
                fc = ((fx1+fx2)/2, (fy1+fy2)/2); pc = ((px1+px2)/2, (py1+py2)/2)
                diag = math.hypot(w, h)
                dist_norm = math.hypot(fc[0]-pc[0], fc[1]-pc[1]) / max(1.0, diag)
                near_face = dist_norm < 0.35
            else:
                near_face = False
            if near_hand or near_face or pconf >= 0.6:
                phone_flag = True

        if phone_flag:
            self.total_phone_frames += 1                  # <— cumulative
            self.phone_detection_count += 1
            if self.phone_detection_count > 10:
                self._log("phone_detected", "critical", "Potential phone usage", 0.9, {})
            if self.save_evidence and (self.frame_idx % 5 == 0) and phone_boxes:
                (px1,py1,px2,py2), _ = phone_boxes[0]
                self._save_evidence(rgb, (px1,py1,px2,py2), "phone")

        # gesture fallback
        gesture_detected = False
        if not phone_flag and res.multi_hand_landmarks:
            for hl in res.multi_hand_landmarks:
                if self._is_phone_gesture(hl):
                    self.total_phone_frames += 1          # <— cumulative
                    self.phone_detection_count += 1
                    gesture_detected = True
                    if self.phone_detection_count > 10:  # Reduced threshold from 15 to 10
                        self._log("phone_detected_gesture", "high", "Phone-like gesture near head", 0.75,
                                {"duration_frames": self.phone_detection_count})

        # Only decrement if no phone-like activity detected at all
        if not phone_flag and not gesture_detected:
            # Slower decrement - only every other frame
            if self.frame_idx % 2 == 0:
                self.phone_detection_count = max(0, self.phone_detection_count - 1)


    def _save_evidence(self, rgb, box, kind: str):
        x1,y1,x2,y2 = box
        x1 = max(0, x1); y1 = max(0, y1); x2 = min(rgb.shape[1]-1, x2); y2 = min(rgb.shape[0]-1, y2)
        if x2 <= x1 or y2 <= y1:
            return
        crop = rgb[y1:y2, x1:x2, :]
        fname = f"{kind}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{self.frame_idx}.jpg"
        cv2.imwrite(os.path.join(self.evidence_dir, fname), cv2.cvtColor(crop, cv2.COLOR_RGB2BGR))

    def _analyze_background_activity(self, rgb):
        res = self.mp_fd.process(rgb)
        if not res.detections or len(res.detections) <= 1:
            self.background_person_count = max(0, self.background_person_count - 1)
            return
        sizes = []
        for d in res.detections:
            bb = d.location_data.relative_bounding_box
            sizes.append(bb.width * bb.height)
        sizes.sort(reverse=True)
        bg_faces = sum(1 for s in sizes[1:] if s < sizes[0] * 0.3)
        if bg_faces > 0:
            self.background_person_count += 1
            self.total_background_person_frames += 1        # <— cumulative
            if self.background_person_count > 30:
                self._log("background_person", "critical", "Additional person detected", 0.85,
                        {"background_faces": bg_faces, "duration_frames": self.background_person_count})
        else:
            self.background_person_count = max(0, self.background_person_count - 1)


    def _analyze_brightness(self, rgb):
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        mean = float(np.mean(gray)); var = float(np.var(gray))
        self.brightness_history.append((mean, var))
        if len(self.brightness_history) >= 60:
            low_frames = sum(1 for m,v in self.brightness_history if m < 20)
            very_low_var = sum(1 for m,v in self.brightness_history if v < 1.0)
            if low_frames > 45:
                self._log("camera_obstruction", "high", "Camera very dark / covered", 0.85,
                          {"low_brightness_frames": low_frames})
            if very_low_var > 50:
                self._log("video_frozen", "high", "Video appears frozen", 0.8,
                          {"low_variance_frames": very_low_var})

    def _assess_suspicious_patterns(self):
        cutoff = time.time() - self.suspicious_activity_window
        recent = [e for e in self.events_log if _parse_iso(e.timestamp) >= cutoff]
        by_type = defaultdict(int)
        for e in recent: by_type[e.event_type] += 1
        if len(by_type) >= 3:
            self._log("multiple_violations", "critical",
                      f"Multiple violation types: {list(by_type.keys())}", 0.95,
                      {"violations": dict(by_type)})
        for k, c in by_type.items():
            if c >= 3:
                self._log("repeated_violations", "high",
                          f"Repeated {k} violations", 0.9,
                          {"violation_type": k, "count": c})

    # ----- A/V consistency and lip-sync -----
    def _evaluate_av_consistency(self):
        now = time.time()
        win = 2.0
        aud = [s for (t, s) in self.audio_activity if t >= now - win]
        vis = [m for m in self.mouth_motion_hist   if m["t"] >= now - win]
        if not aud:
            return

        speech_ratio = sum(1 for x in aud if x) / len(aud)
        face_ratio = (sum(v["face"] for v in vis) / len(vis)) if vis else 0.0
        mouth_moving_ratio = (sum(1 for v in vis if v["moving"] > 0.5) / len(vis)) if vis else 0.0

        # speech but no face/mouth
        if speech_ratio > 0.60 and (face_ratio < 0.20 or mouth_moving_ratio < 0.30):
            self.audio_speech_no_face_frames += 1           # <— cumulative
            if now - self._cooldown["speech_nomouth"] > 3.0:
                self._log("speech_no_mouth_motion", "high",
                        "Speech detected while face/mouth inactive. Possible background speaker.",
                        0.9, {"speech_ratio": round(speech_ratio,2),
                                "face_ratio": round(face_ratio,2),
                                "mouth_moving_ratio": round(mouth_moving_ratio,2)})
                self._cooldown["speech_nomouth"] = now

        # mouth moving but no speech
        if speech_ratio < 0.15 and mouth_moving_ratio > 0.50 and face_ratio > 0.20:
            self.lip_sync_suspect_frames += 1               # <— cumulative
            if now - self._cooldown["lip_sync"] > 3.0:
                self._log("lip_sync_suspect", "high",
                        "Mouth motion without speech. Possible lip-sync.", 0.85,
                        {"speech_ratio": round(speech_ratio,2),
                        "mouth_moving_ratio": round(mouth_moving_ratio,2)})
                self._cooldown["lip_sync"] = now


    # ----- helpers -----
    @staticmethod
    def _eye_center(lms, idx):
        pts = [(lms[i].x, lms[i].y) for i in idx]
        return (float(sum(p[0] for p in pts)/len(pts)), float(sum(p[1] for p in pts)/len(pts)))

    @staticmethod
    def _gaze_deviation(lc, rc):
        ec = ((lc[0]+rc[0])/2.0, (lc[1]+rc[1])/2.0)
        return math.hypot(ec[0]-0.5, ec[1]-0.5)

    @staticmethod
    def _movement_mag(curr, prev):
        if len(curr) != len(prev): return 0.0
        s = 0.0
        for (x1,y1,z1),(x2,y2,z2) in zip(curr, prev):
            s += math.sqrt((x1-x2)**2 + (y1-y2)**2 + (z1-z2)**2)
        return s/len(curr)

    @staticmethod
    def _is_phone_gesture(hand_lms):
        wrist = hand_lms.landmark[0]
        thumb = hand_lms.landmark[4]
        indexf = hand_lms.landmark[8]
        pinky = hand_lms.landmark[20]

        # More lenient: hand in upper half or middle of frame (y < 0.55)
        near_head = wrist.y < 0.55

        # Phone-like hand shape: thumb and index finger separated
        thumb_index_dist = math.hypot(thumb.x-indexf.x, thumb.y-indexf.y)

        # Additional check: hand is somewhat vertical (wrist to pinky)
        hand_vertical = abs(wrist.y - pinky.y) > 0.08

        # Either classic phone gesture OR hand near head with proper orientation
        return near_head and (thumb_index_dist > 0.08 or hand_vertical)

    def _suspicion_score(self) -> float:
        if not self.events_log: return 0.0
        weights = {
            "multiple_faces": 20, "background_person": 15, "phone_detected": 22,
            "phone_detected_gesture": 15, "no_face_detected": 10, "head_pose_away": 8,
            "excessive_looking_away": 8, "excessive_movement": 5,
            "suspicious_application": 12, "camera_error": 25, "multiple_violations": 30,
            "repeated_violations": 15, "tab_switch_warning": 8, "tab_switch_termination": 30,
            "camera_obstruction": 14, "video_frozen": 12,
            "speech_no_mouth_motion": 20, "lip_sync_suspect": 18
        }
        mult = {"low":1.0,"medium":2.0,"high":3.5,"critical":5.0}
        score = 0.0
        for e in self.events_log:
            score += weights.get(e.event_type, 5) * e.confidence * mult.get(e.severity,1.0)
        max_possible = len(self.events_log)*25*5.0
        return round(min(100.0, (score/max_possible)*100 if max_possible else 0.0), 2)

    @staticmethod
    def _verdict(score: float) -> str:
        if score >= 80: return "HIGHLY SUSPICIOUS - Manual Review Required"
        if score >= 60: return "SUSPICIOUS - Further Investigation Needed"
        if score >= 30: return "MINOR CONCERNS - Generally Acceptable"
        return "CLEAN - No Significant Issues"

    @staticmethod
    def _recommendations(stats: Dict, events: List[Dict]) -> List[str]:
        rec = []
        vsum = stats.get("violation_summary", {})
        ev_by_type = stats.get("events_by_type", {})
        face_rate = stats.get("face_presence_rate", 100.0)
        look_away_rate = stats.get("looking_away_rate", 0.0)

        # severity heuristics
        if any(e['severity']=="critical" for e in events):
            rec.append("Critical violations present — manual review required")
        if ev_by_type.get("multiple_faces", 0) or vsum.get("multiple_face_violations", 0) > 5:
            rec.append("Multiple/Background persons detected — invalidate unless justified")
        if ev_by_type.get("phone_detected", 0) or vsum.get("phone_detection_violations", 0) > 5:
            rec.append("Potential device usage — review evidence crops and audio track")
        if ev_by_type.get("speech_no_mouth_motion", 0) or ev_by_type.get("lip_sync_suspect", 0):
            rec.append("Audio–visual mismatch — check for remote assistance or playback")
        if face_rate < 85:
            rec.append("Low face visibility — ensure proper framing and lighting")
        if look_away_rate > 25:
            rec.append("Attention issues — frequent gaze away from screen")

        if not rec:
            rec.append("No major issues detected")
        return rec


    # ----- audio utils -----
    @staticmethod
    def _parse_audio_input(audio, sample_rate: Optional[int]):
        # Accept (sr, np.ndarray) or dict or ndarray
        if isinstance(audio, tuple) and len(audio) == 2:
            sr, data = audio
            return int(sr), np.asarray(data)
        if isinstance(audio, dict):
            sr = int(audio.get("sampling_rate", sample_rate or 16000))
            data = np.asarray(audio.get("data"))
            return sr, data
        # ndarray
        return int(sample_rate or 16000), np.asarray(audio)

    def _to_mono16k_pcm(self, samples: np.ndarray, sr: int) -> bytes:
        if samples.ndim == 2 and samples.shape[1] > 1:
            samples = samples.mean(axis=1)
        samples = samples.astype(np.float32)
        # normalize if int
        if samples.dtype == np.int16:
            samples = samples.astype(np.float32) / 32768.0
        # resample to 16k
        if sr != 16000 and sr > 0:
            t_old = np.linspace(0, 1, num=samples.shape[0], endpoint=False)
            t_new = np.linspace(0, 1, num=int(samples.shape[0] * 16000 / sr), endpoint=False)
            samples = np.interp(t_new, t_old, samples).astype(np.float32)
        # clip and convert to int16
        samples = np.clip(samples, -1.0, 1.0)
        ints = (samples * 32767.0).astype(np.int16)
        return ints.tobytes()
