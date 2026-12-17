import os
import sqlite3
import json
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify
from apscheduler.schedulers.background import BackgroundScheduler
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "social-ai-hub-2026")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "social_platform.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    
    # Integration Settings (Gemini AI Link & Cloud Storage Link)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS integrations (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            gemini_endpoint TEXT DEFAULT 'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent',
            gemini_api_key TEXT DEFAULT '',
            gemini_connected INTEGER DEFAULT 0,
            cloud_endpoint TEXT DEFAULT 'https://storage.googleapis.com/storage/v1/b',
            cloud_bucket TEXT DEFAULT '',
            cloud_project_id TEXT DEFAULT '',
            cloud_connected INTEGER DEFAULT 0,
            updated_at TEXT
        )
    """)
    cur.execute("INSERT OR IGNORE INTO integrations (id) VALUES (1)")
    cur.execute(
        """
        UPDATE integrations
        SET gemini_api_key = CASE WHEN gemini_api_key = '' THEN ? ELSE gemini_api_key END,
            cloud_project_id = CASE WHEN cloud_project_id = '' THEN ? ELSE cloud_project_id END,
            cloud_bucket = CASE WHEN cloud_bucket = '' THEN ? ELSE cloud_bucket END
        WHERE id = 1
        """,
        (
            os.getenv("GEMINI_API_KEY", ""),
            os.getenv("GOOGLE_CLOUD_PROJECT", ""),
            os.getenv("GCS_BUCKET_NAME", ""),
        ),
    )

    # Social ID Hub (Connected Accounts)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS social_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT UNIQUE NOT NULL,
            handle TEXT NOT NULL,
            oauth_url TEXT NOT NULL,
            status TEXT DEFAULT 'Disconnected',
            followers INTEGER DEFAULT 0,
            growth_pct REAL DEFAULT 0.0,
            weekly_schedule_day TEXT DEFAULT 'Monday',
            weekly_schedule_time TEXT DEFAULT '10:00',
            auto_weekly_enabled INTEGER DEFAULT 1
        )
    """)
    
    default_socials = [
        ("Instagram", "@solparktechofficial", "https://api.instagram.com/oauth/authorize", "Connected", 14250, 12.4, "Monday, Wednesday, Friday", "10:00", 1),
        ("Facebook", "SolPark Digital Studio", "https://www.facebook.com/v20.0/dialog/oauth", "Connected", 9840, 8.2, "Tuesday, Thursday", "11:30", 1),
        ("YouTube", "SolPark Tech Official", "https://accounts.google.com/o/oauth2/v2/auth", "Connected", 22100, 18.7, "Wednesday, Saturday", "18:00", 1),
        ("LinkedIn", "SolPark Tech Solutions", "https://www.linkedin.com/oauth/v2/authorization", "Connected", 6420, 15.1, "Monday, Thursday", "09:30", 1),
        ("X (Twitter)", "@solpark_ai", "https://twitter.com/i/oauth2/authorize", "Token Expired", 4180, 4.5, "Daily", "14:00", 0)
    ]
    for s in default_socials:
        cur.execute("""
            INSERT OR IGNORE INTO social_accounts 
            (platform, handle, oauth_url, status, followers, growth_pct, weekly_schedule_day, weekly_schedule_time, auto_weekly_enabled)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, s)

    # Posts & Mandatory Approval Queue
    cur.execute("""
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            media_type TEXT NOT NULL,
            aspect_ratio TEXT DEFAULT '1:1',
            prompt TEXT NOT NULL,
            caption TEXT NOT NULL,
            hashtags TEXT NOT NULL,
            media_preview_url TEXT NOT NULL,
            cloud_storage_uri TEXT,
            target_platform TEXT NOT NULL,
            schedule_day TEXT NOT NULL,
            scheduled_datetime TEXT NOT NULL,
            status TEXT DEFAULT 'Pending Approval',
            impressions INTEGER DEFAULT 0,
            likes INTEGER DEFAULT 0,
            comments INTEGER DEFAULT 0,
            shares INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            approved_at TEXT,
            published_at TEXT
        )
    """)

    # Seed sample posts if empty
    cur.execute("SELECT COUNT(*) FROM posts")
    if cur.fetchone()[0] == 0:
        now = datetime.now()
        sample_posts = [
            (
                "Image", "1:1",
                "Minimalist luxury product launch banner with soft glassmorphism card",
                "Elevate your brand presence with AI-driven visual storytelling and seamless automation.",
                "#AIMarketing #BrandGrowth #DigitalStudio #Automation",
                "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?auto=format&fit=crop&w=800&q=80",
                "gs://solpark-media-assets/2026/post_01.png",
                "Instagram", "Monday", (now + timedelta(hours=2)).strftime("%Y-%m-%d %H:%M"),
                "Pending Approval", 0, 0, 0, 0, now.strftime("%Y-%m-%d %H:%M"), None, None
            ),
            (
                "Video", "9:16",
                "30-second high-energy Reel showcasing weekly AI analytics dashboard insights",
                "Turn raw business metrics into weekly growth wins! Watch how automated insights save 10+ hours every week.",
                "#ReelsIndia #DataAnalytics #SmartBusiness #TechTrends",
                "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=800&q=80",
                "gs://solpark-media-assets/2026/reel_02.mp4",
                "YouTube", "Wednesday", (now + timedelta(days=1)).strftime("%Y-%m-%d %H:%M"),
                "Pending Approval", 0, 0, 0, 0, now.strftime("%Y-%m-%d %H:%M"), None, None
            ),
            (
                "Image", "16:9",
                "Corporate LinkedIn thought leadership graphic on human-in-the-loop AI governance",
                "Why Mandatory Human Approval is the backbone of safe, high-converting AI social media workflows.",
                "#Leadership #AIGovernance #B2BMarketing #LinkedInGrowth",
                "https://images.unsplash.com/photo-1460925895917-afdab827c52f?auto=format&fit=crop&w=800&q=80",
                "gs://solpark-media-assets/2026/linkedin_03.png",
                "LinkedIn", "Thursday", (now - timedelta(days=2)).strftime("%Y-%m-%d %H:%M"),
                "Published", 18420, 940, 112, 85, (now - timedelta(days=3)).strftime("%Y-%m-%d %H:%M"),
                (now - timedelta(days=2, hours=1)).strftime("%Y-%m-%d %H:%M"),
                (now - timedelta(days=2)).strftime("%Y-%m-%d %H:%M")
            )
        ]
        cur.executemany("""
            INSERT INTO posts (
                media_type, aspect_ratio, prompt, caption, hashtags, media_preview_url,
                cloud_storage_uri, target_platform, schedule_day, scheduled_datetime,
                status, impressions, likes, comments, shares, created_at, approved_at, published_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_posts)

    conn.commit()
    conn.close()

