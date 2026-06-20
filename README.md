<div align="center">

# 📊 instantgram

**Instagram Profile Analyzer & Analytics Dashboard**

Extract posts, compute engagement metrics, download media,
and visualize everything in a beautiful local dashboard — all from the terminal.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![instaloader](https://img.shields.io/badge/powered%20by-instaloader-purple)](https://instaloader.github.io/)

</div>

---

## ✨ Features

| Feature | Details |
|---|---|
| 📥 **Data Extraction** | Fetches profile info, posts, captions, hashtags, mentions, locations |
| 📈 **Engagement Analytics** | Per-post engagement rate, averages, best/worst post detection |
| 🎬 **Media Support** | Downloads images and videos, auto-generates thumbnails |
| 🔐 **Session Login** | Optional Instagram login to avoid rate-limiting, saves session for reuse |
| 🌐 **Local Dashboard** | Beautiful RTL-ready HTML dashboard served on localhost |
| 📊 **Charts** | Engagement trend line, content-type doughnut, likes/comments bar chart |
| 💾 **JSON Export** | Full structured data saved to `data_analysis.json` |
| ⚙️ **CLI Interface** | Full control via command-line arguments |

---

## 📸 Dashboard Preview

The dashboard includes:
- Profile card with picture, bio, follower stats
- Engagement rate line chart across all analyzed posts
- Content type breakdown (images vs videos)
- Most-used hashtags cloud
- Best & worst performing posts
- Scrollable posts grid with thumbnails
- Detailed sortable data table with direct Instagram links

---

## 🚀 Quick Start

### 1. Clone

```bash
git clone https://github.com/bio-colab/instantgram.git
cd instantgram
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

> Requires **Python 3.10+**

### 3. Extract data

```bash
python app.py --username <instagram_username>
```

### 4. Open dashboard

```bash
python dashboard.py
```

Your browser opens automatically at `http://localhost:8000/index.html`

---

## 📖 Usage

### `app.py` — Data Extractor

```
python app.py --username <username> [options]
```

| Argument | Short | Default | Description |
|---|---|---|---|
| `--username` | `-u` | *(required)* | Instagram username to analyze |
| `--limit` | `-l` | `12` | Number of recent posts to fetch |
| `--login` | | `False` | Log in with your Instagram account |
| `--session-user` | | `None` | Your Instagram username (used with `--login`) |
| `--output` | `-o` | `instagram_data` | Output folder name |
| `--no-media` | | `False` | Skip downloading post media (data only, faster) |

**Examples:**

```bash
# Analyze 12 posts (default)
python app.py --username cristiano

# Analyze 50 posts, data only (no media download)
python app.py --username natgeo --limit 50 --no-media

# Login to avoid rate limiting, analyze 30 posts
python app.py --username some_account --limit 30 --login

# Custom output folder
python app.py --username someone --output my_analysis
```

---

### `dashboard.py` — Dashboard Server

```
python dashboard.py [options]
```

| Argument | Short | Default | Description |
|---|---|---|---|
| `--data` | `-d` | `instagram_data` | Path to data folder from `app.py` |
| `--port` | `-p` | `8000` | Local server port |
| `--no-browser` | | `False` | Don't auto-open the browser |

**Examples:**

```bash
# Default
python dashboard.py

# Custom folder and port
python dashboard.py --data my_analysis --port 8080

# Headless (e.g. on a server)
python dashboard.py --no-browser
```

---

## 📁 Output Structure

After running `app.py`, the output folder looks like:

```
instagram_data/
├── data_analysis.json          ← Full structured data (profile + posts + stats)
├── profile_pic.jpg             ← Profile picture
└── posts/
    ├── 1/
    │   ├── media.jpg           ← Original image  (or media.mp4 for video)
    │   └── thumbnail.jpg       ← Resized thumbnail (400×400)
    ├── 2/
    │   └── media.jpg
    └── ...
```

After running `dashboard.py`, an `index.html` is also written inside the data folder.

---

## 📦 `data_analysis.json` Schema

```json
{
  "profile": {
    "username": "...",
    "full_name": "...",
    "biography": "...",
    "external_url": "...",
    "followers": 1000,
    "following": 500,
    "posts_count": 120,
    "is_private": false,
    "is_verified": false,
    "profile_pic_url": "https://...",
    "extracted_date": "2024-01-01 12:00:00"
  },
  "posts": [
    {
      "id": 1,
      "shortcode": "ABC123",
      "date": "2024-01-01 10:00:00",
      "timestamp": 1704099600,
      "likes": 500,
      "comments": 20,
      "is_video": false,
      "caption": "...",
      "hashtags": ["travel", "photography"],
      "mentions": ["user1"],
      "location": "Baghdad, Iraq",
      "tagged_users": [],
      "typename": "GraphImage",
      "url": "https://...",
      "instagram_url": "https://www.instagram.com/p/ABC123/",
      "engagement_rate": 0.052,
      "media_downloaded": true
    }
  ],
  "statistics": {
    "total_likes": 5000,
    "total_comments": 200,
    "video_posts": 3,
    "image_posts": 9,
    "hashtags_count": { "travel": 5, "photography": 3 },
    "best_performing": { "...": "..." },
    "worst_performing": { "...": "..." }
  },
  "summary": {
    "avg_likes": 500.0,
    "avg_comments": 20.0,
    "avg_engagement_rate": 0.052,
    "posts_analyzed": 12,
    "hashtags_used": 18,
    "top_hashtags": [["travel", 5], ["photography", 3]],
    "media_downloaded": true,
    "analysis_date": "2024-01-01 12:05:00"
  }
}
```

---

## 🔐 Login & Sessions

Without login, Instagram may throttle or block requests when fetching many posts.
Using `--login` authenticates your session and significantly reduces rate-limiting.

- The session is saved locally as `.session_<your_username>` after the first login
- Next runs automatically reuse the saved session (no password prompt)
- Supports **two-factor authentication (2FA)**
- Session files are excluded from git via `.gitignore` — never commit them

```bash
python app.py --username target_account --login --session-user your_ig_username
```

---

## ⚠️ Important Notes

- **Public profiles only** — private profiles require you to follow them and be logged in
- **Rate limiting** — Instagram limits anonymous requests. Use `--login` and avoid very high `--limit` values
- This tool is intended for **personal research and educational use**
- Always respect [Instagram's Terms of Service](https://help.instagram.com/581066165581870) and the privacy of others

---

## 🧰 Dependencies

| Package | Purpose |
|---|---|
| [instaloader](https://instaloader.github.io/) | Instagram data extraction |
| [Pillow](https://python-pillow.org/) | Image thumbnail generation |
| [requests](https://requests.readthedocs.io/) | HTTP file downloads |

All serve through Python's built-in `http.server` — no extra web framework needed.

---

## 📜 License

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">
Made by <a href="https://github.com/bio-colab">bio-colab</a>
</div>
