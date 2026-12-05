# Antigravity Project Richtlijnen & Randvoorwaarden - Nieuws

Deze richtlijnen gelden voor alle huidige en toekomstige aanpassingen en updates van de Nieuws applicatie.

## 1. UI & Design Standaard: "Smooth, Donker & Nooit Lomp of Wit Vierkant"
- **Geen grote witte of vierkante blokken:** Gebruik nooit standaard witte vierkante tooltips, popups of lompe kaders.
- **Altijd "smooth" en afgerond:**
  - Badges, labels en knoppen hebben afgeronde pil-vormen (`border-radius: 999px`) of subtiel afgeronde hoeken (`12px - 16px`).
  - Gebruik donkere glas-esthetiek (glassmorphism met `rgba(9, 14, 26, 0.88)` tot `0.94`, `backdrop-filter: blur(16px)`, subtiele borders `rgba(255, 255, 255, 0.08)`).
- **Smartphone-optimalisatie:**
  - Op mobiel (schermen <= 680px) zijn labels en knoppen compact, zonder horizontale overflow, met `env(safe-area-inset-bottom)`.

## 2. Versiebeheer & `version.json` Standaard
- `scripts/build_news.py` genereert bij elke build `static/version.json` met `app_name`, `version`, `build`, `timestamp`, `git_hash` en `features`.
- Direct zichtbare versie-badge (`vX.Y.Z Build N` met groene statuspuls) in de bovenbalk naast het logo, klikbaar om direct op updates te controleren.
- Periodieke automatische controle op `version.json` voor nieuwe online builds.

## 3. Helpfile & Documentatie Standaard
- Direct toegankelijke `💡 Help`-knop in de bovenbalk die een Help-modal opent.
- De featurelijst in de Help-modal is dynamisch gesynchroniseerd met `version.json` en toont een `✓ Altijd Actueel` badge.

## 4. Deployment & GitHub Online Standaard: Alleen Online via GitHub
- Exclusief online via GitHub Pages en GitHub Actions (`.github/workflows/deploy.yml`).
- Elke wijziging wordt gecommit en gepusht naar `main`.
