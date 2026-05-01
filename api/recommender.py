import pandas as pd
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE_DIR, 'data', 'processed', 'audience_par_chaine_heure.csv')

df = pd.read_csv(CSV_PATH)

def get_liste_chaines():
    return sorted(df['nom_chaine'].dropna().unique().tolist())

def get_audience(chaine: str, heure: int):
    filtre = df[(df['nom_chaine'] == chaine) & (df['heure'] == heure)]
    if filtre.empty:
        return {"error": f"Pas de données pour {chaine} à {heure}h"}
    total = int(filtre['nb_foyers'].sum())
    age    = filtre.groupby('age_groupe_pred')['nb_foyers'].sum().to_dict()
    sexe   = filtre.groupby('sexe_pred')['nb_foyers'].sum().to_dict()
    revenu = filtre.groupby('revenu_pred')['nb_foyers'].sum().to_dict()
    return {
        "chaine": chaine,
        "heure": heure,
        "total_foyers": total,
        "par_age": {k: int(v) for k, v in age.items()},
        "par_sexe": {k: int(v) for k, v in sexe.items()},
        "par_revenu": {k: int(v) for k, v in revenu.items()}
    }

def get_meilleur_horaire(chaine: str, sexe=None, age=None, revenu=None):
    filtre = df[df['nom_chaine'] == chaine].copy()
    if sexe:   filtre = filtre[filtre['sexe_pred'] == sexe]
    if age:    filtre = filtre[filtre['age_groupe_pred'] == age]
    if revenu: filtre = filtre[filtre['revenu_pred'] == revenu]
    if filtre.empty:
        return {"error": "Aucun foyer ne correspond à cette cible"}
    par_heure       = filtre.groupby('heure')['nb_foyers'].sum()
    meilleure_heure = int(par_heure.idxmax())
    top3            = par_heure.sort_values(ascending=False).head(3)
    return {
        "chaine": chaine,
        "meilleure_heure": meilleure_heure,
        "nb_foyers": int(par_heure.max()),
        "top3_heures": {int(h): int(v) for h, v in top3.items()}
    }

def recommandation_intelligente(chaine: str, objectif: str,
                                 sexe=None, age=None, revenu=None):
    data = get_meilleur_horaire(chaine, sexe, age, revenu)
    if "error" in data:
        return data

    # Construire recommandation sans LLM
    profil = []
    if sexe:   profil.append("femmes" if sexe == "F" else "hommes")
    if age:    profil.append(f"{age} ans")
    if revenu: profil.append(f"revenu {revenu}")
    profil_str = ", ".join(profil) if profil else "tous profils"

    top3 = data['top3_heures']
    heures_list = list(top3.keys())

    recommandation = f"""📺 RECOMMANDATION PUBLICITAIRE — {chaine}

🎯 Objectif : {objectif}
👥 Cible : {profil_str}

✅ MEILLEUR HORAIRE : {data['meilleure_heure']}h00
   → {data['nb_foyers']} foyers touchés

🥈 Horaire alternatif : {heures_list[1] if len(heures_list) > 1 else 'N/A'}h00
   → {list(top3.values())[1] if len(top3) > 1 else 'N/A'} foyers

🥉 3ème option : {heures_list[2] if len(heures_list) > 2 else 'N/A'}h00
   → {list(top3.values())[2] if len(top3) > 2 else 'N/A'} foyers

💡 CONSEIL : Le prime time tunisien est entre 20h et 22h.
   Pour maximiser l'impact, privilégiez {data['meilleure_heure']}h00
   sur {chaine} pour toucher votre cible ({profil_str})."""

    return {
        "recommandation": recommandation,
        "donnees": data
    }