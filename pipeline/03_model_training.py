import pandas as pd
import numpy as np
import os
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

BASE_DIR    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC_DIR    = os.path.join(BASE_DIR, 'data', 'processed')
RAW_DIR     = os.path.join(BASE_DIR, 'data', 'raw')
MODELS_DIR  = os.path.join(BASE_DIR, 'data', 'models')
os.makedirs(MODELS_DIR, exist_ok=True)

FEATURE_COLS = ['nb_events','nb_allumages','nb_changements','nb_extinctions',
                'nb_chaines_uniques','chaine_preferee','heure_moyenne',
                'heure_pic','nb_matin','nb_aprem','nb_soir','nb_nuit',
                'nb_genres_uniques','genre_prefere_enc']

def run():
    print("🔄 Entraînement des modèles ML...")

    features  = pd.read_csv(os.path.join(PROC_DIR, 'features_foyers.csv'))
    df_foyers = pd.read_csv(os.path.join(RAW_DIR,  'foyers.csv'))
    df        = features.merge(df_foyers, on='foyer_id')

    # Encoder genre
    le = LabelEncoder()
    df['genre_prefere_enc'] = le.fit_transform(df['genre_prefere'].fillna('inconnu'))
    joblib.dump(le, os.path.join(MODELS_DIR, 'label_encoder_genre.pkl'))

    X      = df[FEATURE_COLS]
    cibles = ['age_groupe', 'sexe', 'revenu', 'enfants']

    for cible in cibles:
        y = df[cible]
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        clf = RandomForestClassifier(n_estimators=100, random_state=42)
        clf.fit(X_train, y_train)
        score = clf.score(X_test, y_test)
        print(f"✅ {cible:12} → {score:.1%}")
        joblib.dump(clf, os.path.join(MODELS_DIR, f'model_{cible}.pkl'))

    print("\n✅ Modèles sauvegardés dans data/models/")

if __name__ == '__main__':
    run()