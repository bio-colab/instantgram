"""
instantgram - Instagram Analytics Dashboard
Author  : bio-colab
GitHub  : https://github.com/bio-colab/instantgram
License : MIT

Generates the HTML dashboard and serves it on localhost.

Usage:
    python dashboard.py
    python dashboard.py --data instagram_data
    python dashboard.py --port 8080 --no-browser
"""

import http.server
import socketserver
import webbrowser
import os
import json
import sys
import argparse


# ─────────────────────────────────────────────
# CLI Arguments
# ─────────────────────────────────────────────

def parse_args():
    parser = argparse.ArgumentParser(
        prog="instantgram-dashboard",
        description="Serve the Instagram analytics dashboard locally.",
    )
    parser.add_argument(
        "--data", "-d",
        default="instagram_data",
        help="Path to the data folder produced by app.py (default: instagram_data)"
    )
    parser.add_argument(
        "--port", "-p",
        type=int,
        default=8000,
        help="Port to serve the dashboard on (default: 8000)"
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Don't open the browser automatically"
    )
    return parser.parse_args()


# ─────────────────────────────────────────────
# HTML Template
# ─────────────────────────────────────────────

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>instantgram — داشبورد تحليلي</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@300;400;600;700&display=swap" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        *, *::before, *::after { margin:0; padding:0; box-sizing:border-box; }

        :root {
            --primary   : #8a3ab9;
            --secondary : #4c68d7;
            --success   : #4CAF50;
            --warning   : #FF9800;
            --danger    : #f35369;
            --dark      : #121212;
            --light     : #f8f9fa;
            --gray      : #6c757d;
            --card-bg   : #ffffff;
            --body-bg   : linear-gradient(135deg,#667eea 0%,#764ba2 100%);
        }

        body {
            background : var(--body-bg);
            min-height : 100vh;
            padding    : 20px;
            color      : #333;
            font-family: 'Cairo', sans-serif;
        }

        .container { max-width: 1400px; margin: 0 auto; }

        /* ── Header ─────────────────── */
        .header {
            background   : var(--card-bg);
            border-radius: 20px;
            padding      : 25px;
            margin-bottom: 25px;
            box-shadow   : 0 10px 30px rgba(0,0,0,.1);
            display      : flex;
            align-items  : center;
            justify-content: space-between;
            flex-wrap    : wrap;
            gap          : 15px;
        }
        .logo { display:flex; align-items:center; gap:15px; }
        .logo i {
            font-size: 2.5rem;
            background: linear-gradient(45deg,var(--primary),var(--secondary));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .logo h1 { font-size:1.8rem; color:var(--dark); }
        .last-update { color:var(--gray); font-size:.9rem; }

        /* ── Profile card ────────────── */
        .profile-card {
            background   : var(--card-bg);
            border-radius: 20px;
            padding      : 25px;
            margin-bottom: 25px;
            box-shadow   : 0 10px 30px rgba(0,0,0,.1);
            display      : flex;
            gap          : 25px;
            flex-wrap    : wrap;
            align-items  : center;
        }
        .profile-img {
            width        : 150px;
            height       : 150px;
            border-radius: 50%;
            overflow     : hidden;
            border       : 5px solid #f0f0f0;
            box-shadow   : 0 5px 15px rgba(0,0,0,.1);
            flex-shrink  : 0;
        }
        .profile-img img { width:100%; height:100%; object-fit:cover; }
        .profile-info   { flex:1; min-width:200px; }
        .profile-name   { display:flex; align-items:center; gap:10px; margin-bottom:10px; }
        .profile-name h2 { font-size:1.8rem; color:var(--dark); }
        .verified   { color:#0095f6; font-size:1.2rem; }
        .private-badge {
            display:inline-block; padding:2px 10px;
            background:#fff3cd; color:#856404;
            border-radius:20px; font-size:.8rem; margin-right:8px;
        }
        .profile-stats { display:flex; gap:20px; margin-top:20px; flex-wrap:wrap; }
        .stat-box {
            text-align:center; padding:15px;
            background:var(--light); border-radius:12px; min-width:110px;
        }
        .stat-number { font-size:1.8rem; font-weight:700; color:var(--primary); }
        .stat-label  { font-size:.85rem; color:var(--gray); margin-top:4px; }

        /* ── Grid ───────────────────── */
        .dashboard-grid {
            display              : grid;
            grid-template-columns: repeat(auto-fit,minmax(340px,1fr));
            gap                  : 25px;
            margin-bottom        : 25px;
        }

        /* ── Card ───────────────────── */
        .card {
            background   : var(--card-bg);
            border-radius: 20px;
            padding      : 25px;
            box-shadow   : 0 10px 30px rgba(0,0,0,.1);
            margin-bottom: 25px;
        }
        .card-header {
            display        : flex;
            align-items    : center;
            justify-content: space-between;
            margin-bottom  : 20px;
        }
        .card-title { font-size:1.3rem; color:var(--dark); display:flex; align-items:center; gap:10px; }
        .card-title i { color:var(--primary); }
        .chart-container { position:relative; height:250px; width:100%; }

        /* ── Summary cards ───────────── */
        .summary-cards {
            display              : grid;
            grid-template-columns: repeat(auto-fit,minmax(180px,1fr));
            gap                  : 18px;
            margin-top           : 20px;
        }
        .summary-card {
            background  : var(--light);
            border-radius:15px;
            padding     :20px;
            text-align  :center;
            border-top  :4px solid var(--primary);
            transition  : transform .2s;
        }
        .summary-card:hover { transform:translateY(-3px); }
        .summary-value { font-size:2rem; font-weight:700; color:var(--primary); margin:10px 0; }
        .summary-label { color:var(--gray); font-size:.9rem; }

        /* ── Posts grid ──────────────── */
        .posts-grid {
            display              : grid;
            grid-template-columns: repeat(auto-fill,minmax(280px,1fr));
            gap                  : 18px;
            margin-top           : 20px;
        }
        .post-card {
            background   : var(--card-bg);
            border-radius: 15px;
            overflow     : hidden;
            box-shadow   : 0 4px 15px rgba(0,0,0,.08);
            transition   : transform .3s, box-shadow .3s;
        }
        .post-card:hover { transform:translateY(-5px); box-shadow:0 8px 25px rgba(0,0,0,.15); }
        .post-media { width:100%; height:230px; overflow:hidden; position:relative; background:#f0f0f0; }
        .post-media img { width:100%; height:100%; object-fit:cover; transition:transform .5s; }
        .post-card:hover .post-media img { transform:scale(1.06); }
        .post-media .video-overlay {
            position:absolute; inset:0;
            display:flex; align-items:center; justify-content:center;
            background:rgba(0,0,0,.25);
        }
        .post-media .video-overlay i { font-size:3rem; color:#fff; opacity:.85; }
        .post-info    { padding:15px; }
        .post-caption { font-size:.9rem; color:#444; margin-bottom:10px; line-height:1.5; }
        .post-stats   { display:flex; justify-content:space-between; margin-top:8px; color:var(--gray); font-size:.9rem; }
        .engagement-pill {
            display:inline-block; padding:3px 10px;
            background:#e8f5e9; color:var(--success);
            border-radius:20px; font-size:.8rem; margin-top:6px;
        }

        /* ── Performance badges ───────── */
        .performance-badge {
            display:inline-block; padding:3px 10px;
            border-radius:20px; font-size:.82rem; font-weight:600; margin:3px 3px 0 0;
        }
        .best       { background:#e8f5e9; color:var(--success); }
        .worst      { background:#ffebee; color:var(--danger); }
        .video-badge{ background:#e3f2fd; color:#2196f3; }

        /* ── Hashtags ────────────────── */
        .hashtag {
            display:inline-block; background:#f0f0f0;
            padding:4px 12px; border-radius:15px;
            margin:3px; font-size:.85rem; cursor:default;
            transition: background .2s;
        }
        .hashtag:hover { background:#e0e0e0; }
        .hashtags-container { margin-top:15px; line-height:2; }

        /* ── Table ───────────────────── */
        .table-container { overflow-x:auto; margin-top:20px; }
        table            { width:100%; border-collapse:collapse; }
        th {
            background:var(--light); padding:14px;
            text-align:right; font-weight:600;
            color:var(--dark); border-bottom:2px solid #e9ecef;
            white-space:nowrap;
        }
        td {
            padding:13px 14px; border-bottom:1px solid #e9ecef;
            font-size:.9rem;
        }
        tr:hover td { background:#f8f9fa; }
        td a { color:var(--primary); text-decoration:none; }
        td a:hover { text-decoration:underline; }

        /* ── Buttons ─────────────────── */
        .btn {
            display:inline-flex; align-items:center; gap:8px;
            padding:11px 28px;
            background:linear-gradient(45deg,var(--primary),var(--secondary));
            color:#fff; border:none; border-radius:30px;
            font-weight:600; font-size:1rem;
            cursor:pointer; text-decoration:none;
            transition: transform .3s, box-shadow .3s;
            font-family:'Cairo',sans-serif;
        }
        .btn:hover { transform:translateY(-3px); box-shadow:0 6px 20px rgba(138,58,185,.4); }

        /* ── Alert ───────────────────── */
        .alert {
            padding:15px 20px; border-radius:12px;
            margin-bottom:20px; font-size:.95rem;
        }
        .alert-error { background:#ffebee; color:#c62828; border-right:4px solid #c62828; }

        /* ── Loader ──────────────────── */
        .loader-overlay {
            position:fixed; inset:0;
            background:rgba(255,255,255,.7);
            display:flex; align-items:center; justify-content:center;
            z-index:9999; flex-direction:column; gap:15px;
        }
        .spinner {
            width:50px; height:50px;
            border:5px solid #f0f0f0;
            border-top-color:var(--primary);
            border-radius:50%;
            animation:spin .8s linear infinite;
        }
        @keyframes spin { to { transform:rotate(360deg); } }

        /* ── Responsive ──────────────── */
        @media (max-width:768px) {
            .header, .profile-card { flex-direction:column; text-align:center; }
            .profile-stats { justify-content:center; }
            .dashboard-grid { grid-template-columns:1fr; }
            .logo h1 { font-size:1.4rem; }
        }
    </style>
</head>
<body>

<div id="loaderOverlay" class="loader-overlay">
    <div class="spinner"></div>
    <div style="color:var(--primary);font-weight:600;">جارٍ تحميل البيانات...</div>
</div>

<div class="container">

    <!-- Header -->
    <div class="header">
        <div class="logo">
            <i class="fab fa-instagram"></i>
            <h1>instantgram — داشبورد تحليلي</h1>
        </div>
        <div class="last-update">
            <i class="far fa-calendar-alt"></i>
            آخر تحديث: <span id="lastUpdate">—</span>
        </div>
    </div>

    <!-- Error alert placeholder -->
    <div id="alertBox" style="display:none;"></div>

    <!-- Profile -->
    <div class="profile-card">
        <div class="profile-img">
            <img id="profilePic" src="" alt="Profile Picture" onerror="this.src='https://via.placeholder.com/150/8a3ab9/ffffff?text=?'">
        </div>
        <div class="profile-info">
            <div class="profile-name">
                <h2 id="fullName">—</h2>
                <span id="verifiedBadge" class="verified" style="display:none;"><i class="fas fa-check-circle"></i></span>
                <span id="privateBadge" class="private-badge" style="display:none;"><i class="fas fa-lock"></i> خاص</span>
            </div>
            <p id="usernameDisplay" style="color:var(--gray);">@—</p>
            <p id="bio" style="margin-top:10px; line-height:1.6;"></p>
            <div id="externalUrl" style="margin-top:8px;"></div>

            <div class="profile-stats">
                <div class="stat-box">
                    <div class="stat-number" id="followers">0</div>
                    <div class="stat-label">متابعون</div>
                </div>
                <div class="stat-box">
                    <div class="stat-number" id="following">0</div>
                    <div class="stat-label">يتابع</div>
                </div>
                <div class="stat-box">
                    <div class="stat-number" id="postsCount">0</div>
                    <div class="stat-label">منشورات</div>
                </div>
                <div class="stat-box">
                    <div class="stat-number" id="analyzedPosts">0</div>
                    <div class="stat-label">تم تحليلها</div>
                </div>
            </div>
        </div>
    </div>

    <!-- Charts grid -->
    <div class="dashboard-grid">
        <div class="card">
            <div class="card-header">
                <h3 class="card-title"><i class="fas fa-chart-line"></i> معدل التفاعل عبر المنشورات</h3>
            </div>
            <div class="chart-container">
                <canvas id="engagementChart"></canvas>
            </div>
        </div>

        <div class="card">
            <div class="card-header">
                <h3 class="card-title"><i class="fas fa-chart-pie"></i> توزيع المحتوى</h3>
            </div>
            <div class="chart-container">
                <canvas id="contentChart"></canvas>
            </div>
        </div>

        <div class="card">
            <div class="card-header">
                <h3 class="card-title"><i class="fas fa-hashtag"></i> أشهر الهاشتاقات</h3>
            </div>
            <div id="topHashtags" class="hashtags-container">
                <p style="color:var(--gray); text-align:center; margin-top:20px;">جارٍ التحميل...</p>
            </div>
        </div>
    </div>

    <!-- Likes chart -->
    <div class="card">
        <div class="card-header">
            <h3 class="card-title"><i class="fas fa-chart-bar"></i> الإعجابات والتعليقات لكل منشور</h3>
        </div>
        <div class="chart-container" style="height:280px;">
            <canvas id="likesChart"></canvas>
        </div>
    </div>

    <!-- Summary -->
    <div class="card">
        <div class="card-header">
            <h3 class="card-title"><i class="fas fa-tachometer-alt"></i> نظرة عامة على الأداء</h3>
        </div>
        <div class="summary-cards">
            <div class="summary-card">
                <i class="fas fa-heart" style="color:var(--danger); font-size:1.5rem;"></i>
                <div class="summary-value" id="avgLikes">0</div>
                <div class="summary-label">متوسط الإعجابات</div>
            </div>
            <div class="summary-card">
                <i class="fas fa-comment" style="color:var(--secondary); font-size:1.5rem;"></i>
                <div class="summary-value" id="avgComments">0</div>
                <div class="summary-label">متوسط التعليقات</div>
            </div>
            <div class="summary-card">
                <i class="fas fa-percentage" style="color:var(--success); font-size:1.5rem;"></i>
                <div class="summary-value" id="avgEngagement">0%</div>
                <div class="summary-label">متوسط التفاعل</div>
            </div>
            <div class="summary-card">
                <i class="fas fa-hashtag" style="color:var(--primary); font-size:1.5rem;"></i>
                <div class="summary-value" id="totalHashtags">0</div>
                <div class="summary-label">هاشتاقات مختلفة</div>
            </div>
            <div class="summary-card">
                <i class="fas fa-video" style="color:var(--secondary); font-size:1.5rem;"></i>
                <div class="summary-value" id="videoCount">0</div>
                <div class="summary-label">منشورات فيديو</div>
            </div>
            <div class="summary-card">
                <i class="fas fa-image" style="color:var(--warning); font-size:1.5rem;"></i>
                <div class="summary-value" id="imageCount">0</div>
                <div class="summary-label">منشورات صورة</div>
            </div>
        </div>
    </div>

    <!-- Best / Worst -->
    <div class="dashboard-grid">
        <div class="card">
            <div class="card-header">
                <h3 class="card-title"><i class="fas fa-trophy" style="color:gold;"></i> أفضل أداء</h3>
            </div>
            <div id="bestPost"><p style="color:var(--gray);">جارٍ التحميل...</p></div>
        </div>
        <div class="card">
            <div class="card-header">
                <h3 class="card-title"><i class="fas fa-arrow-down" style="color:var(--danger);"></i> أقل أداء</h3>
            </div>
            <div id="worstPost"><p style="color:var(--gray);">جارٍ التحميل...</p></div>
        </div>
    </div>

    <!-- All posts -->
    <div class="card">
        <div class="card-header">
            <h3 class="card-title"><i class="fas fa-images"></i> المنشورات المحللة</h3>
            <span id="postsBadge" style="background:var(--primary);color:#fff;padding:3px 12px;border-radius:20px;font-size:.85rem;"></span>
        </div>
        <div id="postsContainer" class="posts-grid">
            <p style="grid-column:1/-1;text-align:center;color:var(--gray);">جارٍ التحميل...</p>
        </div>
    </div>

    <!-- Data table -->
    <div class="card">
        <div class="card-header">
            <h3 class="card-title"><i class="fas fa-table"></i> جدول البيانات التفصيلي</h3>
        </div>
        <div class="table-container">
            <table>
                <thead>
                    <tr>
                        <th>#</th>
                        <th>التاريخ</th>
                        <th>النوع</th>
                        <th>الإعجابات</th>
                        <th>التعليقات</th>
                        <th>معدل التفاعل</th>
                        <th>الهاشتاقات</th>
                        <th>رابط</th>
                    </tr>
                </thead>
                <tbody id="tableBody"></tbody>
            </table>
        </div>
    </div>

    <!-- Refresh button -->
    <div style="text-align:center; margin:30px 0;">
        <button class="btn" onclick="loadData()">
            <i class="fas fa-sync-alt"></i> تحديث البيانات
        </button>
    </div>

</div><!-- /container -->

<script>
// ── Globals ────────────────────────────────────────────────────────────
let instagramData = { profile:{}, posts:[], statistics:{}, summary:{} };
let charts = {};   // keep chart refs so we can destroy before redraw

// ── Utils ──────────────────────────────────────────────────────────────
function fmt(n) {
    if (n == null) return '0';
    if (n >= 1_000_000) return (n/1_000_000).toFixed(1)+'M';
    if (n >= 1_000)     return (n/1_000).toFixed(1)+'K';
    return Number(n).toLocaleString();
}
function setText(id, val) {
    const el = document.getElementById(id);
    if (el) el.textContent = val ?? '—';
}
function destroyChart(key) {
    if (charts[key]) { charts[key].destroy(); delete charts[key]; }
}

// ── Load JSON ──────────────────────────────────────────────────────────
async function loadData() {
    document.getElementById('loaderOverlay').style.display = 'flex';
    try {
        const res = await fetch('data_analysis.json?t=' + Date.now());
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        instagramData = await res.json();
        document.getElementById('alertBox').style.display = 'none';
        renderDashboard();
    } catch (err) {
        showError('تعذّر تحميل data_analysis.json — تأكد من تشغيل app.py أولاً.<br><small>' + err + '</small>');
    } finally {
        document.getElementById('loaderOverlay').style.display = 'none';
    }
}

function showError(msg) {
    const box = document.getElementById('alertBox');
    box.style.display = 'block';
    box.innerHTML = '<div class="alert alert-error"><i class="fas fa-exclamation-circle"></i> ' + msg + '</div>';
}

// ── Render all ─────────────────────────────────────────────────────────
function renderDashboard() {
    renderProfile();
    renderSummary();
    renderBestWorst();
    renderHashtags();
    renderPosts();
    renderTable();
    renderCharts();
}

// ── Profile ────────────────────────────────────────────────────────────
function renderProfile() {
    const p = instagramData.profile || {};
    document.getElementById('profilePic').src =
        'profile_pic.jpg?t=' + Date.now();
    setText('fullName', p.full_name || p.username);
    setText('usernameDisplay', '@' + (p.username || '—'));
    setText('bio', p.biography || '');
    setText('lastUpdate', p.extracted_date || '—');
    setText('followers',    fmt(p.followers));
    setText('following',    fmt(p.following));
    setText('postsCount',   fmt(p.posts_count));
    setText('analyzedPosts', instagramData.summary?.posts_analyzed ?? '0');

    document.getElementById('verifiedBadge').style.display = p.is_verified  ? 'inline' : 'none';
    document.getElementById('privateBadge').style.display  = p.is_private   ? 'inline-block' : 'none';

    const urlEl = document.getElementById('externalUrl');
    urlEl.innerHTML = p.external_url
        ? '<a href="' + p.external_url + '" target="_blank" rel="noopener" style="color:var(--secondary);"><i class="fas fa-link"></i> ' + p.external_url + '</a>'
        : '';
}

// ── Summary cards ──────────────────────────────────────────────────────
function renderSummary() {
    const s = instagramData.summary || {};
    const st = instagramData.statistics || {};
    setText('avgLikes',      fmt(Math.round(s.avg_likes || 0)));
    setText('avgComments',   fmt(Math.round(s.avg_comments || 0)));
    setText('avgEngagement', (s.avg_engagement_rate || 0).toFixed(3) + '%');
    setText('totalHashtags', s.hashtags_used || 0);
    setText('videoCount',    st.video_posts || 0);
    setText('imageCount',    st.image_posts || 0);
}

// ── Best / Worst ───────────────────────────────────────────────────────
function postCard(post, labelClass, labelText) {
    if (!post) return '<p style="color:var(--gray);">لا توجد بيانات</p>';
    const caption = (post.caption || 'بدون وصف').substring(0, 70);
    return `
    <div style="padding:5px;">
        <p style="font-weight:600;margin-bottom:12px;">${caption}${post.caption?.length>70?'…':''}</p>
        <div style="display:flex;gap:20px;flex-wrap:wrap;margin-top:10px;">
            <div><div style="font-size:1.3rem;font-weight:700;color:var(--danger);">${fmt(post.likes)}</div><div style="font-size:.85rem;color:#666;">إعجاب</div></div>
            <div><div style="font-size:1.3rem;font-weight:700;color:var(--secondary);">${fmt(post.comments)}</div><div style="font-size:.85rem;color:#666;">تعليق</div></div>
            <div><div style="font-size:1.3rem;font-weight:700;color:var(--primary);">${post.engagement_rate?.toFixed(3)||'0'}%</div><div style="font-size:.85rem;color:#666;">تفاعل</div></div>
        </div>
        <div style="margin-top:12px;">
            <span class="performance-badge ${labelClass}">${labelText}</span>
            ${post.is_video?'<span class="performance-badge video-badge"><i class="fas fa-video"></i> فيديو</span>':''}
        </div>
        <a href="${post.instagram_url||'https://www.instagram.com/p/'+post.shortcode+'/'}" target="_blank" rel="noopener"
           style="display:inline-block;margin-top:12px;color:var(--primary);font-size:.9rem;">
            <i class="fas fa-external-link-alt"></i> عرض على إنستغرام
        </a>
    </div>`;
}

function renderBestWorst() {
    document.getElementById('bestPost').innerHTML  = postCard(instagramData.statistics?.best_performing,  'best',  '⭐ أفضل أداء');
    document.getElementById('worstPost').innerHTML = postCard(instagramData.statistics?.worst_performing, 'worst', '📉 أقل أداء');
}

// ── Hashtags ───────────────────────────────────────────────────────────
function renderHashtags() {
    const counts = instagramData.statistics?.hashtags_count || {};
    const top = Object.entries(counts).sort((a,b)=>b[1]-a[1]).slice(0,15);
    const container = document.getElementById('topHashtags');
    if (!top.length) {
        container.innerHTML = '<p style="color:var(--gray);text-align:center;margin-top:20px;">لا توجد هاشتاقات</p>';
        return;
    }
    container.innerHTML = top.map(([tag,n]) =>
        `<span class="hashtag">#${tag} <strong style="color:var(--primary);">(${n})</strong></span>`
    ).join(' ');
}

// ── Posts grid ─────────────────────────────────────────────────────────
function renderPosts() {
    const posts = instagramData.posts || [];
    const badge = document.getElementById('postsBadge');
    if (badge) badge.textContent = posts.length + ' منشور';

    const html = posts.map(post => {
        const caption = (post.caption || 'بدون وصف').substring(0,80);
        const thumb   = `posts/${post.id}/thumbnail.jpg`;
        const fallback = post.is_video
            ? 'https://via.placeholder.com/300x230/4c68d7/ffffff?text=Video'
            : 'https://via.placeholder.com/300x230/8a3ab9/ffffff?text=Image';
        return `
        <div class="post-card">
            <div class="post-media">
                <img src="${thumb}" alt="منشور ${post.id}" loading="lazy"
                     onerror="this.src='${fallback}'">
                ${post.is_video ? '<div class="video-overlay"><i class="fas fa-play-circle"></i></div>' : ''}
            </div>
            <div class="post-info">
                <p class="post-caption">${caption}${(post.caption||'').length>80?'…':''}</p>
                <div class="post-stats">
                    <span><i class="fas fa-heart" style="color:var(--danger);"></i> ${fmt(post.likes)}</span>
                    <span><i class="fas fa-comment" style="color:var(--secondary);"></i> ${fmt(post.comments)}</span>
                    <span><i class="fas fa-chart-line" style="color:var(--success);"></i> ${post.engagement_rate?.toFixed(3)||0}%</span>
                </div>
                <div class="engagement-pill">معدل التفاعل: ${post.engagement_rate?.toFixed(3)||0}%</div>
                <div style="margin-top:8px;">
                    ${post.is_video?'<span class="performance-badge video-badge"><i class="fas fa-video"></i> فيديو</span>':''}
                    <a href="${post.instagram_url||'#'}" target="_blank" rel="noopener" style="font-size:.8rem;color:var(--primary);margin-right:5px;"><i class="fas fa-external-link-alt"></i></a>
                </div>
            </div>
        </div>`;
    }).join('');
    document.getElementById('postsContainer').innerHTML = html || '<p style="grid-column:1/-1;text-align:center;color:var(--gray);">لا توجد منشورات</p>';
}

// ── Table ──────────────────────────────────────────────────────────────
function renderTable() {
    const rows = (instagramData.posts || []).map(p => {
        const tags = (p.hashtags||[]).slice(0,3).map(t=>'#'+t).join(', ') || '—';
        return `<tr>
            <td>${p.id}</td>
            <td>${p.date||'—'}</td>
            <td>${p.is_video?'<span class="performance-badge video-badge">فيديو</span>':'<span style="color:var(--gray);">صورة</span>'}</td>
            <td><strong>${fmt(p.likes)}</strong></td>
            <td>${fmt(p.comments)}</td>
            <td>${p.engagement_rate?.toFixed(3)||0}%</td>
            <td style="font-size:.82rem;">${tags}</td>
            <td><a href="${p.instagram_url||'#'}" target="_blank" rel="noopener"><i class="fas fa-external-link-alt"></i></a></td>
        </tr>`;
    }).join('');
    document.getElementById('tableBody').innerHTML = rows || '<tr><td colspan="8" style="text-align:center;color:var(--gray);">لا توجد بيانات</td></tr>';
}

// ── Charts ─────────────────────────────────────────────────────────────
function renderCharts() {
    const posts = instagramData.posts || [];
    const labels = posts.map(p => 'م '+p.id);
    const chartDefaults = {
        responsive:true,
        maintainAspectRatio:false,
        plugins:{ legend:{ rtl:true, labels:{ font:{ family:'Cairo' } } } }
    };

    // 1. Engagement line
    destroyChart('engagement');
    charts.engagement = new Chart(
        document.getElementById('engagementChart').getContext('2d'), {
        type: 'line',
        data: {
            labels,
            datasets:[{
                label:'معدل التفاعل %',
                data: posts.map(p=>p.engagement_rate||0),
                borderColor:'#8a3ab9',
                backgroundColor:'rgba(138,58,185,.1)',
                borderWidth:3, fill:true, tension:.4,
                pointBackgroundColor:'#8a3ab9', pointRadius:5
            }]
        },
        options: { ...chartDefaults,
            scales:{ y:{ beginAtZero:true,
                ticks:{ callback:v=>v+'%', font:{family:'Cairo'} } } } }
    });

    // 2. Doughnut
    destroyChart('content');
    charts.content = new Chart(
        document.getElementById('contentChart').getContext('2d'), {
        type: 'doughnut',
        data: {
            labels:['فيديو','صورة'],
            datasets:[{
                data:[
                    instagramData.statistics?.video_posts||0,
                    instagramData.statistics?.image_posts||0
                ],
                backgroundColor:['#4c68d7','#8a3ab9'],
                borderWidth:3, borderColor:'#fff'
            }]
        },
        options:{ ...chartDefaults,
            plugins:{ ...chartDefaults.plugins,
                legend:{ position:'bottom', rtl:true,
                    labels:{ font:{ family:'Cairo' } } } } }
    });

    // 3. Likes / Comments bar
    destroyChart('likes');
    charts.likes = new Chart(
        document.getElementById('likesChart').getContext('2d'), {
        type:'bar',
        data:{
            labels,
            datasets:[
                {
                    label:'إعجابات',
                    data: posts.map(p=>p.likes||0),
                    backgroundColor:'rgba(243,83,105,.75)',
                    borderColor:'#f35369', borderWidth:1, borderRadius:6
                },
                {
                    label:'تعليقات',
                    data: posts.map(p=>p.comments||0),
                    backgroundColor:'rgba(76,104,215,.75)',
                    borderColor:'#4c68d7', borderWidth:1, borderRadius:6
                }
            ]
        },
        options:{ ...chartDefaults,
            scales:{
                y:{ beginAtZero:true, ticks:{ font:{family:'Cairo'} } },
                x:{ ticks:{ font:{family:'Cairo'} } }
            } }
    });
}

// ── Init ───────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', loadData);
</script>
</body>
</html>
"""


# ─────────────────────────────────────────────
# Server
# ─────────────────────────────────────────────

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    """SimpleHTTPRequestHandler that suppresses per-request log lines."""

    def log_message(self, format, *args):
        # Only show errors
        if args and int(str(args[1])) >= 400:
            super().log_message(format, *args)


def generate_dashboard(data_folder: str) -> str:
    """Write index.html inside data_folder and return its path."""
    html_file = os.path.join(data_folder, "index.html")
    with open(html_file, "w", encoding="utf-8") as f:
        f.write(HTML_TEMPLATE)
    print(f"✅ Dashboard written: {html_file}")
    return html_file


def main():
    args = parse_args()

    data_folder = args.data

    # Verify data folder exists
    if not os.path.isdir(data_folder):
        print(f"❌ Data folder not found: '{data_folder}'")
        print(f"   Run  python app.py --username <username>  first.")
        sys.exit(1)

    # Verify JSON exists
    json_file = os.path.join(data_folder, "data_analysis.json")
    if not os.path.isfile(json_file):
        print(f"❌ data_analysis.json not found in '{data_folder}'")
        print(f"   Run  python app.py --username <username>  first.")
        sys.exit(1)

    # Generate HTML
    generate_dashboard(data_folder)

    # Change working dir so relative paths resolve correctly
    os.chdir(data_folder)

    # Start server
    PORT = args.port
    try:
        with socketserver.TCPServer(("", PORT), QuietHandler) as httpd:
            url = f"http://localhost:{PORT}/index.html"
            print(f"🌐 Dashboard: {url}")
            print(f"   (Ctrl+C to stop)\n")

            if not args.no_browser:
                webbrowser.open(url)

            httpd.serve_forever()
    except OSError as e:
        if "Address already in use" in str(e):
            print(f"❌ Port {PORT} is already in use. Try --port {PORT+1}")
        else:
            print(f"❌ Server error: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n🛑 Server stopped.")


if __name__ == "__main__":
    main()
