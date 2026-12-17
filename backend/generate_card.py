# Génération ultra-consolidée
# template.mp4 = fond + titre principal + audio Justice déjà intégrés
# À chaque génération : on ajoute seulement le sous-titre dynamique + les clips pré-montés

import os
import json
from moviepy import VideoFileClip, TextClip, CompositeVideoClip

# Charger les noms des jeux
with open("/workspace/artifacts/tga2026_jeux.json") as f:
    GAMES = {g["id"]: g["name"] for g in json.load(f)}

OUTPUT_SIZE = (1080, 1920)
TEMPLATE_VIDEO = "/workspace/artifacts/template.mp4"
PREMADE_CLIPS_DIR = "/workspace/artifacts/premade_clips/"

def get_layout(n):
    if n == 1:
        return [(0.5, 0.58, 0.85, 0.48)]
    elif n == 2:
        # 1 colonne, 2 lignes — plus d'espace
        return [(0.5, 0.35, 0.70, 0.26),
                (0.5, 0.75, 0.70, 0.26)]
    elif n == 3:
        # 1 colonne, 3 lignes — plus d'espace pour les titres
        return [(0.5, 0.28, 0.68, 0.18),
                (0.5, 0.55, 0.68, 0.18),
                (0.5, 0.82, 0.68, 0.18)]
    elif n == 4:
        # 1 colonne — plus d'espace entre clips pour titres, marge en bas correcte
        return [(0.5, 0.18, 0.58, 0.12),
                (0.5, 0.40, 0.58, 0.12),
                (0.5, 0.62, 0.58, 0.12),
                (0.5, 0.84, 0.58, 0.12)]
    elif n == 5 or n == 6:
        positions = []
        rows = (n + 1) // 2
        for i in range(n):
            row, col = divmod(i, 2)
            x = 0.25 + col * 0.5
            y = 0.26 + row * (0.42 / max(rows-1, 1))
            # Centrer la dernière si nombre impair
            if n % 2 == 1 and i == n - 1:
                x = 0.5
            positions.append((x, y, 0.40, 0.26 / max(rows, 1)))
        return positions
    elif n == 7:
        # 2 colonnes x 3 lignes + 1 centrée en bas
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
        # 10-12 : 2 colonnes, commencer plus bas, plus d'espace
        # Pour impair (11), centrer le dernier
        positions = []
        for i in range(n):
            row, col = divmod(i, 2)
            if i == n - 1 and n % 2 == 1:
                x = 0.5
            else:
                x = 0.25 + col * 0.5
            y = 0.20 + row * 0.145
            positions.append((x, y, 0.40, 0.115))
        return positions

def generate_card(selected_ids, pseudo, output_path="carte_finale.mp4", lang="fr"):
    # Limite le pseudo pour éviter débordement
    pseudo = str(pseudo)[:18].strip() or "Joueur"
    n = len(selected_ids)
    if not 1 <= n <= 12:
        raise ValueError("1 à 12 jeux requis")

    # Template complet (fond + titre + audio)
    base = VideoFileClip(TEMPLATE_VIDEO).resized(OUTPUT_SIZE).with_duration(30)

    # Sous-titre dynamique (hauteur forcée pour éviter coupe)
    subtitle_text = f"La sélection de {pseudo}" if lang == "fr" else f"{pseudo}'s selection"
    subtitle = TextClip(
        text=subtitle_text,
        font_size=56,
        color='white',
        font='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        stroke_color='black',
        stroke_width=1,
        size=(None, 100)  # force une hauteur suffisante pour éviter coupe
    ).with_position(('center', 100)).with_duration(30)

    clips = [base, subtitle]
    positions = get_layout(n)

    for idx, game_id in enumerate(selected_ids):
        path = os.path.join(PREMADE_CLIPS_DIR, f"{game_id}.mp4")
        if not os.path.exists(path):
            raise FileNotFoundError(f"Clip manquant : {path}")

        clip = VideoFileClip(path)
        x, y, w, h = positions[idx]
        clip_w = int(OUTPUT_SIZE[0] * w)
        clip = clip.resized(width=clip_w)
        pos_x = int(OUTPUT_SIZE[0] * (x - w/2))
        pos_y = int(OUTPUT_SIZE[1] * (y - h/2))
        clip = clip.with_position((pos_x, pos_y)).with_duration(30)
        clips.append(clip)

        # Titre du jeu stylisé bien au-dessus du clip
        game_name = GAMES.get(game_id, game_id)
        title_text = f"★ {game_name}"
        # Ajuster la taille de police selon la longueur pour éviter le dépassement
        base_font = 42
        if len(title_text) > 22:
            base_font = 32
        elif len(title_text) > 16:
            base_font = 36

        title_clip = TextClip(
            text=title_text,
            font_size=base_font,
            color='white',
            stroke_color='black',
            stroke_width=2,
            font='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
            size=(clip_w - 20, 100),  # largeur limitée + hauteur forcée pour éviter coupe horizontale
            method='caption'
        ).with_position((pos_x + 10, max(20, pos_y - 65))).with_duration(30)
        clips.append(title_clip)

    final = CompositeVideoClip(clips, size=OUTPUT_SIZE)
    final.write_videofile(output_path, fps=24, codec='libx264', audio_codec='aac')
    print(f"Carte générée → {output_path}")

if __name__ == "__main__":
    generate_card(
        ["bioshock-memento-mori", "witcher-iv", "judas", "exodus"],
        "NMA"
    )
