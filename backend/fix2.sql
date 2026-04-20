
-- Fix transferts table: ajouter colonnes manquantes
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS direction VARCHAR(50) DEFAULT NULL;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS depot_id INT DEFAULT NULL;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS from_user_id INT DEFAULT NULL;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS to_user_id INT DEFAULT NULL;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS to_client_id INT DEFAULT NULL;
ALTER TABLE transferts ADD COLUMN IF NOT EXISTS series_ids TEXT DEFAULT NULL;

-- Fix company_settings: colonnes manquantes
ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS transfert_footer TEXT DEFAULT NULL;
ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS show_prices_on_bl TINYINT(1) DEFAULT 0;
ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS require_depot_on_lot TINYINT(1) DEFAULT 1;

-- Fix users: is_commercial
ALTER TABLE users ADD COLUMN IF NOT EXISTS is_commercial TINYINT(1) DEFAULT 0;

-- Fix series: depot_id
ALTER TABLE series ADD COLUMN IF NOT EXISTS depot_id INT DEFAULT NULL;
ALTER TABLE series ADD COLUMN IF NOT EXISTS commercial_id INT DEFAULT NULL;
ALTER TABLE series ADD COLUMN IF NOT EXISTS pos_client_id INT DEFAULT NULL;

-- Fix lots: depot_id
ALTER TABLE lots ADD COLUMN IF NOT EXISTS depot_id INT DEFAULT NULL;

-- Fix produits: colonnes manquantes
ALTER TABLE produits ADD COLUMN IF NOT EXISTS code_barres VARCHAR(100) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS prix_achat DECIMAL(10,2) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS prix_vente DECIMAL(10,2) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS unite VARCHAR(50) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS emplacement VARCHAR(200) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS fournisseur VARCHAR(200) DEFAULT NULL;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS stock_minimum INT DEFAULT 0;
ALTER TABLE produits ADD COLUMN IF NOT EXISTS actif TINYINT(1) DEFAULT 1;

-- Assurer depot 1 existe
INSERT IGNORE INTO depots (id, nom, adresse, responsable, actif)
VALUES (1, 'Entrepot Principal', 'Siege social', 'Admin', 1);

-- Rattacher series/lots existants au depot 1 si NULL
UPDATE series SET depot_id = 1 WHERE depot_id IS NULL;
UPDATE lots SET depot_id = 1 WHERE depot_id IS NULL;

-- Mettre a jour is_commercial pour users existants selon permissions
UPDATE users SET is_commercial = 1 WHERE is_commercial = 0 AND JSON_EXTRACT(permissions, '$.inventaire') = true AND is_admin = 0;

-- Inserer settings par defaut si pas existant
INSERT IGNORE INTO company_settings (id, company_name, currency) VALUES (1, 'Mon Entreprise', 'TND');
