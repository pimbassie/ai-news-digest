from flask import Flask, render_template_string, redirect, url_for, jsonify, request
from datetime import timezone
import webbrowser
import time
import os

from digest import fetch_items, fetch_videos, MAX_ITEMS

app = Flask(__name__, static_folder='static', static_url_path='/static')

# SVG background with gears - modern technical abstract design
GEAR_SVG = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 800" style="position: fixed; top: 0; left: 0; width: 100%; height: 100%; z-index: -1;">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" class="bg-grad-start" />
      <stop offset="100%" class="bg-grad-end" />
    </linearGradient>
    <filter id="glow">
      <feGaussianBlur stdDeviation="2" result="coloredBlur"/>
      <feMerge>
        <feMergeNode in="coloredBlur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>
  <rect width="1200" height="800" fill="url(#bgGrad)"/>
  <!-- Large gear top-left -->
  <g opacity="0.15" transform="translate(100, 80)">
    <circle cx="0" cy="0" r="60" fill="none" stroke="var(--accent)" stroke-width="8"/>
    <circle cx="0" cy="0" r="45" fill="none" stroke="var(--accent)" stroke-width="2"/>
    <rect x="-8" y="-65" width="16" height="20" fill="var(--accent)" rx="2"/>
    <rect x="-8" y="45" width="16" height="20" fill="var(--accent)" rx="2"/>
    <rect x="-65" y="-8" width="20" height="16" fill="var(--accent)" rx="2"/>
    <rect x="45" y="-8" width="20" height="16" fill="var(--accent)" rx="2"/>
    <rect x="-50" y="-50" width="16" height="16" fill="var(--accent)" rx="2" transform="rotate(45 -42 -42)"/>
    <rect x="34" y="-50" width="16" height="16" fill="var(--accent)" rx="2" transform="rotate(45 42 -42)"/>
    <rect x="-50" y="34" width="16" height="16" fill="var(--accent)" rx="2" transform="rotate(45 -42 42)"/>
    <rect x="34" y="34" width="16" height="16" fill="var(--accent)" rx="2" transform="rotate(45 42 42)"/>
  </g>
  <!-- Medium gear bottom-right -->
  <g opacity="0.12" transform="translate(1100, 700)">
    <circle cx="0" cy="0" r="40" fill="none" stroke="var(--muted)" stroke-width="6"/>
    <circle cx="0" cy="0" r="30" fill="none" stroke="var(--muted)" stroke-width="1.5"/>
    <rect x="-5" y="-45" width="10" height="15" fill="var(--muted)" rx="1"/>
    <rect x="-5" y="30" width="10" height="15" fill="var(--muted)" rx="1"/>
    <rect x="-45" y="-5" width="15" height="10" fill="var(--muted)" rx="1"/>
    <rect x="30" y="-5" width="15" height="10" fill="var(--muted)" rx="1"/>
  </g>
  <!-- Small gear center-right -->
  <g opacity="0.1" transform="translate(950, 200)">
    <circle cx="0" cy="0" r="25" fill="none" stroke="var(--muted-dark)" stroke-width="4"/>
    <rect x="-3" y="-30" width="6" height="10" fill="var(--muted-dark)" rx="1"/>
    <rect x="-3" y="20" width="6" height="10" fill="var(--muted-dark)" rx="1"/>
    <rect x="-30" y="-3" width="10" height="6" fill="var(--muted-dark)" rx="1"/>
    <rect x="20" y="-3" width="10" height="6" fill="var(--muted-dark)" rx="1"/>
  </g>
  <!-- Grid lines for tech feel -->
  <g opacity="0.05" stroke="var(--accent)" stroke-width="1">
    <line x1="0" y1="100" x2="1200" y2="100"/>
    <line x1="0" y1="200" x2="1200" y2="200"/>
    <line x1="0" y1="400" x2="1200" y2="400"/>
    <line x1="0" y1="600" x2="1200" y2="600"/>
    <line x1="150" y1="0" x2="150" y2="800"/>
    <line x1="300" y1="0" x2="300" y2="800"/>
    <line x1="600" y1="0" x2="600" y2="800"/>
    <line x1="900" y1="0" x2="900" y2="800"/>
  </g>
