from flask import Flask, request, send_file, jsonify
from flask_cors import CORS
import os
import io
import gdown
from generate_card import generate_card_bytes, GAMES

app = Flask(__name__)
CORS(app)

LINKS = {
    "template": "https://drive.google.com/file/d/13YTwEb_2tL9fcIhu7VIruxhsJtj7DSDs/view?usp=sharing",
    "c2135": "https://drive.google.com/file/d/1hjnRohqfE62fFS1RzVAejHxxeE0gWgTV/view?usp=share_link",
    "besiege-together": "https://drive.google.com/file/d/1rl1nF1IqdwgfZ31hicWDcltCpxgLm9aR/view?usp=share_link",
    "fall-of-sil-myrrah": "https://drive.google.com/file/d/1ErXAnNIzijmzMjBZ8JV5PgZd7DuIRhbX/view?usp=sharing",
}

def download_files():
    os.makedirs("premade_clips", exist_ok=True)
    if not os.path.exists("template.mp4"):
        print("Téléchargement template...")
        gdown.download(LINKS["template"], "template.mp4", quiet=False)
    for name in ["c2135", "besiege-together", "fall-of-sil-myrrah"]:
        path = f"premade_clips/{name}.mp4"
        if not os.path.exists(path):
            print(f"Téléchargement {name}...")
            gdown.download(LINKS[name], path, quiet=False)

download_files()

# Stockage simple en mémoire des sélections (pour les stats)
selections = []

@app.route("/selection", methods=["POST"])
def save_selection():
    data = request.get_json() or {}
    games = data.get("games", [])
    if games:
        selections.append(games)
    return jsonify({"ok": True})

@app.route("/stats")
def stats():
    games_param = request.args.get("games", "")
    requested = [g.strip() for g in games_param.split(",") if g.strip()]
    total = len(selections)
    result = {}
    for game_id in requested:
        count = sum(1 for sel in selections if game_id in sel)
        percent = round((count / total) * 100, 1) if total else 0
        result[game_id] = {"count": count, "percent": percent}
    return jsonify({"stats": result, "total_selections": total})

@app.route("/generate", methods=["POST"])
def generate():
    data = request.get_json() or {}
    games = data.get("games", [])
    pseudo = data.get("pseudo", "Joueur")
    if not 1 <= len(games) <= 12:
        return "1 à 12 jeux", 400
    try:
        video_bytes = generate_card_bytes(
            selected_ids=games,
            pseudo=pseudo,
            template_path="template.mp4",
            clips_dir="premade_clips"
        )
        return send_file(
            io.BytesIO(video_bytes),
            mimetype="video/mp4",
            as_attachment=True,
            download_name="carte.mp4"
        )
    except Exception as e:
        return str(e), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))