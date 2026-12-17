from flask import Flask, request, jsonify
from flask_cors import CORS
from collections import Counter
import json
import os

app = Flask(__name__)
CORS(app)  # Autorise les appels depuis le frontend

# Stockage simple en mémoire (sera remplacé par une vraie base plus tard)
# Format: liste de sélections, chaque sélection = liste d'ids de jeux
selections = []

# Compteur global par jeu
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

    # Enregistre la sélection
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
    # Optionnel: ?games=id1,id2,id3 pour ne renvoyer que certains jeux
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

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