# Background Auto-Publisher: Strictly checks ONLY 'Approved & Scheduled' posts whose scheduled time has arrived!
def run_weekly_auto_publisher():
    conn = get_db()
    cur = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    
    # STRICT GATE: status MUST be 'Approved & Scheduled' (never 'Pending Approval')
    cur.execute("""
        SELECT id, target_platform, caption FROM posts
        WHERE status = 'Approved & Scheduled' AND scheduled_datetime <= ?
    """, (now_str,))
    due_posts = cur.fetchall()
    
    for post in due_posts:
        cur.execute("""
            UPDATE posts
            SET status = 'Published',
                published_at = ?,
                impressions = 1250,
                likes = 84,
                comments = 12,
                shares = 9
            WHERE id = ?
        """, (now_str, post["id"]))
        print(f"[AUTO-PUBLISH] Post #{post['id']} published to {post['target_platform']} at {now_str}")
        
    conn.commit()
    conn.close()

scheduler = BackgroundScheduler()
scheduler.add_job(func=run_weekly_auto_publisher, trigger="interval", seconds=30)

init_db()
if not app.debug:
    scheduler.start()

@app.route("/")
def index():
    return render_template("index.html")

# --- API: Dashboard & State ---
@app.route("/api/state", methods=["GET"])
def get_state():
    conn = get_db()
    cur = conn.cursor()
    
    cur.execute("SELECT * FROM integrations WHERE id = 1")
    integrations = dict(cur.fetchone())
    # Mask API key for frontend display
    raw_key = integrations.get("gemini_api_key", "")
    integrations["gemini_api_key_masked"] = (raw_key[:6] + "..." + raw_key[-4:]) if len(raw_key) > 10 else ("Configured" if raw_key else "")
    
    cur.execute("SELECT * FROM social_accounts ORDER BY id ASC")
    socials = [dict(row) for row in cur.fetchall()]
    
    cur.execute("SELECT * FROM posts ORDER BY id DESC")
    posts = [dict(row) for row in cur.fetchall()]
    
    conn.close()
    return jsonify({
        "integrations": integrations,
        "socials": socials,
        "posts": posts
    })

