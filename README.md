# ✦ VisionWrite AI — Air Writing & Gesture Canvas

> Draw in the air with your index finger. A real-time virtual canvas powered by MediaPipe, OpenCV, and Flask.

![Python](https://img.shields.io/badge/Python-3.11+-blue?style=flat-square)
![Flask](https://img.shields.io/badge/Flask-3.0-green?style=flat-square)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10-orange?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-purple?style=flat-square)

---

## ✨ Features

| Feature | Detail |
|---|---|
| ✏ Air writing | Index finger draws in real time |
| 🖐 5 gestures | Draw · Pause · Erase · Clear · Save |
| 🎨 Colour palette | 8 presets + custom colour picker |
| 🖌 Brush control | 1–50 px with live slider |
| ⬜ Eraser | 5–100 px |
| ↩ Undo / ↪ Redo | Up to 30 steps; Ctrl+Z / Ctrl+Y |
| 💾 Save | PNG saved to `saved/` + browser download |
| 🌐 Web UI | Runs in any browser over LAN |

---

## 🚀 Quick Start

### 1. Clone
```bash
git clone https://github.com/YOUR_USERNAME/VisionWrite-AI.git
cd VisionWrite-AI
```

### 2. Create virtual environment
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run
```bash
python app.py
```
Open **http://localhost:5000** in your browser.

---

## 🤚 Gesture Guide

| Gesture | Action |
|---|---|
| ☝️ Index finger | Draw |
| ✌️ Index + middle | Pause (pen lift) |
| 🤟 3 fingers | Switch to eraser |
| 🖐 4 fingers | Clear canvas |
| 👍 Thumb only | Save PNG |

Hold each gesture for ~½ second to confirm.  
Customise thresholds in `config.py` → `GESTURE_DEBOUNCE_FRAMES`.

---

## 📁 Project Structure

```
VisionWrite-AI/
├── app.py            Flask app + MJPEG stream + REST API
├── config.py         All constants (camera, gestures, colours)
├── hand_tracker.py   MediaPipe HandLandmarker wrapper
├── gestures.py       Finger counting + gesture recognition
├── drawing.py        Canvas, brush, eraser, undo/redo
├── utils.py          Colour conversion, smoother, model downloader
├── requirements.txt
├── Procfile          For Render / Heroku deployment
├── runtime.txt
├── static/
│   ├── css/style.css   Glassmorphism dark UI
│   └── js/
│       ├── main.js     Status polling loop
│       ├── toolbar.js  Colour + brush + button wiring
│       └── canvas.js   Save overlay
├── templates/
│   └── index.html
├── saved/            Saved PNGs (git-ignored)
└── assets/           MediaPipe model (auto-downloaded)
```

---

## ☁️ Deploy (free)

### Render
1. Push to GitHub
2. New Web Service → connect repo
3. Build: `pip install -r requirements.txt`
4. Start: `gunicorn -w 1 -b 0.0.0.0:$PORT app:app`

> ⚠️ Cloud deployment cannot access a local webcam.
> For production, add WebRTC or replace the camera feed with a socket-based approach.

### Hugging Face Spaces
Use the Gradio or Docker SDK, swap the camera input for an `<input type="file">` or WebRTC component.

---

## 🔮 Future Enhancements

- [ ] Handwriting OCR (Tesseract / TrOCR)
- [ ] Math equation recognition (MathPix API)
- [ ] Shape detection + auto-correct
- [ ] WebRTC for cloud deployment with real webcam
- [ ] PDF export
- [ ] Real-time collaboration (Socket.IO)
- [ ] Voice commands (Whisper)
- [ ] AI note generation (Claude API)

---

## 🛠 Tech Stack

- **Python 3.11+** (3.13 compatible with `opencv-python-headless`)
- **MediaPipe 0.10** — HandLandmarker (Tasks API)
- **OpenCV 4.10** — frame capture, drawing, JPEG encode
- **Flask 3.0** — web server + MJPEG stream
- **NumPy 1.26** — canvas array operations
- **Space Grotesk** + **JetBrains Mono** — UI fonts

---

## 📄 License

MIT — free for personal and commercial use.

---

*Built as a final-year AI/ML portfolio project. Pull requests welcome.*
