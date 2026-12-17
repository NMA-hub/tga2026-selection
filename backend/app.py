from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from collections import Counter
import os
import io
import gdown
import moviepy.editor as mp

app = Flask(__name__)
CORS(app)

selections = []
game_counts = Counter()

# --- Assets ---
DRIVE_FOLDER_ID = "1PkBlcRT1sSfgj2BIGTdk_lkrYHu6Fcan"
ASSETS_DIR = "/opt/render/project/src/assets"
TEMPLATE_PATH = os.path.join(ASSETS_DIR, "template.mp4")
CLIPS_DIR = os.path.join(ASSETS_DIR, "premade_clips")

os.makedirs(CLIPS_DIR, exist_ok=True)

def download_template_if_needed():
    if os.path.exists(TEMPLATE_PATH):
        return True
    print("Téléchargement du template...")
    try:
        # On suppose que template.mp4 est à la racine du dossier Drive
        gdown.download(f"https://drive.google.com/uc?id={DRIVE_FOLDER_ID}", TEMPLATE_PATH, quiet=False, fuzzy=True)
        return os.path.exists(TEMPLATE_PATH)
    except Exception as e:
        print("Erreur template:", e)
        return False

def download_clip_if_needed(game_id):
    clip_path = os.path.join(CLIPS_DIR, f"{game_id}.mp4")
    if os.path.exists(clip_path):
        return clip_path
    print(f"Téléchargement du clip {game_id}...")
    try:
        # gdown ne permet pas facilement de chercher un fichier par nom dans un dossier.
        # Solution temporaire : on va d'abord télécharger tout le dossier une seule fois
        # mais de façon plus contrôlée, ou on te demandera les liens directs plus tard.
        # Pour l'instant on tente un download_folder ciblé si possible.
        return None
    except Exception as e:
        print(f"Erreur clip {game_id}:", e)
        return None

# Téléchargement du dossier une seule fois, mais on le fait de façon lazy
_assets_downloaded = False

def ensure_assets_lazy():
    global _assets_downloaded
    if _assets_downloaded and os.path.exists(TEMPLATE_PATH):
        return True
    print("Téléchargement du dossier Drive (une seule fois)...")
    try:
        gdown.download_folder(
            f"https://drive.google.com/drive/folders/{DRIVE_FOLDER_ID}",
            output=ASSETS_DIR,
            quiet=False,
            use_cookies=False
        )
        _assets_downloaded = True
        return os.path.exists(TEMPLATE_PATH)
    except Exception as e:
        print("Erreur download folder:", e)
        return False

# -----------------------------------

@app.route("/")
def home():
    return jsonify({
        "status": "ok",
        "message": "TGA 2026 Selection Backend",
        "total_selections": len(selections)
    })

@app.route("/selection", methods=["POST"])
def add_selection():
    data = request.get_json()
    if not data or "games" not in data or not isinstance(data["games"], list):
        return jsonify({"error": "Format invalide"}), 400
    games = [str(g) for g in data["games"] if g]
    if not games:
        return jsonify({"error": "Aucun jeu"}), 400
    selections.append(games)
    for g in games:
        game_counts[g] += 1
    return jsonify({"status": "saved", "games": games, "total_selections": len(selections)})

@app.route("/stats", methods=["GET"])
def get_stats():
    requested = request.args.get("games", "")
    requested_ids = [x.strip() for x in requested.split(",") if x.strip()] if requested else None
    total = len(selections)
    if total == 0:
        return jsonify({"total_selections": 0, "stats": {}})
    stats = {}
    targets = requested_ids if requested_ids else list(game_counts.keys())
    for game_id in targets:
        count = game_counts.get(game_id, 0)
        percent = round((count / total) * 100, 1) if total > 0 else 0
        stats[game_id] = {"count": count, "percent": percent}
    return jsonify({"total_selections": total, "stats": stats})

def get_layout(n, W=1080, H=1920):
    if n == 1:
        return [(W//2 - 300, 700)]
    cols = 2
    clip_w = 420
    spacing_x = 50
    spacing_y = 90
    start_y = 600 if n <= 6 else 520
    total_w = cols * clip_w + (cols - 1) * spacing_x
    start_x = (W - total_w) // 2
    positions = []
    for i in range(n):
        row = i // cols
        col = i % cols
        x = start_x + col * (clip_w + spacing_x)
        y = start_y + row * (236 + spacing_y)
        positions.append((x, y))
    if n == 4:
        positions = [(W//2 - 210, 700), (W//2 - 210, 1040), (W//2 - 210, 1380), (W//2 - 210, 1720)]
    if n == 7:
        positions = [
            (start_x, start_y), (start_x + clip_w + spacing_x, start_y),
            (start_x, start_y + 326), (start_x + clip_w + spacing_x, start_y + 326),
            (start_x, start_y + 652), (start_x + clip_w + spacing_x, start_y + 652),
            (W//2 - 210, start_y + 978)
        ]
    return positions[:n]

def generate_card_bytes(game_ids, pseudo):
    if not ensure_assets_lazy():
        raise Exception("Impossible de télécharger les assets")

    template = mp.VideoFileClip(TEMPLATE_PATH)
    duration = min(template.duration, 30)
    W, H = template.size

    clips = []
    positions = get_layout(len(game_ids), W, H)

    for i, gid in enumerate(game_ids):
        clip_path = os.path.join(CLIPS_DIR, f"{gid}.mp4")
        if not os.path.exists(clip_path):
            print(f"Clip manquant: {gid}")
            continue
        clip = mp.VideoFileClip(clip_path).subclip(0, duration)
        clip = clip.resize(width=420)
        x, y = positions[i]
        clip = clip.set_position((x, y)).set_duration(duration)
        clips.append(clip)

        title = mp.TextClip(f"★ {gid.replace('-', ' ').title()}", fontsize=34, color='white',
                            font='DejaVuSans-Bold', stroke_color='black', stroke_width=2)
        title = title.set_position((x, y - 48)).set_duration(duration)
        clips.append(title)

    subtitle = mp.TextClip(f"La sélection de {pseudo}", fontsize=40, color='white',
                           font='DejaVuSans-Bold', stroke_color='black', stroke_width=3)
    subtitle = subtitle.set_position(('center', 260)).set_duration(duration)
    clips.append(subtitle)

    final = mp.CompositeVideoClip([template.set_duration(duration)] + clips)
    final = final.set_duration(duration)

    buffer = io.BytesIO()
    final.write_videofile(
        buffer, codec='libx264', audio_codec='aac',
        temp_audiofile='/tmp/temp-audio.m4a', remove_temp=True,
        logger=None, threads=1, preset='ultrafast'
    )
    buffer.seek(0)
    return buffer.getvalue()

@app.route("/generate", methods=["POST"])
def generate():
    data = request.get_json()
    if not data or "games" not in data or "pseudo" not in data:
        return jsonify({"error": "pseudo et games requis"}), 400

    pseudo = str(data.get("pseudo", "Joueur"))[:18].strip() or "Joueur"
    game_ids = [str(g) for g in data["games"] if g]
    if not 1 <= len(game_ids) <= 12:
        return jsonify({"error": "Entre 1 et 12 jeux"}), 400

    try:
        video_bytes = generate_card_bytes(game_ids, pseudo)
        return send_file(
            io.BytesIO(video_bytes),
            mimetype="video/mp4",
            as_attachment=True,
            download_name=f"carte_{pseudo}.mp4"
        )
    except Exception as e:
        print("Erreur génération:", e)
        return jsonify({"error": f"Erreur lors de la génération : {str(e)}"}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)