import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
import random

random.seed(42)
np.random.seed(42)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR  = os.path.join(BASE_DIR, 'data', 'raw')
os.makedirs(RAW_DIR, exist_ok=True)

# ─── Configuration ────────────────────────────────────────
NB_FOYERS    = 5000
NB_JOURS     = 7
DATE_DEBUT   = datetime(2026, 4, 7)

GOUVERNORATS = ['Tunis','Sfax','Sousse','Kairouan','Bizerte',
                'Gabes','Ariana','Gafsa','Monastir','Sidi Bouzid']

CONNEXIONS   = ['iptv', 'hertzien', 'satellite']
AGE_GROUPES  = ['18-24', '25-34', '35-44', '45+']
REVENUS      = ['faible', 'moyen', 'eleve']

CHAINES = {
    1: 'Watania 1', 2: 'Watania 2', 3: 'Hannibal TV',
    4: 'Nessma TV', 5: 'TNN',       6: 'Attessia TV',
    7: 'MBC1',      8: 'MBC4',      9: 'beIN Sports 1',
    10: 'beIN Sports 2', 11: 'France 24 Arabe',
    12: 'Al Jazeera', 13: 'Dubai TV', 14: 'Rotana',
    15: 'Telvza TV'
}

GENRES = {
    1: 'religion',  2: 'religion',  3: 'feuilleton',
    4: 'feuilleton',5: 'info',      6: 'info',
    7: 'feuilleton',8: 'feuilleton',9: 'sport',
    10: 'sport',   11: 'info',     12: 'info',
    13: 'variete', 14: 'musique',  15: 'info'
}

# ─── Générer foyers ───────────────────────────────────────
def generer_foyers():
    foyers = []
    for i in range(NB_FOYERS):
        gouv = random.choice(GOUVERNORATS)
        foyers.append({
            'foyer_id':       f'TN_{i:05d}',
            'gouvernorat':    gouv,
            'is_grand_tunis': 1 if gouv in ['Tunis','Ariana'] else 0,
            'type_connexion': random.choice(CONNEXIONS),
            'age_groupe':     random.choice(AGE_GROUPES),
            'sexe':           random.choice(['H', 'F']),
            'revenu':         random.choice(REVENUS),
            'enfants':        random.randint(0, 1)
        })
    df = pd.DataFrame(foyers)
    df.to_csv(os.path.join(RAW_DIR, 'foyers.csv'), index=False)
    print(f"✅ foyers.csv : {len(df)} foyers")
    return df

# ─── Générer événements RPD ───────────────────────────────
def generer_rpd(df_foyers):
    events = []
    for _, foyer in df_foyers.iterrows():
        for jour in range(NB_JOURS):
            date = DATE_DEBUT + timedelta(days=jour)
            nb_sessions = random.randint(1, 5)
            chaine_courante = 0

            for _ in range(nb_sessions):
                heure = random.choices(
                    range(24),
                    weights=[1,1,1,1,1,1,2,3,3,3,4,4,
                             5,5,5,6,7,8,9,10,10,9,7,4]
                )[0]
                minute  = random.randint(0, 59)
                seconde = random.randint(0, 59)
                ts = date.replace(hour=heure, minute=minute, second=seconde)

                chaine_to = random.choice(list(CHAINES.keys()))
                events.append({
                    'foyer_id':    foyer['foyer_id'],
                    'timestamp':   ts,
                    'action':      'allumage',
                    'chaine_from': chaine_courante,
                    'chaine_to':   chaine_to
                })
                chaine_courante = chaine_to

                nb_zaps = random.randint(0, 8)
                for _ in range(nb_zaps):
                    ts += timedelta(minutes=random.randint(2, 30))
                    nouvelle_chaine = random.choice(list(CHAINES.keys()))
                    events.append({
                        'foyer_id':    foyer['foyer_id'],
                        'timestamp':   ts,
                        'action':      'changement',
                        'chaine_from': chaine_courante,
                        'chaine_to':   nouvelle_chaine
                    })
                    chaine_courante = nouvelle_chaine

                ts += timedelta(minutes=random.randint(10, 60))
                events.append({
                    'foyer_id':    foyer['foyer_id'],
                    'timestamp':   ts,
                    'action':      'extinction',
                    'chaine_from': chaine_courante,
                    'chaine_to':   0
                })
                chaine_courante = 0

    df = pd.DataFrame(events)
    df.to_csv(os.path.join(RAW_DIR, 'rpd_events.csv'), index=False)
    print(f"✅ rpd_events.csv : {len(df)} événements")
    return df

# ─── Générer grille TV ────────────────────────────────────
def generer_grille():
    jours   = ['Lundi','Mardi','Mercredi','Jeudi','Vendredi','Samedi','Dimanche']
    lignes  = []
    for jour in jours:
        for heure in range(24):
            for chaine_id, nom in CHAINES.items():
                lignes.append({
                    'jour':      jour,
                    'heure':     heure,
                    'chaine_id': chaine_id,
                    'nom_chaine':nom,
                    'genre':     GENRES[chaine_id],
                    'genre_id':  list(CHAINES.keys()).index(chaine_id) + 1
                })
    df = pd.DataFrame(lignes)
    df.to_csv(os.path.join(RAW_DIR, 'grille_tv.csv'), index=False)
    print(f"✅ grille_tv.csv : {len(df)} lignes")
    return df

# ─── Main ─────────────────────────────────────────────────
if __name__ == '__main__':
    print("🚀 Génération des données...")
    df_foyers = generer_foyers()
    generer_rpd(df_foyers)
    generer_grille()
    print("\n✅ Données générées dans data/raw/")