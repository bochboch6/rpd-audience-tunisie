"""
📺 Agent Publicitaire TV Tunisien — VERSION GRATUITE (Google Gemini)
=====================================================================
100% GRATUIT — Gemini 2.5 Flash via Google AI Studio
Aucune carte bancaire requise.

Usage:
    python agent_gemini.py

Dépendances:
    pip install google-genai pandas python-dotenv
"""

import os
import json
import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

# ─────────────────────────────────────────────
# 1. CHARGEMENT DES DONNÉES
# ─────────────────────────────────────────────
CSV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 
                        "data", "processed", "audience_par_chaine_heure.csv")
DF = pd.read_csv(CSV_PATH)

# ─────────────────────────────────────────────
# 2. MOTEUR DE SCORING
# ─────────────────────────────────────────────

def compute_scores(target_ages, target_sex, target_rev,
                   w_age=0.4, w_sex=0.3, w_rev=0.3):
    df = DF.copy()
    total = (df.groupby(["nom_chaine", "heure"])["nb_foyers"]
               .sum().reset_index()
               .rename(columns={"nb_foyers": "total_audience"}))

    def match_sum(col, vals, label):
        mask = df[col].isin(vals) if vals else pd.Series([True] * len(df))
        return (df[mask].groupby(["nom_chaine", "heure"])["nb_foyers"]
                .sum().reset_index().rename(columns={"nb_foyers": label}))

    r = total.copy()
    for sub in [match_sum("age_groupe_pred", target_ages, "age_f"),
                match_sum("sexe_pred",       target_sex,  "sex_f"),
                match_sum("revenu_pred",     target_rev,  "rev_f")]:
        r = r.merge(sub, on=["nom_chaine", "heure"], how="left")
    r = r.fillna(0)

    T = r["total_audience"].replace(0, 1)
    r["age_pct"] = r["age_f"] / T
    r["sex_pct"] = r["sex_f"] / T
    r["rev_pct"] = r["rev_f"] / T
    r["SPA"] = w_age * r["age_pct"] + w_sex * r["sex_pct"] + w_rev * r["rev_pct"]
    r["SVP"] = r["total_audience"] * r["SPA"]
    mx = r["SVP"].max()
    r["score_norm"] = (r["SVP"] / mx * 100).round(1) if mx > 0 else 0
    return r.sort_values("score_norm", ascending=False).reset_index(drop=True)


def top_slots_fn(target_ages, target_sex, target_rev, n=5, **kw):
    cols = ["nom_chaine", "heure", "total_audience", "SPA", "SVP", "score_norm",
            "age_pct", "sex_pct", "rev_pct"]
    result = compute_scores(target_ages, target_sex, target_rev, **kw).head(n)
    out = []
    for _, row in result.iterrows():
        out.append({
            "chaine": row["nom_chaine"], "heure": int(row["heure"]),
            "score": float(row["score_norm"]),
            "audience_totale": int(row["total_audience"]),
            "foyers_cibles": int(row["SVP"]),
            "age_pct": round(float(row["age_pct"]) * 100, 1),
            "sex_pct": round(float(row["sex_pct"]) * 100, 1),
            "rev_pct": round(float(row["rev_pct"]) * 100, 1),
        })
    return out


def evaluate_slot_fn(heure, chaine, target_ages, target_sex, target_rev, **kw):
    scores = compute_scores(target_ages, target_sex, target_rev, **kw)
    mask = scores["heure"] == heure
    if chaine:
        mask = mask & (scores["nom_chaine"].str.lower() == chaine.lower())
    sub = scores[mask]
    if sub.empty:
        return {"found": False, "message": "Créneau introuvable dans les données"}
    b = sub.iloc[0]
    return {
        "found": True, "chaine": b["nom_chaine"], "heure": int(b["heure"]),
        "score": float(b["score_norm"]),
        "audience_totale": int(b["total_audience"]),
        "foyers_cibles": int(b["SVP"]),
        "age_pct": round(float(b["age_pct"]) * 100, 1),
        "sex_pct": round(float(b["sex_pct"]) * 100, 1),
        "rev_pct": round(float(b["rev_pct"]) * 100, 1),
    }


