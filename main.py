import hashlib
import json
import re
from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List

app = FastAPI(title="JetX Advanced Predictor")

# Structure des données entrantes
class JetXInput(BaseModel):
    multiplier: float
    timestamp: str  # Format HH:mm:ss
    hash_value: str
    raw_history: str # Texte brut ou JSON des derniers résultats

# Structure des résultats
class Prediction(BaseModel):
    id: int
    heure_cible: str
    multiplicateur_estime: str
    fiabilite: str

def extraire_donnees_historique(raw_text: str):
    """
    Analyse le texte brut pour trouver les derniers multiplicateurs > 2.0.
    Simule une extraction de patterns.
    """
    # Recherche de nombres décimaux suivis de 'x' ou simplement des nombres
    multiplicateurs = re.findall(r"(\d+\.\d+)x?", raw_text)
    valeurs = [float(m) for m in multiplicateurs]
    
    # Calcul de la "densité" de gros multiplicateurs (volatilité)
    gros_mults = [v for v in valeurs if v > 2.0]
    if not gros_mults:
        return 0.5
    return len(gros_mults) / len(valeurs) if len(valeurs) > 0 else 0.5

def calculer_derivee_hash(hash_str: str):
    """Analyse la complexité du SHA-256 pour ajuster les secondes."""
    try:
        # Utilisation des 8 derniers caractères pour plus de précision
        last_hex = hash_str[-8:]
        return int(last_hex, 16) % 60 # Retourne une valeur entre 0 et 59
    except:
        return 30

@app.post("/analyser", response_model=List[Prediction])
async def analyser_donnees(data: JetXInput):
    try:
        # 1. Préparation du temps de base
        format_heure = "%H:%M:%S"
        heure_depart = datetime.strptime(data.timestamp, format_heure)
        
        # 2. Analyse de l'historique (L'amélioration proposée)
        densite = extraire_donnees_historique(data.raw_history)
        
        # 3. Calcul du décalage basé sur le Hash
        secondes_hash = calculer_derivee_hash(data.hash_value)
        
        predictions = []
        
        # Intervalles cibles : 3min, 3min40, 4min20, 5min
        intervalles_de_base = [180, 220, 260, 300]
        
        for i, intervalle in enumerate(intervalles_de_base):
            # Ajustement dynamique : 
            # Si densité élevée, on réduit l'attente. Si faible, on augmente.
            ajustement_densite = int((1 - densite) * 20)
            
            total_secondes = intervalle + secondes_hash + ajustement_densite
            heure_predite = heure_depart + timedelta(seconds=total_secondes)
            
            # Calcul de probabilité pseudo-statistique
            # On base la fiabilité sur la force du multiplicateur d'entrée et le hash
            base_fiabilite = 70 + (data.multiplier / 10) + (densite * 10)
            fiabilite_finale = min(round(base_fiabilite, 1), 97.4)
            
            predictions.append(
                Prediction(
                    id=i + 1,
                    heure_cible=heure_predite.strftime(format_heure),
                    multiplicateur_estime="> 3.50x",
                    fiabilite=f"{fiabilite_finale}%"
                )
            )
            
        return predictions

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erreur d'analyse: {str(e)}")

# Pour le déploiement local
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
