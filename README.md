# Virtual Keyboard — Jarvis HUD

A futuristic hand gesture-controlled virtual keyboard application that allows users to type using hand tracking and pinch gestures. Built with Python, OpenCV, and MediaPipe, featuring an immersive HUD (Heads-Up Display) interface reminiscent of sci-fi interfaces.

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Demo](#demo)
- [Installation](#installation)
- [Usage](#usage)
- [How It Works](#how-it-works)
- [Technical Details](#technical-details)
- [Configuration](#configuration)
- [Requirements](#requirements)
- [Troubleshooting](#troubleshooting)
- [Future Enhancements](#future-enhancements)
- [Authors](#authors)
- [License](#license)

## 🎯 Overview

This project implements a real-time virtual keyboard that responds to hand gestures captured via webcam. Users can interact with the keyboard by:
- Hovering their index finger over keys (highlighted in real-time)
- Pinching their thumb and index finger together to "click" keys
- Viewing their typed text in a dedicated display area

The application features a visually striking interface with animated effects, gradient keys, and smooth hand tracking for an intuitive typing experience.

## ✨ Features

### Core Functionality
- **Hand Gesture Recognition**: Real-time hand tracking using MediaPipe
- **Pinch-to-Click**: Natural pinch gesture to select and type keys
- **Virtual Keyboard Layout**: Full QWERTY keyboard with special function keys
- **Text Display**: Real-time text output visualization
- **Keyboard Input Simulation**: Automatically types keys into active applications

### Visual Effects
- **Hexagonal Grid Background**: Animated hexagonal pattern overlay
- **Scanline Effects**: Retro-futuristic scanline animation
- **Rotating Scanner**: Dynamic scanner that follows your finger position
- **Gradient Keys**: Beautiful gradient-styled keyboard keys with glow effects
- **Hover Feedback**: Visual feedback when hovering over keys
- **Pulsing Animations**: Smooth pulsing effects on keyboard keys
- **FPS Counter**: Real-time performance monitoring

### User Experience
- **Smooth Hand Tracking**: Exponential smoothing for stable cursor movement
- **Cooldown System**: Prevents accidental multiple clicks
- **Flip Camera**: Mirror mode for intuitive hand movements
- **Responsive Layout**: Adaptive keyboard sizing based on camera resolution

## 🎬 Demo

1. **Hand Detection**: Position your hand in front of the camera
2. **Hover**: Move your index finger over keys to see them highlight
3. **Pinch**: Bring your thumb and index finger together to select a key
4. **Type**: Selected keys are automatically typed into your active application

**Special Keys:**
- **SPACE**: Inserts a space character
- **BACKSPACE**: Deletes the last character
- **CLEAR**: Clears all typed text

## 🔧 Installation

### Prerequisites
- Python 3.7 or higher
- Webcam/Camera device
- pip (Python package manager)

### Step-by-Step Installation

1. **Clone or download this repository**
   ```bash
   cd AI_VK
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

   This will install:
   - `opencv-python` - Computer vision and image processing
   - `numpy` - Numerical computing
   - `cvzone` - Simplified OpenCV utilities
   - `pynput` - Keyboard input simulation
   - `mediapipe` - Hand tracking framework

4. **Verify installation**
   Ensure your webcam is connected and accessible.

## 🚀 Usage

1. **Activate the virtual environment** (if using one)
   ```bash
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Run the application**
   ```bash
   python main.py
   ```

3. **Interact with the keyboard**:
   - Position yourself so your hand is clearly visible in the camera view
   - Move your index finger over the virtual keys
   - Pinch (bring thumb and index finger together) to select a key
   - Watch as text appears in the display area and gets typed into your active window

4. **Exit the application**:
   - Press `q` key to quit the application

## 🔍 How It Works

### Hand Tracking
The application uses MediaPipe's hand detection model to identify and track hand landmarks in real-time. Specifically, it monitors:
- **Landmark 8** (Index Finger Tip): Used as the cursor/pointer
- **Landmark 12** (Middle Finger Tip): Used for pinch detection

### Pinch Detection
A pinch gesture is detected when the Euclidean distance between the thumb tip and index finger tip falls below a threshold (40 pixels) for a minimum number of consecutive frames (6 frames). This ensures reliable click detection.

### Smooth Cursor Movement
The cursor position is smoothed using exponential moving average to reduce jitter and provide stable interaction:
```
smoothed_position = α × old_position + (1 - α) × new_position
```
Where α = 0.6 for optimal balance between responsiveness and stability.

### Key Selection
Each key has a rectangular bounding box. When the smoothed index finger position falls within a key's bounds and a pinch is detected, that key is activated.

### Visual Rendering
The interface is rendered using OpenCV with multiple layers:
1. Background effects (hex grid, scanlines)
2. Keyboard panel overlay
3. Individual keys with gradients and borders
4. Hover/click feedback overlays
5. Text display field
6. UI elements (title, instructions, FPS)

## 📐 Technical Details

### Architecture
- **Main Loop**: Continuous frame capture and processing at ~30 FPS
- **Hand Detector**: MediaPipe Hand Detection model with 75% confidence threshold
- **Button System**: Object-oriented button class for keyboard keys
- **Rendering Pipeline**: Multi-stage overlay system for visual effects

### Key Parameters

| Parameter | Value | Description |
|-----------|-------|-------------|
| `detectionCon` | 0.75 | Hand detection confidence threshold |
| `PINCH_THRESHOLD` | 40 | Maximum distance (pixels) for pinch detection |
| `PINCH_FRAMES` | 6 | Minimum consecutive frames for pinch confirmation |
| `cooldownTime` | 0.35s | Time between clicks to prevent double-clicks |
| `SMOOTH_ALPHA` | 0.6 | Exponential smoothing factor |

### Performance
- Average FPS: 25-30 on standard hardware
- Latency: <100ms for gesture recognition
- Camera Resolution: 1280×720 (adjustable)

## ⚙️ Configuration

You can customize the application by modifying constants in `main.py`:

### Visual Settings
```python
KEY_COLOR = (255, 200, 80)          # Keyboard key base color (BGR)
KEY_HOVER_COLOR = (255, 230, 140)   # Hover highlight color
KEY_CLICK_COLOR = (255, 255, 180)   # Click feedback color
```

### Interaction Settings
```python
PINCH_THRESHOLD = 40      # Adjust pinch sensitivity (lower = more sensitive)
PINCH_FRAMES = 6          # Increase for more reliable clicks
cooldownTime = 0.35       # Time between clicks (seconds)
```

### Layout Settings
```python
BOARD_MARGIN_X = 30       # Horizontal margin for keyboard
BOARD_MARGIN_Y = 30       # Vertical margin for keyboard
KEY_GAP_X = 12            # Horizontal gap between keys
KEY_GAP_Y = 18            # Vertical gap between keys
KEY_HEIGHT = 85           # Height of each key
```

## 📦 Requirements

See `requirements.txt` for the complete list. Core dependencies:

- **opencv-python**: Image processing and video capture
- **numpy**: Array operations and numerical computations
- **cvzone**: Simplified OpenCV wrapper for hand detection
- **pynput**: Cross-platform keyboard input simulation
- **mediapipe**: Google's MediaPipe framework for hand tracking

## 🐛 Troubleshooting

### Camera Not Detected
- Ensure your webcam is connected and not being used by another application
- Try changing the camera index: `cv2.VideoCapture(1)` instead of `cv2.VideoCapture(0)`
- Check camera permissions in your operating system

### Hand Not Detected
- Ensure good lighting conditions
- Position your hand clearly in front of the camera
- Make sure your entire hand is visible in the frame
- Adjust `detectionCon` threshold if needed (lower = more sensitive)

### Keys Not Typing
- Ensure the target application is in focus
- Check system keyboard permissions for `pynput`
- On macOS, you may need to grant accessibility permissions in System Preferences

### Performance Issues
- Reduce camera resolution: Change `cap.set(3, 1280)` and `cap.set(4, 720)` to lower values
- Close other resource-intensive applications
- Ensure GPU acceleration is enabled for OpenCV if available

### Visual Glitches
- Update OpenCV: `pip install --upgrade opencv-python`
- Check that your display resolution matches the camera resolution settings

## 🚧 Future Enhancements

Potential improvements and features:

- [ ] Custom keyboard layouts (DVORAK, AZERTY, etc.)
- [ ] Voice input integration
- [ ] Multi-hand support for simultaneous typing
- [ ] Gesture shortcuts (swipe gestures for special commands)
- [ ] Theme customization (dark mode, color schemes)
- [ ] Keyboard size adjustment via gestures
- [ ] Support for special characters and symbols
- [ ] Machine learning-based gesture recognition for improved accuracy
- [ ] Save/load user preferences
- [ ] Multi-language keyboard support

## 👥 Authors

This project was developed by:

- **Vratika Mathur**
- **Tanmay Soni**
- **Punit Soni**
- **Rohit Assudani**

## 📄 License

This project is provided as-is for educational and personal use. Feel free to modify and distribute according to your needs.

## 🙏 Acknowledgments

- **MediaPipe** by Google for the hand tracking framework
- **OpenCV** community for computer vision tools
- **cvzone** for simplified hand detection utilities
- **pynput** for cross-platform keyboard input capabilities

---

**Note**: Make sure to grant necessary camera and keyboard permissions when running this application. Some operating systems require explicit permission for camera access and keyboard input simulation.

For questions or issues, please refer to the troubleshooting section or check the project repository.