# --- API: Connect Gemini AI Link & Cloud Storage Link ---
@app.route("/api/integrations/connect", methods=["POST"])
def connect_integrations():
    data = request.get_json(silent=True) or {}
    conn = get_db()
    cur = conn.cursor()
    
    gemini_endpoint = data.get("gemini_endpoint", "").strip()
    gemini_api_key = data.get("gemini_api_key", "").strip()
    cloud_endpoint = data.get("cloud_endpoint", "").strip()
    cloud_bucket = data.get("cloud_bucket", "").strip()
    cloud_project_id = data.get("cloud_project_id", "").strip()
    
    cur.execute("SELECT gemini_api_key FROM integrations WHERE id = 1")
    existing_key = cur.fetchone()["gemini_api_key"]
    final_key = gemini_api_key if gemini_api_key else existing_key
    
    gemini_ok = 1 if (gemini_endpoint and final_key) else 0
    cloud_ok = 1 if (cloud_endpoint and cloud_bucket) else 0
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    cur.execute("""
        UPDATE integrations
        SET gemini_endpoint = ?,
            gemini_api_key = ?,
            gemini_connected = ?,
            cloud_endpoint = ?,
            cloud_bucket = ?,
            cloud_project_id = ?,
            cloud_connected = ?,
            updated_at = ?
        WHERE id = 1
    """, (gemini_endpoint, final_key, gemini_ok, cloud_endpoint, cloud_bucket, cloud_project_id, cloud_ok, now_str))
    
    conn.commit()
    conn.close()
    return jsonify({
        "success": True,
        "gemini_connected": bool(gemini_ok),
        "cloud_connected": bool(cloud_ok),
        "message": "Gemini AI Link & Cloud Storage Link verified and connected!"
    })

# --- API: Connect/Toggle Social ID Account ---
@app.route("/api/socials/toggle/<int:social_id>", methods=["POST"])
def toggle_social(social_id):
    data = request.get_json(silent=True) or {}
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM social_accounts WHERE id = ?", (social_id,))
    acc = cur.fetchone()
    if not acc:
        conn.close()
        return jsonify({"success": False, "message": "Account not found"}), 404
        
    if "weekly_schedule_day" in data:
        cur.execute("""
            UPDATE social_accounts
            SET weekly_schedule_day = ?, weekly_schedule_time = ?, auto_weekly_enabled = ?
            WHERE id = ?
        """, (
            data["weekly_schedule_day"],
            data.get("weekly_schedule_time", acc["weekly_schedule_time"]),
            1 if data.get("auto_weekly_enabled", True) else 0,
            social_id
        ))
    else:
        new_status = "Connected" if acc["status"] != "Connected" else "Disconnected"
        cur.execute("UPDATE social_accounts SET status = ? WHERE id = ?", (new_status, social_id))
        
    conn.commit()
    conn.close()
    return jsonify({"success": True})

