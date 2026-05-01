import pandas as pd
import numpy as np
import os

BASE_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR   = os.path.join(BASE_DIR, 'data', 'raw')
PROC_DIR  = os.path.join(BASE_DIR, 'data', 'processed')
os.makedirs(PROC_DIR, exist_ok=True)

def run():
    print("🔄 Feature Engineering...")

    # Charger
    df_foyers = pd.read_csv(os.path.join(RAW_DIR, 'foyers.csv'))
    df_rpd    = pd.read_csv(os.path.join(RAW_DIR, 'rpd_events.csv'))
    df_grille = pd.read_csv(os.path.join(RAW_DIR, 'grille_tv.csv'))

    df_rpd['timestamp'] = pd.to_datetime(df_rpd['timestamp'])
    df_rpd['heure']     = df_rpd['timestamp'].dt.hour
    df_rpd['jour']      = df_rpd['timestamp'].dt.day_name()

    # Features de base
    features = df_rpd.groupby('foyer_id').agg(
        nb_events          = ('foyer_id', 'count'),
        nb_allumages       = ('action', lambda x: (x=='allumage').sum()),
        nb_changements     = ('action', lambda x: (x=='changement').sum()),
        nb_extinctions     = ('action', lambda x: (x=='extinction').sum()),
        nb_chaines_uniques = ('chaine_to', 'nunique'),
        chaine_preferee    = ('chaine_to', lambda x: x.value_counts().idxmax()),
    ).reset_index()

    # Features temporelles
    temps = df_rpd.groupby('foyer_id').agg(
        heure_moyenne = ('heure', 'mean'),
        heure_pic     = ('heure', lambda x: x.value_counts().idxmax()),
    ).reset_index()

    for nom, h_min, h_max in [('matin',6,11),('aprem',12,17),('soir',18,22),('nuit',23,5)]:
        counts = df_rpd[df_rpd['heure'].between(h_min, h_max)]\
                    .groupby('foyer_id').size().reset_index(name=f'nb_{nom}')
        temps  = temps.merge(counts, on='foyer_id', how='left')

    temps = temps.fillna(0)
    features = features.merge(temps, on='foyer_id')

    # Features genres
    df_rpd_genre = df_rpd.merge(
        df_grille[['chaine_id','genre']],
        left_on='chaine_to', right_on='chaine_id', how='left'
    )
    genre_feat = df_rpd_genre.groupby('foyer_id').agg(
        genre_prefere     = ('genre', lambda x: x.value_counts().idxmax()),
        nb_genres_uniques = ('genre', 'nunique'),
    ).reset_index()

    features = features.merge(genre_feat, on='foyer_id', how='left')

    # Sauvegarder
    out = os.path.join(PROC_DIR, 'features_foyers.csv')
    features.to_csv(out, index=False)
    print(f"✅ features_foyers.csv : {features.shape[0]} foyers x {features.shape[1]} colonnes")

if __name__ == '__main__':
    run()