def audience_stats_fn(heure=None, chaine=None):
    df = DF.copy()
    if heure:  df = df[df["heure"] == heure]
    if chaine: df = df[df["nom_chaine"].str.lower() == chaine.lower()]
    if df.empty: return {"found": False}
    return {
        "found": True,
        "total_foyers": int(df["nb_foyers"].sum()),
        "by_age":   df.groupby("age_groupe_pred")["nb_foyers"].sum().to_dict(),
        "by_sex":   df.groupby("sexe_pred")["nb_foyers"].sum().to_dict(),
        "by_rev":   df.groupby("revenu_pred")["nb_foyers"].sum().to_dict(),
        "by_chain": df.groupby("nom_chaine")["nb_foyers"].sum()
                      .sort_values(ascending=False).to_dict(),
    }

# ─────────────────────────────────────────────
# 3. DÉCLARATION DES TOOLS (nouveau SDK google-genai)
# ─────────────────────────────────────────────

get_best_slots_decl = types.FunctionDeclaration(
    name="get_best_slots",
    description="Retourne les N meilleurs créneaux publicitaires TV pour une cible (âge, sexe, revenu).",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "target_ages": types.Schema(
                type=types.Type.ARRAY,
                items=types.Schema(type=types.Type.STRING),
                description="Tranches d'âge cibles : 18-24, 25-34, 35-44, 45+",
            ),
            "target_sex": types.Schema(
                type=types.Type.ARRAY,
                items=types.Schema(type=types.Type.STRING),
                description="Sexe cible : H (Homme) ou F (Femme)",
            ),
            "target_rev": types.Schema(
                type=types.Type.ARRAY,
                items=types.Schema(type=types.Type.STRING),
                description="Revenu cible : faible, moyen, eleve",
            ),
            "w_age": types.Schema(type=types.Type.NUMBER, description="Poids âge (défaut 0.4)"),
            "w_sex": types.Schema(type=types.Type.NUMBER, description="Poids sexe (défaut 0.3)"),
            "w_rev": types.Schema(type=types.Type.NUMBER, description="Poids revenu (défaut 0.3)"),
            "n": types.Schema(type=types.Type.INTEGER, description="Nombre de résultats (défaut 5)"),
        },
        required=["target_ages", "target_sex", "target_rev"],
    ),
)

evaluate_slot_decl = types.FunctionDeclaration(
    name="evaluate_slot",
    description="Évalue la pertinence d'un créneau horaire précis pour une cible publicitaire.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "heure": types.Schema(type=types.Type.INTEGER, description="Heure du créneau (10 à 23)"),
            "chaine": types.Schema(type=types.Type.STRING, description="Nom de la chaîne (optionnel)"),
            "target_ages": types.Schema(
                type=types.Type.ARRAY, items=types.Schema(type=types.Type.STRING),
                description="Tranches d'âge : 18-24, 25-34, 35-44, 45+",
            ),
            "target_sex": types.Schema(
                type=types.Type.ARRAY, items=types.Schema(type=types.Type.STRING),
                description="Sexe : H ou F",
            ),
            "target_rev": types.Schema(
                type=types.Type.ARRAY, items=types.Schema(type=types.Type.STRING),
                description="Revenu : faible, moyen, eleve",
            ),
            "w_age": types.Schema(type=types.Type.NUMBER),
            "w_sex": types.Schema(type=types.Type.NUMBER),
            "w_rev": types.Schema(type=types.Type.NUMBER),
        },
        required=["heure", "target_ages", "target_sex", "target_rev"],
    ),
)

audience_stats_decl = types.FunctionDeclaration(
    name="get_audience_stats",
    description="Statistiques d'audience TV tunisienne. Filtre optionnel par heure et/ou chaîne.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "heure": types.Schema(type=types.Type.INTEGER, description="Heure (0 = toutes, sinon 10-23)"),
            "chaine": types.Schema(type=types.Type.STRING, description="Nom de la chaîne (vide = toutes)"),
        },
    ),
)

TOOLS_DECL = types.Tool(function_declarations=[
    get_best_slots_decl,
    evaluate_slot_decl,
    audience_stats_decl,
])

# ─────────────────────────────────────────────
# 4. EXÉCUTEUR DE TOOLS
# ─────────────────────────────────────────────

