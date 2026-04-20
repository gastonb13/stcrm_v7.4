USE stcrm2;

-- Permissions + is_commercial sur users
ALTER TABLE users
  ADD COLUMN IF NOT EXISTS permissions JSON DEFAULT NULL,
  ADD COLUMN IF NOT EXISTS is_commercial TINYINT(1) DEFAULT 0,
  ADD COLUMN IF NOT EXISTS updated_at DATETIME DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP;

-- Mettre les permissions à TRUE pour les admins existants
UPDATE users SET permissions = JSON_OBJECT(
  'clients',      true, 'inventaire', true, 'factures',     true,
  'paiements',    true, 'tickets',    true, 'documents',    true,
  'transactions', true, 'finance',    true, 'employes',     true,
  'ressources',   true
) WHERE is_admin = 1 AND (permissions IS NULL OR JSON_LENGTH(permissions) = 0);

-- Produits: serialisation
ALTER TABLE produits
  ADD COLUMN IF NOT EXISTS is_serialise TINYINT(1) DEFAULT 0,
  ADD COLUMN IF NOT EXISTS type_serie   ENUM('kit','sn') DEFAULT 'sn';

-- Finance operations: liens (idempotent)
ALTER TABLE finance_operations
  ADD COLUMN IF NOT EXISTS source_type  VARCHAR(50)  NULL,
  ADD COLUMN IF NOT EXISTS source_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS invoice_id   INT          NULL,
  ADD COLUMN IF NOT EXISTS payment_id   INT          NULL,
  ADD COLUMN IF NOT EXISTS salary_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS employee_id  INT          NULL,
  ADD COLUMN IF NOT EXISTS client_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS client_nom   VARCHAR(200) NULL;

-- Index finance
CREATE INDEX IF NOT EXISTS idx_fo_payment  ON finance_operations(payment_id);
CREATE INDEX IF NOT EXISTS idx_fo_salary   ON finance_operations(salary_id);
CREATE INDEX IF NOT EXISTS idx_fo_date     ON finance_operations(date_op);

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

SELECT 'Mega Update Migration OK' AS status;
