# WorkPulse (WorkTracker) — Project Overview

## 1. Executive Summary & Purpose
WorkPulse is an automated Windows desktop application and real-time dashboard built to track active software usage, active Chrome tabs, idle intervals, and communication calls. It provides verifiable proof of daily productivity.

## 2. Key Capabilities
- **Active Window & App Tracking**: Polling active foreground windows via Windows Win32 API.
- **Chrome Tab URL & Title Inspection**: Microsoft UI Automation tree walker extracting current browser tab info.
- **Smart Idle Detection**: Evaluates `GetLastInputInfo()`; marks user as idle after 60s of inactivity.
- **Call & Meeting Detection**: Detects Slack, Teams, Zoom, WhatsApp calls automatically.
- **Standalone Windows Distribution**: Packaged via PyInstaller into `WorkPulse.exe` with batch launch scripts.