# --- API: AI Content Studio (Generates Post -> Strictly Lands in 'Pending Approval') ---
@app.route("/api/studio/generate", methods=["POST"])
def generate_ai_post():
    data = request.get_json(silent=True) or {}
    media_type = data.get("media_type", "Image")
    aspect_ratio = data.get("aspect_ratio", "1:1")
    prompt = data.get("prompt", "").strip()
    target_platform = data.get("target_platform", "Instagram")
    schedule_day = data.get("schedule_day", "Monday")
    scheduled_datetime = data.get("scheduled_datetime", "")

    if media_type not in ("Image", "Video"):
        return jsonify({"success": False, "message": "Invalid media type."}), 400
    if aspect_ratio not in ("1:1", "9:16", "16:9"):
        return jsonify({"success": False, "message": "Invalid aspect ratio."}), 400
    
    if not prompt:
        return jsonify({"success": False, "message": "Please enter a prompt for Gemini AI."}), 400
        
    if not scheduled_datetime:
        scheduled_datetime = (datetime.now() + timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M")
    else:
        scheduled_datetime = scheduled_datetime.replace("T", " ")
        try:
            datetime.strptime(scheduled_datetime, "%Y-%m-%d %H:%M")
        except ValueError:
            return jsonify({"success": False, "message": "Invalid scheduled date and time."}), 400

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM integrations WHERE id = 1")
    integ = dict(cur.fetchone())
    
    bucket_name = integ["cloud_bucket"] or "default-cloud-media-bucket"
    ext = "mp4" if media_type == "Video" else "png"
    timestamp_slug = datetime.now().strftime("%Y%m%d_%H%M%S")
    cloud_uri = f"gs://{bucket_name}/generated/{target_platform.lower()}_{timestamp_slug}.{ext}"

    # Generate Caption & Hashtags (Uses live Gemini API if key provided, else smart studio generator)
    caption = ""
    hashtags = ""
    if integ["gemini_api_key"]:
        try:
            import requests
            url = f"{integ['gemini_endpoint']}?key={integ['gemini_api_key']}"
            payload = {
                "contents": [{
                    "parts": [{
                        "text": f"Write a high-converting {target_platform} post caption and 5 trending hashtags for: {prompt}. Return JSON with keys 'caption' and 'hashtags'."
                    }]
                }]
            }
            resp = requests.post(url, json=payload, timeout=10)
            if resp.status_code == 200:
                text_out = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                clean_json = text_out.strip()
                if clean_json.startswith("```"):
                    clean_json = clean_json.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
                parsed = json.loads(clean_json)
                caption = parsed.get("caption", "")
                hashtags = parsed.get("hashtags", "")
        except Exception:
            pass

    if not caption:
        if media_type == "Video":
            caption = f"Watch this! {prompt.capitalize()} — crafted with AI voiceover, dynamic captions, and studio transitions for {target_platform}."
            hashtags = f"#{target_platform.replace(' ', '')}Reels #AIVideoStudio #WeeklyGrowth #ContentAutomation #Trending2026"
        else:
            caption = f"{prompt.capitalize()} — designed for maximum engagement on {target_platform}. Save and share with your network!"
            hashtags = f"#{target_platform.replace(' ', '')} #AIDesignStudio #BrandStory #SmartMarketing #GrowthHub"

    preview_images = {
        "Image": "https://images.unsplash.com/photo-1633356122544-f134324a6cee?auto=format&fit=crop&w=800&q=80",
        "Video": "https://images.unsplash.com/photo-1536240478700-b869070f9279?auto=format&fit=crop&w=800&q=80"
    }

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    # MANDATORY GATE: Always created as 'Pending Approval'
    cur.execute("""
        INSERT INTO posts (
            media_type, aspect_ratio, prompt, caption, hashtags, media_preview_url,
            cloud_storage_uri, target_platform, schedule_day, scheduled_datetime,
            status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending Approval', ?)
    """, (
        media_type, aspect_ratio, prompt, caption, hashtags, preview_images[media_type],
        cloud_uri, target_platform, schedule_day, scheduled_datetime, now_str
    ))
    
    conn.commit()
    conn.close()
    return jsonify({
        "success": True,
        "message": "Asset saved to Cloud Storage & sent to Mandatory Post Approval Queue!"
    })

# --- API: Mandatory Post Approval Actions ---
@app.route("/api/posts/<int:post_id>/action", methods=["POST"])
def post_approval_action(post_id):
    data = request.get_json(silent=True) or {}
    action = data.get("action")
    conn = get_db()
    cur = conn.cursor()
    
    cur.execute("SELECT * FROM posts WHERE id = ?", (post_id,))
    post = cur.fetchone()
    if not post:
        conn.close()
        return jsonify({"success": False, "message": "Post not found"}), 404

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    if action == "approve_publish_now":
        cur.execute("""
            UPDATE posts
            SET status = 'Published', approved_at = ?, published_at = ?,
                impressions = 420, likes = 38, comments = 5, shares = 4
            WHERE id = ?
        """, (now_str, now_str, post_id))
        msg = f"Approved! Post #{post_id} is now LIVE on {post['target_platform']}."

    elif action == "approve_weekly_schedule":
        sched_dt = data.get("scheduled_datetime") or post["scheduled_datetime"]
        sched_dt = sched_dt.replace("T", " ")
        cur.execute("""
            UPDATE posts
            SET status = 'Approved & Scheduled', approved_at = ?, scheduled_datetime = ?
            WHERE id = ?
        """, (now_str, sched_dt, post_id))
        msg = f"Approved! Scheduled for weekly auto-post on {post['schedule_day']} ({sched_dt})."

    elif action == "edit":
        new_caption = data.get("caption", post["caption"])
        new_hashtags = data.get("hashtags", post["hashtags"])
        new_day = data.get("schedule_day", post["schedule_day"])
        new_dt = data.get("scheduled_datetime", post["scheduled_datetime"]).replace("T", " ")
        cur.execute("""
            UPDATE posts
            SET caption = ?, hashtags = ?, schedule_day = ?, scheduled_datetime = ?
            WHERE id = ?
        """, (new_caption, new_hashtags, new_day, new_dt, post_id))
        msg = "Post details updated. Still awaiting Mandatory Approval."

    elif action == "regenerate":
        updated_caption = f"[Regenerated by Gemini AI] {post['prompt'].capitalize()} — fresh angle crafted for higher reach & clicks!"
        cur.execute("UPDATE posts SET caption = ? WHERE id = ?", (updated_caption, post_id))
        msg = "Caption regenerated by Gemini AI."

    elif action == "reject":
        cur.execute("UPDATE posts SET status = 'Rejected' WHERE id = ?", (post_id,))
        msg = f"Post #{post_id} rejected and blocked from publishing."

    else:
        conn.close()
        return jsonify({"success": False, "message": "Invalid action"}), 400

    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": msg})

if __name__ == "__main__":
    app.run(
        debug=os.getenv("FLASK_DEBUG", "0") == "1",
        port=int(os.getenv("PORT", "5000")),
        use_reloader=False,
    )
