# TGA 2026 – Sélection de jeux

Web app permettant de sélectionner 1 à 12 jeux des Game Awards 2026 et de générer une carte vidéo 9:16 personnalisée.

## Structure

- `backend/` → API Flask (enregistrement des sélections + stats)
- `frontend/` → Interface de sélection (HTML/JS)

## Déploiement sur Render (gratuit)

### Backend
1. New → Web Service
2. Root Directory : `backend`
3. Build Command : `pip install -r requirements.txt`
4. Start Command : `gunicorn app:app`
5. Plan : Free

### Frontend
1. New → Static Site
2. Root Directory : `frontend`
3. Publish Directory : `.`

### Après déploiement
Dans `frontend/index.html`, remplace :
```js
const API_BASE = "http://localhost:5000";
```
par l’URL de ton backend Render, puis redéploie le frontend.
