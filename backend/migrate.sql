
-- produits: nouvelles colonnes
ALTER TABLE produits ADD COLUMN IF NOT EXISTS code_barres VARCHAR(100) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS prix_achat FLOAT DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS prix_vente FLOAT DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS unite VARCHAR(50) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS emplacement VARCHAR(200) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS fournisseur VARCHAR(200) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS stock_minimum INT DEFAULT 0;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS actif TINYINT(1) DEFAULT 1;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS updated_at DATETIME DEFAULT NULL;

-- series: nouvelles colonnes
ALTER TABLE series ADD COLUMN IF NOT EXISTS commercial_id INT DEFAULT NULL;
ALTER TABLE series ADD COLUMN IF NOT EXISTS pos_client_id INT DEFAULT NULL;

-- users: nouvelle colonne
ALTER TABLE users ADD COLUMN IF NOT EXISTS is_commercial TINYINT(1) DEFAULT 0;

-- Créer table transferts si elle n'existe pas
CREATE TABLE IF NOT EXISTS transferts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    numero VARCHAR(50) UNIQUE NOT NULL,
    direction ENUM('entrepot_to_commercial','commercial_to_pos') NOT NULL,
    produit_id INT NOT NULL,
    lot_id INT DEFAULT NULL,
    depot_id INT DEFAULT NULL,
    from_user_id INT DEFAULT NULL,
    to_user_id INT DEFAULT NULL,
    to_client_id INT DEFAULT NULL,
    quantite INT NOT NULL,
    series_ids TEXT DEFAULT NULL,
    date_transfert DATE NOT NULL,
    notes TEXT DEFAULT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (produit_id) REFERENCES produits(id),
    FOREIGN KEY (from_user_id) REFERENCES users(id),
    FOREIGN KEY (to_user_id) REFERENCES users(id),
    FOREIGN KEY (to_client_id) REFERENCES clients(id)
);

-- Créer table depots si elle n'existe pas
CREATE TABLE IF NOT EXISTS depots (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nom VARCHAR(200) NOT NULL,
    adresse TEXT DEFAULT NULL,
    responsable VARCHAR(200) DEFAULT NULL,
    actif TINYINT(1) DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Lier lots aux depots
ALTER TABLE lots ADD COLUMN IF NOT EXISTS depot_id INT DEFAULT NULL;
ALTER TABLE series ADD COLUMN IF NOT EXISTS depot_id INT DEFAULT NULL;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS depot_id INT DEFAULT NULL;

-- Insérer dépôt principal si vide
INSERT IGNORE INTO depots (id, nom, adresse, responsable) VALUES (1, 'Entrepot Principal', 'Siege social', 'Admin');
