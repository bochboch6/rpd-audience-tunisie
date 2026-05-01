from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional, List, Dict
import os
from dotenv import load_dotenv

load_dotenv()

from recommender import (get_liste_chaines, get_audience, recommandation_intelligente)
from agent_gemini import run_tool, SYSTEM_PROMPT, TOOLS_DECL

app = FastAPI(title="RPD Audience Tunisie API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DASHBOARD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'dashboard')
app.mount("/static", StaticFiles(directory=DASHBOARD_DIR), name="static")

@app.get("/")
def root():
    return FileResponse(os.path.join(DASHBOARD_DIR, 'index.html'))

@app.get("/chaines")
def chaines():
    return {"chaines": get_liste_chaines()}

@app.get("/audience/{chaine}/{heure}")
def audience(chaine: str, heure: int):
    return get_audience(chaine, heure)

class RecoRequest(BaseModel):
    chaine:     str
    objectif:   str
    sexe:       Optional[str] = None
    age_groupe: Optional[str] = None
    revenu:     Optional[str] = None

@app.post("/recommande")
def recommande(req: RecoRequest):
    return recommandation_intelligente(
        req.chaine, req.objectif,
        req.sexe, req.age_groupe, req.revenu
    )

# ─── CHATBOT AGENT ────────────────────────────────────────────────────────────

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL   = "gemini-2.5-flash"


class ChatRequest(BaseModel):
    message: str
    history: List[Dict[str, str]] = []


@app.post("/chat")
async def chat(req: ChatRequest):
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=GEMINI_API_KEY)

        # Convert frontend history (list of {role, content}) to types.Content objects
        contents = []
        for msg in req.history:
            role = "user" if msg.get("role") == "user" else "model"
            contents.append(types.Content(
                role=role,
                parts=[types.Part.from_text(text=msg.get("content", ""))]
            ))
        contents.append(types.Content(
            role="user",
            parts=[types.Part.from_text(text=req.message)]
        ))

        # TOOLS_DECL is already a types.Tool object — pass it directly
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[TOOLS_DECL],
        )

        for _ in range(6):
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=contents,
                config=config,
            )

            model_content = response.candidates[0].content
            tool_calls = [
                p.function_call
                for p in model_content.parts
                if hasattr(p, "function_call") and p.function_call
            ]

            # Add model turn to history
            contents.append(model_content)

            if not tool_calls:
                text_parts = [
                    p.text for p in model_content.parts
                    if hasattr(p, "text") and p.text
                ]
                return {"response": "\n".join(text_parts)}

            # Execute tools and collect results
            tool_response_parts = []
            for fc in tool_calls:
                result = run_tool(fc.name, dict(fc.args))
                tool_response_parts.append(
                    types.Part.from_function_response(
                        name=fc.name,
                        response=result,
                    )
                )

            contents.append(types.Content(role="tool", parts=tool_response_parts))

        return {"response": "Désolé, je n'ai pas pu générer une réponse. Veuillez réessayer."}

    except Exception as e:
        return {"response": f"Erreur serveur : {str(e)}"}
