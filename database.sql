CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL,
    prenom TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    telephone TEXT,
    mot_de_passe TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('admin', 'user')),
    date_inscription DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS fields (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL,
    adresse TEXT NOT NULL,
    quartier TEXT NOT NULL,
    description TEXT,
    capacite INTEGER DEFAULT 10,
    prix_heure REAL NOT NULL,
    surface TEXT DEFAULT 'Gazon synthétique',
    eclairage INTEGER DEFAULT 1,
    vestiaires INTEGER DEFAULT 1,
    image_url TEXT DEFAULT 'default_field.jpg',
    disponible INTEGER DEFAULT 1,
    date_ajout DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    field_id INTEGER NOT NULL,
    date_reservation DATE NOT NULL,
    heure_debut TEXT NOT NULL,
    heure_fin TEXT NOT NULL,
    duree_heures REAL DEFAULT 1,
    montant_total REAL NOT NULL,
    statut TEXT DEFAULT 'confirmee' CHECK(statut IN ('confirmee', 'annulee', 'en_attente')),
    notes TEXT,
    date_creation DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (field_id) REFERENCES fields(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    montant REAL NOT NULL,
    methode_paiement TEXT NOT NULL CHECK(methode_paiement IN ('Dmoney', 'Waafi', 'CAC')),
    reference_transaction TEXT,
    statut TEXT DEFAULT 'success' CHECK(statut IN ('success', 'failed', 'pending')),
    date_paiement DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

INSERT OR IGNORE INTO users (nom, prenom, email, telephone, mot_de_passe, role)
VALUES ('Admin', 'GoalDji', 'admin@goaldji.dj', '+253 77 00 00 00',
        'scrypt:32768:8:1$placeholder$hashedpassword', 'admin');

INSERT OR IGNORE INTO fields (nom, adresse, quartier, description, capacite, prix_heure, surface, eclairage, vestiaires) VALUES
('Terrain Haramous', 'Avenue de la République, Haramous', 'Haramous', 'Terrain moderne avec gazon synthétique FIFA Quality Pro, vestiaires climatisés et parking gratuit.', 10, 5000, 'Gazon synthétique FIFA', 1, 1),
('Terrain Balbala Stars', 'Route de Balbala, Quartier 4', 'Balbala', 'Grand terrain en plein air idéal pour les tournois. Éclairage LED haute performance pour les matchs nocturnes.', 10, 3500, 'Gazon synthétique', 1, 1),
('Stade Annexe Municipal', 'Boulevard de Gaulle, Centre-ville', 'Centre-ville', 'Terrain officiel en gazon naturel, homologué pour les compétitions régionales. Tribunes couvertes.', 11, 8000, 'Gazon naturel', 0, 1),
('Terrain PK12', 'PK12, Route d''Arta', 'PK12', 'Terrain polyvalent en béton lissé, idéal pour le futsal et les entraînements intensifs.', 8, 2500, 'Béton lissé', 1, 0),
('Terrain Quartier 7', 'Rue des Acacias, Q7', 'Quartier 7', 'Espace sportif communautaire rénové avec vestiaires modernes. Parfait pour les académies jeunes.', 10, 4000, 'Gazon synthétique', 1, 1),
('Arena Djibouti Sport', 'Zone Industrielle, Port', 'Port', 'Complexe sportif premium avec terrain éclairé, cafétéria et salle de sport attenante.', 10, 10000, 'Gazon synthétique FIFA Pro', 1, 1);