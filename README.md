# Nederlands Openbaar Nieuws

Een dynamisch overzicht en zoekscherm voor openbaar Nederlands nieuws om te **lezen**, **kijken** en **horen** — volledig gehost en bijgewerkt vanuit GitHub (GitHub Actions + GitHub Pages).

## Hoe het werkt op GitHub

1. **GitHub Actions** (`.github/workflows/deploy.yml`) draait elke 30 minuten (en bij elke push naar `main`) en voert `scripts/build_news.py` uit.
2. Dit script verzamelt openbare Nederlandse RSS-, video- en podcastfeeds (NOS, NU.nl, RTL Nieuws, Tweakers, NPO Radio 1, NOS Jeugdjournaal, Nieuwsuur) en genereert `static/data/news.json`.
3. De statische website (`static/`) wordt automatisch uitgerold naar **GitHub Pages**.

## GitHub Pages activeren (eenmalig)

Ga op GitHub naar **Settings → Pages → Build and deployment → Source** en kies **GitHub Actions**. Daarna is de site bereikbaar op:
`https://petervroon-tech.github.io/nieuws/`
