from fastapi import FastAPI, HTTPException
import httpx
import psycopg2
from pydantic import BaseModel
from typing import List
import os

app = FastAPI(title="Profil Service - Bot-Hunter")

# Informations de connexion (Pointent vers vos conteneurs Docker)
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "bothunter_db")
DB_USER = os.getenv("DB_USER", "bothunter_user")
DB_PASS = os.getenv("DB_PASS", "bothunter_password")

# URL de l'API Mock (à adapter selon l'emplacement exact de votre mock)
MOCK_API_URL = "http://localhost:8000/mock/profiles" 

# Modèles de données internes (DTO) conformes à votre diagramme de classes
class PublicationDTO(BaseModel):
    id: str
    contenu: str
    timestamp: str
    likes: int
    retweets: int

class ProfilSocialDTO(BaseModel):
    id: str
    username: str
    nbFollowers: int
    dateCreation: str
    isVerified: bool
    publications: List[PublicationDTO]

@app.get("/profil/{profil_id}", response_model=ProfilSocialDTO)
async def get_and_normalize_profil(profil_id: str):
    # 1. Récupération des données brutes depuis le Mock API sociale
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{MOCK_API_URL}/{profil_id}")
            if response.status_code != 200:
                raise HTTPException(status_code=404, detail="Profil introuvable sur la plateforme sociale")
            raw_data = response.json()
        except httpx.RequestError:
            raise HTTPException(status_code=503, detail="Le service Mock API sociale est inaccessible")

    # 2. Pattern Adapter : Transformation/Normalisation des données
    try:
        profil_adapte = ProfilSocialDTO(
            id=raw_data.get("id"),
            username=raw_data.get("username"),
            nbFollowers=raw_data.get("nb_followers", 0),
            dateCreation=raw_data.get("date_creation", ""),
            isVerified=raw_data.get("is_verified", False),
            publications=[
                PublicationDTO(
                    id=pub.get("id"),
                    contenu=pub.get("text") or pub.get("contenu"),
                    timestamp=pub.get("timestamp"),
                    likes=pub.get("likes", 0),
                    retweets=pub.get("retweets", 0)
                ) for pub in raw_data.get("publications", [])
            ]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la normalisation : {str(e)}")

    # 3. Persistance dans la base de données PostgreSQL locale (Docker)
    try:
        conn = psycopg2.connect(host=DB_HOST, database=DB_NAME, user=DB_USER, password=DB_PASS)
        cursor = conn.cursor()
        
        cursor.execute(
            """
            INSERT INTO profil_social (id, username, nb_followers, date_creation, is_verified, source)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE SET username = EXCLUDED.username;
            """,
            (profil_adapte.id, profil_adapte.username, profil_adapte.nbFollowers, 
             profil_adapte.dateCreation or None, profil_adapte.isVerified, "MockAPI")
        )
        conn.commit()
        cursor.close()
        conn.close()
    except Exception as db_err:
        # On affiche l'erreur en console mais on renvoie quand même le profil pour ne pas bloquer le système
        print(f"[Erreur Base de données] Sauvegarde échouée : {db_err}")

    return profil_adapte
