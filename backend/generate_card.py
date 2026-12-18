# Génération ultra-consolidée
# template.mp4 = fond + titre principal + audio Justice déjà intégrés
# À chaque génération : on ajoute seulement le sous-titre dynamique + les clips pré-montés

import os
import io
import tempfile
from moviepy import VideoFileClip, TextClip, CompositeVideoClip

# Correctif Pillow 10+ / MoviePy
try:
    from PIL import Image
    if not hasattr(Image, "ANTIALIAS"):
        Image.ANTIALIAS = Image.Resampling.LANCZOS
except Exception:
    pass

OUTPUT_SIZE = (1080, 1920)

# Dictionnaire des jeux pour l'affichage
GAMES = {
    "c2135": "C2135",
    "besiege-together": "Besiege Together",
    "fall-of-sil-myrrah": "The Fall of Sil Myrrah",
}

def get_layout(n):
    if n == 1:
        return [(0.5, 0.58, 0.85, 0.48)]
    elif n == 2:
        return [(0.5, 0.35, 0.70, 0.26), (0.5, 0.75, 0.70, 0.26)]
    elif n == 3:
        return [(0.5, 0.28, 0.68, 0.18), (0.5, 0.55, 0.68, 0.18), (0.5, 0.82, 0.68, 0.18)]
    elif n == 4:
        return [(0.5, 0.18, 0.58, 0.12), (0.5, 0.40, 0.58, 0.12), (0.5, 0.62, 0.58, 0.12), (0.5, 0.84, 0.58, 0.12)]
    elif n == 5 or n == 6:
        positions = []
        rows = (n + 1) // 2
        for i in range(n):
            row, col = divmod(i, 2)
            x = 0.25 + col * 0.5
            y = 0.26 + row * (0.42 / max(rows-1, 1))
            if n % 2 == 1 and i == n - 1:
                x = 0.5
            positions.append((x, y, 0.40, 0.26 / max(rows, 1)))
        return positions
    elif n == 7:
        positions = []
        for i in range(6):
            row, col = divmod(i, 2)
            x = 0.25 + col * 0.5
            y = 0.28 + row * 0.18
            positions.append((x, y, 0.40, 0.15))
        positions.append((0.5, 0.88, 0.40, 0.15))
        return positions
    elif n <= 9:
        positions = []
        for i in range(min(8, n)):
            row, col = divmod(i, 2)
            x = 0.25 + col * 0.5
            y = 0.26 + row * 0.16
            positions.append((x, y, 0.40, 0.14))
        for i in range(8, n):
            positions.append((0.5, 0.90, 0.40, 0.14))
        return positions
    else:
        positions = []
        for i in range(n):
            row, col = divmod(i, 2)
            x = 0.5 if (i == n - 1 and n % 2 == 1) else 0.25 + col * 0.5
            y = 0.20 + row * 0.145
            positions.append((x, y, 0.40, 0.115))
        return positions

def generate_card_bytes(selected_ids, pseudo, template_path, clips_dir, lang="fr"):
    pseudo = str(pseudo)[:18].strip() or "Joueur"
    n = len(selected_ids)

    base = VideoFileClip(template_path).resized(OUTPUT_SIZE).with_duration(30)

    subtitle_text = f"La sélection de {pseudo}" if lang == "fr" else f"{pseudo}'s selection"
    subtitle = TextClip(
        text=subtitle_text,
        font_size=56,
        color='white',
        stroke_color='black',
        stroke_width=1,
        size=(None, 100)
    ).with_position(('center', 100)).with_duration(30)

    clips = [base, subtitle]
    positions = get_layout(n)

    for idx, game_id in enumerate(selected_ids):
        path = os.path.join(clips_dir, f"{game_id}.mp4")
        if not os.path.exists(path):
            raise FileNotFoundError(f"Clip manquant : {game_id}.mp4")

        clip = VideoFileClip(path)
        x, y, w, h = positions[idx]
        clip_w = int(OUTPUT_SIZE[0] * w)
        clip = clip.resized(width=clip_w)
        pos_x = int(OUTPUT_SIZE[0] * (x - w/2))
        pos_y = int(OUTPUT_SIZE[1] * (y - h/2))
        clip = clip.with_position((pos_x, pos_y)).with_duration(30)
        clips.append(clip)

        game_name = GAMES.get(game_id, game_id.replace("-", " ").title())
        title_text = f"★ {game_name}"
        base_font = 42 if len(title_text) <= 22 else (36 if len(title_text) <= 28 else 32)

        title_clip = TextClip(
            text=title_text,
            font_size=base_font,
            color='white',
            stroke_color='black',
            stroke_width=2,
            size=(clip_w - 20, 80),
            method='caption'
        ).with_position((pos_x + 10, max(20, pos_y - 65))).with_duration(30)
        clips.append(title_clip)

    final = CompositeVideoClip(clips, size=OUTPUT_SIZE)

    # Écriture dans un fichier temporaire
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        final.write_videofile(tmp_path, fps=24, codec='libx264', audio_codec='aac', logger=None)
        with open(tmp_path, "rb") as f:
            data = f.read()
        return data
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)