def run_tool(name: str, args: dict) -> dict:
    try:
        if name == "get_best_slots":
            result = top_slots_fn(
                target_ages=args["target_ages"],
                target_sex=args["target_sex"],
                target_rev=args["target_rev"],
                n=args.get("n", 5),
                w_age=args.get("w_age", 0.4),
                w_sex=args.get("w_sex", 0.3),
                w_rev=args.get("w_rev", 0.3),
            )
            return {"slots": result}

        elif name == "evaluate_slot":
            return evaluate_slot_fn(
                heure=args["heure"],
                chaine=args.get("chaine", ""),
                target_ages=args["target_ages"],
                target_sex=args["target_sex"],
                target_rev=args["target_rev"],
                w_age=args.get("w_age", 0.4),
                w_sex=args.get("w_sex", 0.3),
                w_rev=args.get("w_rev", 0.3),
            )

        elif name == "get_audience_stats":
            h = args.get("heure", 0)
            return audience_stats_fn(
                heure=h if h and h > 0 else None,
                chaine=args.get("chaine", "") or None,
            )

        return {"error": f"Tool inconnu : {name}"}
    except Exception as e:
        return {"error": str(e)}

# ─────────────────────────────────────────────
# 5. AGENT CONVERSATIONNEL
# ─────────────────────────────────────────────

SYSTEM_PROMPT = """Tu es un expert en planification publicitaire TV pour le marché tunisien.
Tu as accès à des données d'audience réelles de 15 chaînes TV tunisiennes :
Attessia TV, Hannibal TV, Nessma TV, Watania 1, Watania 2, TF1 (sat), France 24 Arabe,
MBC1, MBC4, beIN Sports 1, beIN Sports 2, Cartoon Network, Dubai TV, El Hiwar, Telvza TV.

Heures disponibles : 10h à 23h.
Tranches d'âge : 18-24, 25-34, 35-44, 45+.
Sexe : H (Homme), F (Femme).
Revenu : faible, moyen, eleve.

RÈGLES :
1. Si le produit est vague, demande la cible (âge, sexe, revenu) naturellement.
2. Pour une suggestion → get_best_slots, présente TOP 5 avec scores.
3. Pour évaluer un créneau → evaluate_slot, verdict ✅/❌ clair.
4. Pour des stats → get_audience_stats.
5. Explique les scores simplement (ex: 87/100 = excellent créneau).
6. Utilise des emojis 📺 🎯 ✅ ❌ 📊.
7. Réponds TOUJOURS en français."""


def run_agent():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("\n❌ GEMINI_API_KEY non trouvée !")
        print("   1. Allez sur https://aistudio.google.com/apikey")
        print("   2. Créez une clé (bouton 'Create API key')")
        print("   3. Créez un fichier .env avec : GEMINI_API_KEY=AIza...")
        exit(1)

    client = genai.Client(api_key=api_key)

    print("\n" + "=" * 60)
    print("   AGENT PUBLICITAIRE TV TUNISIEN  (Gemini — GRATUIT)")
    print("=" * 60)
    print("Exemples de questions :")
    print("  'Je veux faire de la pub pour une voiture'")
    print("  '20h sur Nessma TV est bien pour du parfum ?'")
    print("  'Statistiques audience 21h'")
    print("  'Meilleur creneau pour toucher les jeunes hommes ?'")
    print("Tapez 'quit' pour quitter.\n")

    # Historique de conversation
    history = []

    while True:
        user_input = input("Vous : ").strip()
        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "q"):
            print("Au revoir !")
            break

        history.append(types.Content(
            role="user",
            parts=[types.Part.from_text(text=user_input)]
        ))

        print("  [Calcul en cours...]")

        # ── Boucle agentic ────────────────────────────────────────────
        while True:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=history,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    tools=[TOOLS_DECL],
                ),
            )

            # Vérifier si des function calls sont nécessaires
            tool_calls = []
            text_parts = []

            for part in response.candidates[0].content.parts:
                if hasattr(part, "function_call") and part.function_call:
                    tool_calls.append(part.function_call)
                elif hasattr(part, "text") and part.text:
                    text_parts.append(part.text)

            # Ajouter la réponse à l'historique
            history.append(response.candidates[0].content)

            if not tool_calls:
                # Réponse finale
                print(f"\nAgent : {''.join(text_parts)}\n")
                break

            # Exécuter les tools et ajouter les résultats
            tool_results = []
            for fc in tool_calls:
                print(f"  [🔧 {fc.name}...]")
                result = run_tool(fc.name, dict(fc.args))
                tool_results.append(
                    types.Part.from_function_response(
                        name=fc.name,
                        response=result,
                    )
                )

            history.append(types.Content(role="tool", parts=tool_results))
            # Continuer la boucle pour que Gemini traite les résultats


if __name__ == "__main__":
    run_agent()