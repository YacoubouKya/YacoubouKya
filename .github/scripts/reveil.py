"""Garde les applications Streamlit Community Cloud éveillées.

Streamlit met en veille une application après 12 heures sans visite. Ce script
ouvre chaque application dans un navigateur sans écran ; si elle est en veille,
il clique sur le bouton de réveil puis attend qu'elle ait redémarré.
"""

import sys
import time

from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

APPLICATIONS = [
    "https://data-tool-koumai.streamlit.app/",
    "https://climateriskanalytics.streamlit.app/",
    "https://horaires-priere-nima.streamlit.app/",
]

BOUTON_REVEIL = "Yes, get this app back up"
DELAI_DEMARRAGE = 240  # secondes accordées à une application pour redémarrer


def est_en_veille(page) -> bool:
    return page.get_by_role("button", name=BOUTON_REVEIL).count() > 0


def application_chargee(page) -> bool:
    """L'application tourne quand son cadre Streamlit affiche du contenu."""
    for frame in page.frames:
        try:
            if frame.locator('[data-testid="stApp"]').count() > 0:
                return True
        except Exception:
            continue
    return False


def visiter(page, url: str) -> bool:
    page.goto(url, wait_until="domcontentloaded", timeout=90_000)
    time.sleep(10)
    if est_en_veille(page):
        print(f"{url} : en veille, réveil en cours")
        page.get_by_role("button", name=BOUTON_REVEIL).click()
    debut = time.time()
    while time.time() - debut < DELAI_DEMARRAGE:
        if application_chargee(page):
            print(f"{url} : active")
            return True
        time.sleep(10)
        if est_en_veille(page):
            page.get_by_role("button", name=BOUTON_REVEIL).click()
    print(f"{url} : pas de réponse après {DELAI_DEMARRAGE} s")
    return False


def main() -> int:
    echecs = []
    with sync_playwright() as p:
        navigateur = p.chromium.launch()
        for url in APPLICATIONS:
            page = navigateur.new_page()
            try:
                ok = visiter(page, url)
                if not ok:
                    # Seconde tentative : le premier démarrage peut être long
                    ok = visiter(page, url)
            except PlaywrightTimeout as exc:
                print(f"{url} : délai dépassé ({exc})")
                ok = False
            finally:
                page.close()
            if not ok:
                echecs.append(url)
        navigateur.close()
    if echecs:
        print("Applications sans réponse : " + ", ".join(echecs))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
