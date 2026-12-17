from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from collections import Counter
import json
import os
import io
import gdown
import moviepy.editor as mp
from moviepy.video.fx import resize

app = Flask(__name__)
CORS(app)

selections = []
game_counts = Counter()

# --- Assets depuis Google Drive ---
DRIVE_FOLDER_URL = "https://drive.google.com/drive/folders/1PkBlcRT1sSfgj2BIGTdk_lkrYHu6Fcan"
ASSETS_DIR = "/opt/render/project/src/assets"

def ensure_assets():
    if os.path.exists(os.path.join(ASSETS_DIR, "template.mp4")) and os.path.exists(os.path.join(ASSETS_DIR, "premade_clips")):
        print("Assets déjà présents")
        return
    print("Téléchargement des assets depuis Google Drive...")
    os.makedirs(ASSETS_DIR, exist_ok=True)
    gdown.download_folder(DRIVE_FOLDER_URL, output=ASSETS_DIR, quiet=False, use_cookies=False)
    print("Téléchargement terminé")

ensure_assets()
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
        return jsonify({"error": "Format invalide. Attendu: {games: [id1, id2, ...]}"}), 400

    games = [str(g) for g in data["games"] if g]
    if not games:
        return jsonify({"error": "Aucun jeu dans la sélection"}), 400

    selections.append(games)
    for g in games:
        game_counts[g] += 1

    return jsonify({
        "status": "saved",
        "games": games,
        "total_selections": len(selections)
    })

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
        stats[game_id] = {
            "count": count,
            "percent": percent
        }

    return jsonify({
        "total_selections": total,
        "stats": stats
    })

def get_layout(n, W=1080, H=1920):
    if n == 1:
        return [(W//2 - 300, 700)]
    cols = 2
    rows = (n + 1) // 2
    positions = []
    clip_w = 420
    clip_h = 236
    spacing_x = 40
    spacing_y = 80
    start_y = 620 if n <= 6 else 540
    total_w = cols * clip_w + (cols - 1) * spacing_x
    start_x = (W - total_w) // 2
    for i in range(n):
        row = i // cols
        col = i % cols
        x = start_x + col * (clip_w + spacing_x)
        y = start_y + row * (clip_h + spacing_y)
        positions.append((x, y))
    if n == 4:
        positions = [(W//2 - 210, 700), (W//2 - 210, 1020), (W//2 - 210, 1340), (W//2 - 210, 1660)]
    if n == 7:
        positions = [
            (start_x, start_y), (start_x + clip_w + spacing_x, start_y),
            (start_x, start_y + clip_h + spacing_y), (start_x + clip_w + spacing_x, start_y + clip_h + spacing_y),
            (start_x, start_y + 2*(clip_h + spacing_y)), (start_x + clip_w + spacing_x, start_y + 2*(clip_h + spacing_y)),
            (W//2 - 210, start_y + 3*(clip_h + spacing_y))
        ]
    return positions[:n]

def generate_card_bytes(game_ids, pseudo, template_path, clips_dir):
    template = mp.VideoFileClip(template_path)
    duration = template.duration
    W, H = template.size

    clips = []
    positions = get_layout(len(game_ids), W, H)

    for i, gid in enumerate(game_ids):
        clip_path = os.path.join(clips_dir, f"{gid}.mp4")
        if not os.path.exists(clip_path):
            continue
        clip = mp.VideoFileClip(clip_path).subclip(0, min(30, duration))
        clip = clip.resize(width=420)
        x, y = positions[i]
        clip = clip.set_position((x, y)).set_duration(duration)
        clips.append(clip)

        # Titre du jeu
        title = mp.TextClip(f"★ {gid.replace('-', ' ').title()}", fontsize=36, color='white',
                            font='DejaVuSans-Bold', stroke_color='black', stroke_width=3)
        title = title.set_position((x, y - 50)).set_duration(duration)
        clips.append(title)

    # Sous-titre
    subtitle = mp.TextClip(f"La sélection de {pseudo}", fontsize=42, color='white',
                           font='DejaVuSans-Bold', stroke_color='black', stroke_width=3)
    subtitle = subtitle.set_position(('center', 280)).set_duration(duration)
    clips.append(subtitle)

    final = mp.CompositeVideoClip([template] + clips)
    final = final.set_duration(duration)

    buffer = io.BytesIO()
    final.write_videofile(buffer, codec='libx264', audio_codec='aac', temp_audiofile='temp-audio.m4a', remove_temp=True, logger=None)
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

    TEMPLATE = os.path.join(ASSETS_DIR, "template.mp4")
    CLIPS_DIR = os.path.join(ASSETS_DIR, "premade_clips")

    if not os.path.exists(TEMPLATE):
        return jsonify({"error": "Template vidéo manquant. Vérifie le dossier Drive."}), 500

    try:
        video_bytes = generate_card_bytes(game_ids, pseudo, TEMPLATE, CLIPS_DIR)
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
    app.run(host="0.0.0.0", port=port, debug=True)