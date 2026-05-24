-- Initialisation de la base de données Bot-Hunter

-- Table 1 : Profils sociaux récupérés
CREATE TABLE IF NOT EXISTS profil_social (
    id UUID PRIMARY KEY,
    username VARCHAR(100) NOT NULL,
    nb_followers INTEGER,
    date_creation DATE,
    is_verified BOOLEAN,
    source VARCHAR(50)
);

-- Table 2 : Rapports d'analyse générés
CREATE TABLE IF NOT EXISTS rapport_analyse (
    id UUID PRIMARY KEY,
    profil_id UUID REFERENCES profil_social(id) ON DELETE CASCADE,
    score_freq FLOAT,
    score_sem FLOAT,
    score_global FLOAT,
    label VARCHAR(10) CHECK (label IN ('BOT', 'SUSPECT', 'HUMAIN')),
    date_analyse TIMESTAMP DEFAULT NOW()
);
