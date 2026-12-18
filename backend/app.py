from flask import Flask, request, send_file, jsonify, render_template_string
import os
import tempfile
import requests
from generate_card import generate_card, GAMES

app = Flask(__name__)

# Remplace par tes vrais liens Drive
LINKS = {
    "template": "https://drive.google.com/file/d/13YTwEb_2tL9fcIhu7VIruxhsJtj7DSDs/view?usp=sharing",
    "c2135": "https://drive.google.com/file/d/1hjnRohqfE62fFS1RzVAejHxxeE0gWgTV/view?usp=share_link",
    "besiege-together": "https://drive.google.com/file/d/1rl1nF1IqdwgfZ31hicWDcltCpxgLm9aR/view?usp=share_link",
    "fall-of-sil-myrrah": "https://drive.google.com/file/d/13YTwEb_2tL9fcIhu7VIruxhsJtj7DSDs/view?usp=sharing",
}

def download_files():
    os.makedirs("premade_clips", exist_ok=True)
    # Template
    if not os.path.exists("template.mp4"):
        print("Téléchargement template...")
        r = requests.get(LINKS["template"], stream=True)
        with open("template.mp4", "wb") as f:
            for chunk in r.iter_content(8192):
                f.write(chunk)
    # Clips
    for name in ["c2135", "besiege-together", "fall-of-sil-myrrah"]:
        path = f"premade_clips/{name}.mp4"
        if not os.path.exists(path):
            print(f"Téléchargement {name}...")
            r = requests.get(LINKS[name], stream=True)
            with open(path, "wb") as f:
                for chunk in r.iter_content(8192):
                    f.write(chunk)

download_files()

HTML = """
<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <title>TGA 2026</title>
  <style>
    body { font-family: system-ui; background:#0a0e27; color:#eee; padding:20px; }
    .game { background:#1a1f3a; padding:12px; margin:8px; border-radius:8px; cursor:pointer; display:inline-block; }
    .game.selected { border:2px solid #ffcc00; }
    button { background:#ffcc00; color:#000; padding:12px 24px; font-size:1.1rem; border:none; border-radius:8px; cursor:pointer; }
  </style>
</head>
<body>
  <h1>TGA 2026 - Test 3 clips 480p</h1>
  <div id="games"></div>
  <br>
  <input id="pseudo" placeholder="Pseudo" maxlength="18">
  <button onclick="generate()">Générer</button>
  <div id="status"></div>
  <script>
    const GAMES = {{ games | safe }};
    const selected = new Set();
    function render() {
      const c = document.getElementById('games');
      c.innerHTML = '';
      for (const [id, name] of Object.entries(GAMES)) {
        const d = document.createElement('div');
        d.className = 'game' + (selected.has(id) ? ' selected' : '');
        d.textContent = name;
        d.onclick = () => { selected.has(id) ? selected.delete(id) : selected.size < 3 && selected.add(id); render(); };
      }
    }
    render();
    async function generate() {
      document.getElementById('status').textContent = 'Génération...';
      const res = await fetch('/generate', {
        method: 'POST',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify({games: Array.from(selected), pseudo: document.getElementById('pseudo').value || 'Joueur'})
      });
      if (!res.ok) { document.getElementById('status').textContent = await res.text(); return; }
      const blob = await res.blob();
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'carte.mp4';
      a.click();
      document.getElementById('status').textContent = 'OK';
    }
  </script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML, games=GAMES)

@app.route("/generate", methods=["POST"])
def generate():
    data = request.get_json()
    games = data.get("games", [])
    if not 1 <= len(games) <= 3:
        return "1 à 3 jeux", 400
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
        path = tmp.name
    try:
        generate_card(games, data.get("pseudo", "Joueur"), path)
        return send_file(path, as_attachment=True, download_name="carte.mp4")
    except Exception as e:
        return str(e), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))