</svg>'''


@app.route('/debug')
def debug():
    items = fetch_items()[:3]
    return jsonify([{
        'title': it.title,
        'summary': it.summary,
        'image_url': it.image_url,
        'color_bg': it.color_bg,
        'source': it.source,
    } for it in items])


@app.route('/api/items')
def api_items():
    """API endpoint for loading more items via AJAX."""
    offset = request.args.get('offset', 0, type=int)
    limit = request.args.get('limit', MAX_ITEMS, type=int)
    items = fetch_items(fetch_from_page=False)
    
    items_slice = items[offset:offset + limit]
    return jsonify({
        'items': [{
            'title': it.title,
            'url': it.url,
            'summary': it.summary,
            'image_url': it.image_url,
            'source': it.source,
            'domain': it.domain,
            'placeholder_index': it.placeholder_index,
            'published_at': it.published_at.strftime('%d-%m-%Y'),
            'reading_time': max(1, len(it.summary.split()) // 200) if it.summary else 1,
        } for it in items_slice],
        'has_more': offset + limit < len(items),
        'total': len(items),
    })


TEMPLATE = """
<!doctype html>
<html>
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>AI News</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
      :root {
        /* Dark mode (default) */
        --bg-primary: #0f172a;
        --bg-secondary: #1e293b;
        --bg-card: #1e293b;
        --text-primary: #e2e8f0;
        --text-secondary: #cbd5e1;
        --text-muted: #94a3b8;
        --border: #334155;
        --border-hover: #475569;
        --accent: #3b82f6;
        --accent-hover: #2563eb;
        --muted: #64748b;
        --muted-dark: #475569;
        --shadow: rgba(0,0,0,0.3);
        --shadow-hover: rgba(0,0,0,0.4);
        --gradient-start: #0f172a;
        --gradient-end: #1e293b;
      }
      
      [data-theme="light"] {
        --bg-primary: #f8fafc;
        --bg-secondary: #ffffff;
        --bg-card: #ffffff;
        --text-primary: #1e293b;
        --text-secondary: #475569;
        --text-muted: #64748b;
        --border: #e2e8f0;
        --border-hover: #cbd5e1;
        --accent: #3b82f6;
        --accent-hover: #2563eb;
        --muted: #94a3b8;
        --muted-dark: #cbd5e1;
        --shadow: rgba(0,0,0,0.1);
        --shadow-hover: rgba(0,0,0,0.15);
        --gradient-start: #f8fafc;
        --gradient-end: #e2e8f0;
      }
      
      * { margin: 0; padding: 0; box-sizing: border-box; }
      
      body { 
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', sans-serif;
        background: var(--bg-primary);
        color: var(--text-primary);
        padding: 2rem 1rem;
        min-height: 100vh;
        position: relative;
        transition: background 0.3s ease, color 0.3s ease;
      }
      
      body::before {
        content: '';
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: linear-gradient(135deg, var(--gradient-start) 0%, var(--gradient-end) 100%);
        z-index: -2;
        transition: background 0.3s ease;
      }
      
      .gear-background {
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        z-index: -1;
        opacity: 0.3;
        pointer-events: none;
      }
      
      [data-theme="light"] .gear-background {
        opacity: 0.15;
      }
      
      .container { 
        max-width: 1400px; 
        margin: 0 auto;
        position: relative;
        z-index: 10;
      }
      
      /* Header */
      header {
        display: flex;
        flex-direction: column;
        gap: 1.5rem;
        margin-bottom: 2rem;
        background: var(--bg-secondary);
        padding: 2rem;
        border-radius: 16px;
        border: 1px solid var(--border);
        box-shadow: 0 10px 30px var(--shadow);
        transition: all 0.3s ease;
      }
      
      .header-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 1rem;
      }
      
      h1 { 
        color: var(--text-primary);
        font-size: 2.5rem;
        font-weight: 700;
        letter-spacing: -0.02em;
      }
      
      .header-actions {
        display: flex;
        gap: 0.75rem;
        align-items: center;
      }

      /* Navigation */
      .nav-links {
        display: flex;
        gap: 1rem;
        margin-top: 1rem;
        border-bottom: 1px solid var(--border);
        padding-bottom: 0px;
      }

      .nav-link {
        text-decoration: none;
        color: var(--text-muted);
        font-weight: 600;
        padding: 0.5rem 1rem;
        border-bottom: 2px solid transparent;
        transition: all 0.3s ease;
      }

      .nav-link:hover {
        color: var(--text-primary);
      }

      .nav-link.active {
        color: var(--accent);
        border-bottom-color: var(--accent);
      }
      
      /* Theme toggle */
      .theme-toggle {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 8px;
        padding: 10px 12px;
        cursor: pointer;
        transition: all 0.3s ease;
        display: flex;
        align-items: center;
        justify-content: center;
      }
      
      .theme-toggle:hover {
        border-color: var(--accent);
        transform: translateY(-2px);
      }
      
      .theme-toggle svg {
        width: 20px;
        height: 20px;
        fill: var(--text-muted);
        transition: fill 0.3s ease;
      }
      
      .theme-toggle:hover svg {
        fill: var(--accent);
      }
      
      .sun-icon { display: none; }
      .moon-icon { display: block; }
      
      [data-theme="light"] .sun-icon { display: block; }
      [data-theme="light"] .moon-icon { display: none; }
      
      .refresh {
        text-decoration: none;
        padding: 10px 20px;
        background: var(--accent);
        color: white;
        border-radius: 8px;
        transition: all 0.3s ease;
        border: none;
        cursor: pointer;
        font-size: 0.9rem;
        font-weight: 600;
        display: flex;
        align-items: center;
        gap: 0.5rem;
      }
      
      .refresh:hover { 
        background: var(--accent-hover);
        transform: translateY(-2px);
        box-shadow: 0 8px 16px rgba(59, 130, 246, 0.3);
      }
      
      /* Toolbar */
      .toolbar {
        display: flex;
        gap: 1rem;
        flex-wrap: wrap;
        align-items: center;
      }
      
      .search-box {
        flex: 1;
        min-width: 200px;
        position: relative;
      }
      
      .search-box input {
        width: 100%;
        padding: 12px 16px 12px 44px;
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 8px;
        color: var(--text-primary);
        font-size: 0.95rem;
        transition: all 0.3s ease;
      }
      
      .search-box input:focus {
        outline: none;
        border-color: var(--accent);
        box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
      }
      
      .search-box input::placeholder {
        color: var(--text-muted);
      }
      
      .search-box svg {
        position: absolute;
        left: 14px;
        top: 50%;
        transform: translateY(-50%);
        width: 18px;
        height: 18px;
        fill: var(--text-muted);
      }
      
      .filter-group {
        display: flex;
        gap: 0.5rem;
        flex-wrap: wrap;
      }
      
      .filter-select {
        padding: 12px 16px;
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 8px;
        color: var(--text-primary);
        font-size: 0.9rem;
        cursor: pointer;
        transition: all 0.3s ease;
      }
      
      .filter-select:focus {
        outline: none;
        border-color: var(--accent);
      }
      
      .filter-btn {
        padding: 10px 16px;
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 8px;
        color: var(--text-muted);
        font-size: 0.85rem;
        cursor: pointer;
        transition: all 0.3s ease;
        display: flex;
        align-items: center;
        gap: 0.5rem;
      }
      
      .filter-btn:hover {
        border-color: var(--accent);
        color: var(--accent);
      }
      
      .filter-btn.active {
        background: var(--accent);
        border-color: var(--accent);
        color: white;
      }
      
      .filter-btn svg {
        width: 16px;
        height: 16px;
        fill: currentColor;
      }
      
      /* Articles Grid */
      .articles { 
        display: grid; 
        grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); 
        gap: 1.5rem;
      }
      
      .article-card {
        background: var(--bg-card);
        border-radius: 12px;
        overflow: hidden;
        border: 1px solid var(--border);
        box-shadow: 0 4px 12px var(--shadow);
        transition: all 0.3s ease;
        display: flex;
        flex-direction: column;
        height: 100%;
        position: relative;
      }
      
      .article-card:hover { 
        transform: translateY(-6px);
        box-shadow: 0 16px 32px var(--shadow-hover);
        border-color: var(--border-hover);
      }
      
      .article-card.hidden {
        display: none;
      }
      
      .article-image {
        width: 100%;
        height: 200px;
        background: linear-gradient(135deg, var(--muted-dark) 0%, var(--border) 100%);
        overflow: hidden;
        display: flex;
        align-items: center;
        justify-content: center;
        position: relative;
      }
      
      .article-image img { 
        width: 100%; 
        height: 100%; 
        object-fit: cover; 
      }
      
      .article-image.no-image { 
        font-size: 4rem; 
        color: var(--muted);
      }
      
      /* Bookmark button */
      .bookmark-btn {
        position: absolute;
        top: 12px;
        right: 12px;
        background: rgba(0,0,0,0.5);
        border: none;
        border-radius: 50%;
        width: 36px;
        height: 36px;
        cursor: pointer;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: all 0.3s ease;
        z-index: 10;
      }
      
      .bookmark-btn:hover {
        background: rgba(0,0,0,0.7);
        transform: scale(1.1);
      }
      
      .bookmark-btn svg {
        width: 18px;
        height: 18px;
        fill: none;
        stroke: white;
        stroke-width: 2;
        transition: all 0.3s ease;
      }
      
      .bookmark-btn.bookmarked svg {
        fill: #fbbf24;
        stroke: #fbbf24;
      }
      
      .article-content { 
        padding: 1.5rem; 
        flex: 1; 
        display: flex; 
        flex-direction: column;
      }
      
      .article-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 0.5rem;
        margin-bottom: 0.5rem;
      }
      
      .reading-time {
        font-size: 0.75rem;
        color: var(--text-muted);
        background: var(--bg-primary);
        padding: 4px 8px;
        border-radius: 4px;
        white-space: nowrap;
      }
      
      .article-title {
        font-size: 1.1rem;
        font-weight: 600;
        color: var(--text-primary);
        margin-bottom: 0.75rem;
        line-height: 1.4;
        text-decoration: none;
        display: block;
        transition: color 0.2s ease;
      }
      
      .article-title:hover { 
        color: var(--accent);
      }
      
      .article-summary {
        font-size: 0.875rem;
        color: var(--text-secondary);
        margin-bottom: 1rem;
        flex: 1;
        line-height: 1.6;
      }
      
      .article-footer {
        display: flex;
        justify-content: space-between;
        align-items: center;
        border-top: 1px solid var(--border);
        padding-top: 1rem;
        margin-top: auto;
      }
      
      .article-meta {
        font-size: 0.8rem;
        color: var(--text-muted);
      }
      
      .article-source { 
        font-weight: 600; 
        color: var(--accent);
      }
      
      /* Share buttons */
      .share-buttons {
        display: flex;
        gap: 0.5rem;
      }
      
      .share-btn {
        background: transparent;
        border: 1px solid var(--border);
        border-radius: 6px;
        width: 32px;
        height: 32px;
        cursor: pointer;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: all 0.2s ease;
      }
      
      .share-btn:hover {
        border-color: var(--accent);
        background: var(--accent);
      }
      
      .share-btn svg {
        width: 14px;
        height: 14px;
        fill: var(--text-muted);
        transition: fill 0.2s ease;
      }
      
      .share-btn:hover svg {
        fill: white;
      }
      
      /* Load more */
      .load-more-container {
        display: flex;
        justify-content: center;
        margin-top: 2rem;
      }
      
      .load-more {
        padding: 14px 32px;
        background: var(--bg-secondary);
        border: 1px solid var(--border);
        border-radius: 8px;
        color: var(--text-primary);
        font-size: 0.95rem;
        font-weight: 600;
        cursor: pointer;
        transition: all 0.3s ease;
      }
      
      .load-more:hover {
        border-color: var(--accent);
        background: var(--accent);
        color: white;
        transform: translateY(-2px);
      }
      
      .load-more:disabled {
        opacity: 0.5;
        cursor: not-allowed;
        transform: none;
      }
      
      .load-more.loading {
        pointer-events: none;
      }
      
      /* Stats bar */
      .stats-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 1rem 0;
        margin-bottom: 1rem;
        color: var(--text-muted);
        font-size: 0.9rem;
      }
      
      .no-items { 
        text-align: center; 
        color: var(--text-secondary); 
        font-size: 1.1rem; 
        padding: 3rem;
        background: var(--bg-secondary);
        border-radius: 12px;
        border: 1px solid var(--border);
      }
      
      /* Video specific */
      .play-icon {
        position: absolute;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        width: 60px;
        height: 60px;
        background: rgba(0,0,0,0.6);
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: all 0.3s ease;
        border: 2px solid white;
      }
      
      .article-card:hover .play-icon {
        background: var(--accent);
        transform: translate(-50%, -50%) scale(1.1);
        border-color: transparent;
      }
      
      .play-icon svg {
        width: 24px;
        height: 24px;
        fill: white;
        margin-left: 4px; /* optical center */
      }
      
      /* Toast notification */
      .toast {
        position: fixed;
        bottom: 2rem;
        left: 50%;
        transform: translateX(-50%) translateY(100px);
        background: var(--bg-card);
        border: 1px solid var(--border);
        padding: 12px 24px;
        border-radius: 8px;
        box-shadow: 0 10px 30px var(--shadow);
        color: var(--text-primary);
        font-size: 0.9rem;
        z-index: 1000;
        opacity: 0;
        transition: all 0.3s ease;
      }
      
      .toast.show {
        transform: translateX(-50%) translateY(0);
        opacity: 1;
      }
      
      /* Mobile responsiveness */
      @media (max-width: 768px) {
        body {
          padding: 1rem 0.75rem;
        }
        
        header {
          padding: 1.25rem;
        }
        
        h1 {
          font-size: 1.75rem;
        }
        
        .header-top {
          flex-direction: column;
          align-items: stretch;
        }
        
        .header-actions {
          justify-content: flex-end;
        }
        
        .toolbar {
          flex-direction: column;
        }
        
        .search-box {
          width: 100%;
        }
        
        .filter-group {
          width: 100%;
          justify-content: space-between;
        }
        
        .filter-select {
          flex: 1;
        }
        
        .articles {
          grid-template-columns: 1fr;
          gap: 1rem;
        }
        
        .article-content {
          padding: 1.25rem;
        }
        
        .share-buttons {
          gap: 0.25rem;
        }
        
        .share-btn {
          width: 28px;
          height: 28px;
        }
      }
      
      @media (max-width: 480px) {
        .filter-group {
          flex-direction: column;
        }
        
        .filter-btn {
          justify-content: center;
        }
      }
    </style>
  </head>
  <body>
    <div class="gear-background">""" + GEAR_SVG + """</div>
    <div class="container">
      <header>
        <div class="header-top">
          <h1>🤖 AI News</h1>
          <div class="header-actions">
            <button class="theme-toggle" onclick="toggleTheme()" title="Toggle dark/light mode">
              <svg class="sun-icon" viewBox="0 0 24 24"><path d="M12 7a5 5 0 100 10 5 5 0 000-10zM12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/></svg>
              <svg class="moon-icon" viewBox="0 0 24 24"><path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z"/></svg>
            </button>
            <button class="refresh" onclick="location.reload()">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor"><path d="M17.65 6.35A7.958 7.958 0 0012 4c-4.42 0-7.99 3.58-7.99 8s3.57 8 7.99 8c3.73 0 6.84-2.55 7.73-6h-2.08A5.99 5.99 0 0112 18c-3.31 0-6-2.69-6-6s2.69-6 6-6c1.66 0 3.14.69 4.22 1.78L13 11h7V4l-2.35 2.35z"/></svg>
              Refresh
            </button>
          </div>
        </div>
        <nav class="nav-links">
          <a href="/" class="nav-link {% if page == 'news' %}active{% endif %}">Nieuws</a>
          <a href="/videos" class="nav-link {% if page == 'videos' %}active{% endif %}">Video's</a>
        </nav>

        <div class="toolbar">
          <div class="search-box">
            <svg viewBox="0 0 24 24"><path d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" stroke="currentColor" stroke-width="2" fill="none"/></svg>
            <input type="text" id="searchInput" placeholder="Zoeken in artikelen..." oninput="filterArticles()">
          </div>
          <div class="filter-group">
            <select class="filter-select" id="sourceFilter" onchange="filterArticles()">
              <option value="">Alle bronnen</option>
              {% for source in sources %}
                <option value="{{ source }}">{{ source }}</option>
              {% endfor %}
            </select>
            <button class="filter-btn" id="bookmarkFilter" onclick="toggleBookmarkFilter()">
              <svg viewBox="0 0 24 24"><path d="M19 21l-7-5-7 5V5a2 2 0 012-2h10a2 2 0 012 2z"/></svg>
              Bookmarks
            </button>
          </div>
        </div>
      </header>
      
      <div class="stats-bar">
        <span id="itemCount">{{ items|length }} artikelen</span>
        <span id="filterStatus"></span>
      </div>
      
      <main>
        {% if items %}
          {% if page == 'videos' %}
            <div class="articles">
            {% for vid in items %}
              <div class="article-card">
                <div class="article-image">
                  <a href="{{ vid.url }}" target="_blank" style="display:block;width:100%;height:100%">
                    <img src="{{ vid.thumbnail_url }}" alt="{{ vid.title }}" loading="lazy">
                    <div class="play-icon">
                      <svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg>
                    </div>
                  </a>
                </div>
                <div class="article-content">
                   <div class="article-header">
                    <span class="reading-time">Video</span>
                  </div>
                  <a href="{{ vid.url }}" target="_blank" class="article-title">{{ vid.title }}</a>
                  <p class="article-summary">{{ vid.summary|truncate(150) if vid.summary else '' }}</p>
                  <div class="article-footer">
                    <div class="article-meta">
                      <span class="article-source">{{ vid.channel_name }}</span>
                      <span> · {{ vid.published_at.strftime('%d-%m-%Y') }}</span>
                    </div>
                  </div>
                </div>
              </div>
            {% endfor %}
            </div>
          {% else %}
            <div class="articles" id="articlesGrid">
            {% for it in items %}
            <div class="article-card" data-source="{{ it.domain }}" data-title="{{ it.title|lower }}" data-summary="{{ it.summary|lower if it.summary else '' }}" data-url="{{ it.url }}">
              <div class="article-image">
                <button class="bookmark-btn" onclick="toggleBookmark(this, '{{ it.url }}')" title="Bookmark">
                  <svg viewBox="0 0 24 24"><path d="M19 21l-7-5-7 5V5a2 2 0 012-2h10a2 2 0 012 2z"/></svg>
                </button>
                {% if it.image_url %}
                  <img src="{{ it.image_url }}" alt="{{ it.title }}" loading="lazy" onerror="this.parentElement.innerHTML = '<svg width=\"220\" height=\"220\" viewBox=\"-150 -150 300 300\" xmlns=\"http://www.w3.org/2000/svg\" style=\"width:100%;height:100%\"><defs><radialGradient id=\"nodeGrad\" cx=\"30%\" cy=\"30%\"><stop offset=\"0%\" style=\"stop-color:#60a5fa;stop-opacity:1\" /><stop offset=\"100%\" style=\"stop-color:#3b82f6;stop-opacity:1\" /></radialGradient></defs><rect width=\"220\" height=\"220\" fill=\"#1e293b\"/><g transform=\"translate(110,110)\"><circle cx=\"0\" cy=\"0\" r=\"20\" fill=\"#3b82f6\" opacity=\"0.8\"/><circle cx=\"-80\" cy=\"-60\" r=\"12\" fill=\"#60a5fa\" opacity=\"0.6\"/><circle cx=\"80\" cy=\"-60\" r=\"12\" fill=\"#60a5fa\" opacity=\"0.6\"/><circle cx=\"-80\" cy=\"60\" r=\"12\" fill=\"#60a5fa\" opacity=\"0.6\"/><circle cx=\"80\" cy=\"60\" r=\"12\" fill=\"#60a5fa\" opacity=\"0.6\"/><line x1=\"0\" y1=\"0\" x2=\"-80\" y2=\"-60\" stroke=\"#3b82f6\" stroke-width=\"2\" opacity=\"0.4\"/><line x1=\"0\" y1=\"0\" x2=\"80\" y2=\"-60\" stroke=\"#3b82f6\" stroke-width=\"2\" opacity=\"0.4\"/><line x1=\"0\" y1=\"0\" x2=\"-80\" y2=\"60\" stroke=\"#3b82f6\" stroke-width=\"2\" opacity=\"0.4\"/><line x1=\"0\" y1=\"0\" x2=\"80\" y2=\"60\" stroke=\"#3b82f6\" stroke-width=\"2\" opacity=\"0.4\"/><text x=\"0\" y=\"120\" font-size=\"16\" fill=\"#94a3b8\" text-anchor=\"middle\" font-family=\"Arial, sans-serif\">AI</text></g></svg>';">
                {% else %}
                  <img src="{{ url_for('static', filename='images/ai_' + it.placeholder_index|string + '.png') }}" alt="AI Placeholder" loading="lazy">
                {% endif %}
              </div>
              <div class="article-content">
                <div class="article-header">
                  <span class="reading-time">~{{ (it.summary.split()|length // 200) if it.summary and (it.summary.split()|length // 200) > 0 else 1 }} min</span>
                </div>
                <a href="{{ it.url }}" target="_blank" class="article-title">{{ it.title }}</a>
                {% if it.summary %}
                  <p class="article-summary">{{ it.summary }}</p>
                {% endif %}
                <div class="article-footer">
                  <div class="article-meta">
                    <span class="article-source">{{ it.domain }}</span>
                    <span> · {{ it.published_at.strftime('%d-%m-%Y') }}</span>
                  </div>
                  <div class="share-buttons">
                    <button class="share-btn" onclick="shareLinkedIn('{{ it.url }}', '{{ it.title|replace("'", "") }}')" title="Share on LinkedIn">
                      <svg viewBox="0 0 24 24"><path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 01-2.063-2.065 2.064 2.064 0 112.063 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/></svg>
                    </button>
                    <button class="share-btn" onclick="shareTwitter('{{ it.url }}', '{{ it.title|replace("'", "") }}')" title="Share on X">
                      <svg viewBox="0 0 24 24"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
                    </button>
                    <button class="share-btn" onclick="copyLink('{{ it.url }}')" title="Copy link">
                      <svg viewBox="0 0 24 24"><path d="M10 13a5 5 0 007.54.54l3-3a5 5 0 00-7.07-7.07l-1.72 1.71M14 11a5 5 0 00-7.54-.54l-3 3a5 5 0 007.07 7.07l1.71-1.71" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round"/></svg>
                    </button>
                  </div>
                </div>
              </div>
            </div>
          {% endfor %}
          </div>
          
          {% if has_more %}
          <div class="load-more-container">
            <button class="load-more" id="loadMoreBtn" onclick="loadMore()">Meer laden</button>
          </div>
          {% endif %}
          {% endif %}
        {% else %}
          <div class="no-items">Geen items gevonden in de afgelopen periode.</div>
        {% endif %}
      </main>
    </div>
    
    <div class="toast" id="toast"></div>
    
    <script>
      // State
      let currentOffset = {{ items|length }};
      let showBookmarksOnly = false;
      
      // Theme toggle
      function toggleTheme() {
        const html = document.documentElement;
        const currentTheme = html.getAttribute('data-theme');
        const newTheme = currentTheme === 'light' ? 'dark' : 'light';
        html.setAttribute('data-theme', newTheme);
        localStorage.setItem('theme', newTheme);
      }
      
      // Initialize theme
      (function() {
        const savedTheme = localStorage.getItem('theme') || 'dark';
        document.documentElement.setAttribute('data-theme', savedTheme);
      })();
      
      // Bookmarks
      function getBookmarks() {
        return JSON.parse(localStorage.getItem('bookmarks') || '[]');
      }
      
      function toggleBookmark(btn, url) {
        event.stopPropagation();
        let bookmarks = getBookmarks();
        const index = bookmarks.indexOf(url);
        
        if (index > -1) {
          bookmarks.splice(index, 1);
          btn.classList.remove('bookmarked');
          showToast('Bookmark verwijderd');
        } else {
          bookmarks.push(url);
          btn.classList.add('bookmarked');
          showToast('Bookmark toegevoegd');
        }
        
        localStorage.setItem('bookmarks', JSON.stringify(bookmarks));
        if (showBookmarksOnly) filterArticles();
      }
      
      function initBookmarks() {
        const bookmarks = getBookmarks();
        document.querySelectorAll('.bookmark-btn').forEach(btn => {
          const url = btn.closest('.article-card').dataset.url;
          if (bookmarks.includes(url)) {
            btn.classList.add('bookmarked');
          }
        });
      }
      
      function toggleBookmarkFilter() {
        showBookmarksOnly = !showBookmarksOnly;
        document.getElementById('bookmarkFilter').classList.toggle('active', showBookmarksOnly);
        filterArticles();
      }
      
      // Filter articles
      function filterArticles() {
        const searchTerm = document.getElementById('searchInput').value.toLowerCase();
        const sourceFilter = document.getElementById('sourceFilter').value;
        const bookmarks = getBookmarks();
        
        const cards = document.querySelectorAll('.article-card');
        let visibleCount = 0;
        
        cards.forEach(card => {
          const title = card.dataset.title;
          const summary = card.dataset.summary;
          const source = card.dataset.source;
          const url = card.dataset.url;
          
          const matchesSearch = !searchTerm || title.includes(searchTerm) || summary.includes(searchTerm);
          const matchesSource = !sourceFilter || source === sourceFilter;
          const matchesBookmark = !showBookmarksOnly || bookmarks.includes(url);
          
          if (matchesSearch && matchesSource && matchesBookmark) {
            card.classList.remove('hidden');
            visibleCount++;
          } else {
            card.classList.add('hidden');
          }
        });
        
        document.getElementById('itemCount').textContent = visibleCount + ' artikelen';
        
        let status = [];
        if (searchTerm) status.push('zoeken: "' + searchTerm + '"');
        if (sourceFilter) status.push('bron: ' + sourceFilter);
        if (showBookmarksOnly) status.push('alleen bookmarks');
        document.getElementById('filterStatus').textContent = status.length ? '(' + status.join(', ') + ')' : '';
      }
      
      // Load more
      async function loadMore() {
        const btn = document.getElementById('loadMoreBtn');
        btn.textContent = 'Laden...';
        btn.classList.add('loading');
        
        try {
          const response = await fetch('/api/items?offset=' + currentOffset + '&limit=12');
          const data = await response.json();
          
          const grid = document.getElementById('articlesGrid');
          
          data.items.forEach(item => {
            const card = createArticleCard(item);
            grid.insertAdjacentHTML('beforeend', card);
          });
          
          currentOffset += data.items.length;
          initBookmarks();
          
          if (!data.has_more) {
            btn.style.display = 'none';
          } else {
            btn.textContent = 'Meer laden';
            btn.classList.remove('loading');
          }
        } catch (error) {
          btn.textContent = 'Fout - probeer opnieuw';
          btn.classList.remove('loading');
        }
      }
      
      function createArticleCard(item) {
        const imgHtml = item.image_url 
          ? `<img src="${item.image_url}" alt="${item.title}" loading="lazy" onerror="this.src='/static/images/ai_${item.placeholder_index}.png'">`
          : `<img src="/static/images/ai_${item.placeholder_index}.png" alt="AI Placeholder" loading="lazy">`;
        
        return `
          <div class="article-card" data-source="${item.domain}" data-title="${item.title.toLowerCase()}" data-summary="${(item.summary || '').toLowerCase()}" data-url="${item.url}">
            <div class="article-image">
              <button class="bookmark-btn" onclick="toggleBookmark(this, '${item.url}')" title="Bookmark">
                <svg viewBox="0 0 24 24"><path d="M19 21l-7-5-7 5V5a2 2 0 012-2h10a2 2 0 012 2z"/></svg>
              </button>
              ${imgHtml}
            </div>
            <div class="article-content">
              <div class="article-header">
                <span class="reading-time">~${item.reading_time} min</span>
              </div>
              <a href="${item.url}" target="_blank" class="article-title">${item.title}</a>
              ${item.summary ? `<p class="article-summary">${item.summary}</p>` : ''}
              <div class="article-footer">
                <div class="article-meta">
                  <span class="article-source">${item.domain}</span>
                  <span> · ${item.published_at}</span>
                </div>
                <div class="share-buttons">
                  <button class="share-btn" onclick="shareLinkedIn('${item.url}', '${item.title.replace(/'/g, "")}')" title="Share on LinkedIn">
                    <svg viewBox="0 0 24 24"><path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 01-2.063-2.065 2.064 2.064 0 112.063 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/></svg>
                  </button>
                  <button class="share-btn" onclick="shareTwitter('${item.url}', '${item.title.replace(/'/g, "")}')" title="Share on X">
                    <svg viewBox="0 0 24 24"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
                  </button>
                  <button class="share-btn" onclick="copyLink('${item.url}')" title="Copy link">
                    <svg viewBox="0 0 24 24"><path d="M10 13a5 5 0 007.54.54l3-3a5 5 0 00-7.07-7.07l-1.72 1.71M14 11a5 5 0 00-7.54-.54l-3 3a5 5 0 007.07 7.07l1.71-1.71" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round"/></svg>
                  </button>
                </div>
              </div>
            </div>
          </div>
        `;
      }
      
      // Share functions
      function shareLinkedIn(url, title) {
        window.open('https://www.linkedin.com/sharing/share-offsite/?url=' + encodeURIComponent(url), '_blank', 'width=600,height=400');
      }
      
      function shareTwitter(url, title) {
        window.open('https://twitter.com/intent/tweet?url=' + encodeURIComponent(url) + '&text=' + encodeURIComponent(title), '_blank', 'width=600,height=400');
      }
      
      function copyLink(url) {
        navigator.clipboard.writeText(url).then(() => {
          showToast('Link gekopieerd!');
        });
      }
      
      // Toast notification
      function showToast(message) {
        const toast = document.getElementById('toast');
        toast.textContent = message;
        toast.classList.add('show');
        setTimeout(() => toast.classList.remove('show'), 2500);
      }
      
      // Initialize
      document.addEventListener('DOMContentLoaded', initBookmarks);
    </script>
  </body>
</html>
"""


@app.route('/')
def index():
    # fetch latest items (fast mode - no external page scraping)
    items = fetch_items(fetch_from_page=False)
    
    # Get unique domains for filter dropdown
    sources = sorted(set(it.domain for it in items if it.domain))
    
    # limit to MAX_ITEMS for initial load
    display_items = items[:MAX_ITEMS]
    has_more = len(items) > MAX_ITEMS
    
    response = app.make_response(render_template_string(
        TEMPLATE, 
        items=display_items, 
        sources=sources,
        has_more=has_more,
        page='news'
    ))
    # Disable caching to force browser to fetch fresh HTML
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response


@app.route('/videos')
def videos():
    videos_list = fetch_videos()
    
    response = app.make_response(render_template_string(
        TEMPLATE,
        items=videos_list,
        page='videos',
        has_more=False,
        sources=[]
    ))
    return response


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--test', action='store_true', help='Run a self-test and exit')
    parser.add_argument('--host', default='0.0.0.0')
    parser.add_argument('--port', default=int(os.environ.get("PORT", 5000)), type=int)
    args = parser.parse_args()

    if args.test:
        # simple test using Flask test client
        with app.test_client() as c:
            resp = c.get('/')
            print('Status:', resp.status_code)
            html = resp.get_data(as_text=True)
            snippet = html[:400].replace('\n',' ')
            print('HTML snippet:', snippet)
    else:
        # Launch in a new browser tab and run server
        try:
            webbrowser.open_new_tab(f'http://{args.host}:{args.port}')
        except Exception:
            pass
        if args.host == '0.0.0.0':
            import socket
            try:
                hostname = socket.gethostname()
                local_ip = socket.gethostbyname(hostname)
                print(f" * Public access enabled. Shared on LAN: http://{local_ip}:{args.port}")
            except:
                pass
        
        app.run(host=args.host, port=args.port)
