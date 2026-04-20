
-- Fix series sans depot_id: les lier au depot 1 (entrepot principal)
UPDATE series SET depot_id = 1 WHERE depot_id IS NULL;

-- Fix lots sans depot_id
UPDATE lots SET depot_id = 1 WHERE depot_id IS NULL;

-- Assurer depot 1 existe
INSERT IGNORE INTO depots (id, nom, adresse, responsable, actif) 
VALUES (1, 'Entrepot Principal', 'Siege social', 'Admin', 1);

-- Table settings si pas encore creee
CREATE TABLE IF NOT EXISTS company_settings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    company_name VARCHAR(200) DEFAULT 'Mon Entreprise',
    company_address TEXT DEFAULT NULL,
    company_phone VARCHAR(50) DEFAULT NULL,
    company_email VARCHAR(100) DEFAULT NULL,
    company_website VARCHAR(100) DEFAULT NULL,
    company_logo_path VARCHAR(500) DEFAULT NULL,
    tax_number VARCHAR(100) DEFAULT NULL,
    rne VARCHAR(100) DEFAULT NULL,
    bank_name VARCHAR(100) DEFAULT NULL,
    bank_rib VARCHAR(100) DEFAULT NULL,
    bank_iban VARCHAR(100) DEFAULT NULL,
    invoice_footer TEXT DEFAULT NULL,
    invoice_prefix VARCHAR(20) DEFAULT 'FAC',
    devis_prefix VARCHAR(20) DEFAULT 'DEV',
    currency VARCHAR(10) DEFAULT 'TND',
    transfert_footer TEXT DEFAULT NULL,
    show_prices_on_bl TINYINT(1) DEFAULT 0,
    require_depot_on_lot TINYINT(1) DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

INSERT IGNORE INTO company_settings (id, company_name, currency) VALUES (1, 'Mon Entreprise', 'TND');

-- Ajouter colonnes manquantes si besoin
ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS transfert_footer TEXT DEFAULT NULL;
ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS show_prices_on_bl TINYINT(1) DEFAULT 0;
ALTER TABLE company_settings ADD COLUMN IF NOT EXISTS require_depot_on_lot TINYINT(1) DEFAULT 1;
