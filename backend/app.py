from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from collections import Counter
import json
import os
import io
from moviepy.editor import VideoFileClip, TextClip, CompositeVideoClip

app = Flask(__name__)
CORS(app)

selections = []
game_counts = Counter()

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

@app.route("/generate", methods=["POST"])
def generate():
    data = request.get_json()
    if not data or "games" not in data or "pseudo" not in data:
        return jsonify({"error": "pseudo et games requis"}), 400

    pseudo = str(data.get("pseudo", "Joueur"))[:18].strip() or "Joueur"
    game_ids = [str(g) for g in data["games"] if g]
    n = len(game_ids)
    if not 1 <= n <= 12:
        return jsonify({"error": "Entre 1 et 12 jeux"}), 400

    TEMPLATE = os.environ.get("TEMPLATE_PATH", "/opt/render/project/src/template.mp4")
    CLIPS_DIR = os.environ.get("CLIPS_DIR", "/opt/render/project/src/premade_clips")

    if not os.path.exists(TEMPLATE):
        return jsonify({"error": "Template vidéo manquant sur le serveur. À uploader dans le repo."}), 500

    try:
        from generate_logic import generate_card_bytes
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