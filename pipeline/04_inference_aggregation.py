import pandas as pd
import numpy as np
import os
import joblib
from sklearn.preprocessing import LabelEncoder

BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR    = os.path.join(BASE_DIR, 'data', 'raw')
PROC_DIR   = os.path.join(BASE_DIR, 'data', 'processed')
MODELS_DIR = os.path.join(BASE_DIR, 'data', 'models')

FEATURE_COLS = ['nb_events','nb_allumages','nb_changements','nb_extinctions',
                'nb_chaines_uniques','chaine_preferee','heure_moyenne',
                'heure_pic','nb_matin','nb_aprem','nb_soir','nb_nuit',
                'nb_genres_uniques','genre_prefere_enc']

def run():
    print("🔄 Inférence + Agrégation...")

    features  = pd.read_csv(os.path.join(PROC_DIR, 'features_foyers.csv'))
    df_rpd    = pd.read_csv(os.path.join(RAW_DIR,  'rpd_events.csv'))
    df_grille = pd.read_csv(os.path.join(RAW_DIR,  'grille_tv.csv'))

    # Encoder genre
    le = joblib.load(os.path.join(MODELS_DIR, 'label_encoder_genre.pkl'))
    features['genre_prefere_enc'] = le.transform(
        features['genre_prefere'].fillna('inconnu')
    )

    X = features[FEATURE_COLS]

    # Inférence
    cibles = ['age_groupe', 'sexe', 'revenu', 'enfants']
    for cible in cibles:
        clf = joblib.load(os.path.join(MODELS_DIR, f'model_{cible}.pkl'))
        features[f'{cible}_pred'] = clf.predict(X)
        print(f"✅ Inférence : {cible}")

    # Audience qualifiée
    df_rpd['timestamp'] = pd.to_datetime(df_rpd['timestamp'])
    df_rpd['heure']     = df_rpd['timestamp'].dt.hour

    profils    = features[['foyer_id','age_groupe_pred','sexe_pred',
                            'revenu_pred','enfants_pred']]
    df_audience = df_rpd.merge(profils, on='foyer_id', how='left')
    df_audience.to_csv(os.path.join(PROC_DIR, 'audience_qualifiee.csv'), index=False)
    print(f"✅ audience_qualifiee.csv : {len(df_audience)} lignes")

    # Agrégation par chaîne + heure
    df_grille_unique = df_grille[['chaine_id','nom_chaine','genre']].drop_duplicates()
    df_agg = df_audience.merge(
        df_grille_unique, left_on='chaine_to', right_on='chaine_id', how='left'
    )

    audience_ch = df_agg.groupby(
        ['nom_chaine','heure','age_groupe_pred','sexe_pred','revenu_pred']
    ).size().reset_index(name='nb_foyers')

    audience_ch = audience_ch.dropna().sort_values(['nom_chaine','heure'])
    audience_ch.to_csv(
        os.path.join(PROC_DIR, 'audience_par_chaine_heure.csv'), index=False
    )
    print(f"✅ audience_par_chaine_heure.csv : {len(audience_ch)} lignes")
    print(f"✅ {audience_ch['nom_chaine'].nunique()} chaînes")

if __name__ == '__main__':
    run()