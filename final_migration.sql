USE stcrm2;

-- users: colonnes manquantes
ALTER TABLE users
  ADD COLUMN IF NOT EXISTS permissions  JSON          DEFAULT NULL,
  ADD COLUMN IF NOT EXISTS is_commercial TINYINT(1)  DEFAULT 0,
  ADD COLUMN IF NOT EXISTS updated_at   DATETIME     DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP;

-- Admin: permissions complètes
UPDATE users
SET permissions = JSON_OBJECT(
  'clients','true','inventaire','true','factures','true',
  'paiements','true','tickets','true','documents','true',
  'transactions','true','finance','true','employes','true',
  'ressources','true','ventes','true'
)
WHERE is_admin = 1;

-- Produits: sérialisation
ALTER TABLE produits
  ADD COLUMN IF NOT EXISTS is_serialise TINYINT(1) DEFAULT 0,
  ADD COLUMN IF NOT EXISTS type_serie   ENUM('kit','sn') DEFAULT 'sn';

-- Finance operations: liens
ALTER TABLE finance_operations
  ADD COLUMN IF NOT EXISTS source_type  VARCHAR(50)  NULL,
  ADD COLUMN IF NOT EXISTS source_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS invoice_id   INT          NULL,
  ADD COLUMN IF NOT EXISTS payment_id   INT          NULL,
  ADD COLUMN IF NOT EXISTS salary_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS employee_id  INT          NULL,
  ADD COLUMN IF NOT EXISTS client_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS client_nom   VARCHAR(200) NULL;

-- Fiches de paie
CREATE TABLE IF NOT EXISTS fiche_paie_files (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  salary_id   INT NOT NULL,
  employee_id INT NOT NULL,
  mois        DATE NOT NULL,
  file_path   VARCHAR(500) NOT NULL,
  genere_auto TINYINT(1) DEFAULT 0,
  created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (salary_id)   REFERENCES employee_salaries(id) ON DELETE CASCADE,
  FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
  UNIQUE KEY uq_salary_file (salary_id)
);

-- Settings: colonnes PDF layout
ALTER TABLE company_settings
  ADD COLUMN IF NOT EXISTS pdf_facture_couleur VARCHAR(20) DEFAULT '#2563eb',
  ADD COLUMN IF NOT EXISTS pdf_facture_logo    TINYINT(1)  DEFAULT 1,
  ADD COLUMN IF NOT EXISTS pdf_facture_footer  TEXT        DEFAULT NULL,
  ADD COLUMN IF NOT EXISTS pdf_bl_couleur      VARCHAR(20) DEFAULT '#7c3aed',
  ADD COLUMN IF NOT EXISTS pdf_bl_show_prix    TINYINT(1)  DEFAULT 0,
  ADD COLUMN IF NOT EXISTS pdf_paie_couleur    VARCHAR(20) DEFAULT '#1d4ed8';

-- Module Ventes
CREATE TABLE IF NOT EXISTS ventes (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  numero        VARCHAR(50) NOT NULL UNIQUE,
  client_id     INT NULL,
  user_id       INT NOT NULL,
  mode_paiement ENUM('especes','cheque','virement','carte','mixte') DEFAULT 'especes',
  montant_especes   DECIMAL(12,3) DEFAULT 0,
  montant_carte     DECIMAL(12,3) DEFAULT 0,
  montant_cheque    DECIMAL(12,3) DEFAULT 0,
  sous_total    DECIMAL(12,3) NOT NULL DEFAULT 0,
  remise        DECIMAL(12,3) DEFAULT 0,
  tva_taux      DECIMAL(5,2)  DEFAULT 19,
  tva           DECIMAL(12,3) DEFAULT 0,
  total_ttc     DECIMAL(12,3) NOT NULL DEFAULT 0,
  notes         TEXT NULL,
  statut        ENUM('ouverte','validee','annulee') DEFAULT 'ouverte',
  invoice_id    INT NULL,
  created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (client_id)  REFERENCES clients(id) ON DELETE SET NULL,
  FOREIGN KEY (user_id)    REFERENCES users(id),
  FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS vente_lignes (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  vente_id      INT NOT NULL,
  produit_id    INT NULL,
  designation   VARCHAR(200) NOT NULL,
  quantite      DECIMAL(10,3) NOT NULL DEFAULT 1,
  prix_unitaire DECIMAL(12,3) NOT NULL,
  remise_ligne  DECIMAL(12,3) DEFAULT 0,
  total         DECIMAL(12,3) NOT NULL,
  FOREIGN KEY (vente_id)   REFERENCES ventes(id) ON DELETE CASCADE,
  FOREIGN KEY (produit_id) REFERENCES produits(id) ON DELETE SET NULL
);

SELECT 'Final migration OK' AS status;
