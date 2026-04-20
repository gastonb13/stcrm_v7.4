USE stcrm2;

-- Enrichir finance_operations avec les liens vers les autres modules
ALTER TABLE finance_operations
  ADD COLUMN IF NOT EXISTS source_type  VARCHAR(50)  NULL COMMENT 'invoice|payment|salary|manual',
  ADD COLUMN IF NOT EXISTS source_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS invoice_id   INT          NULL,
  ADD COLUMN IF NOT EXISTS payment_id   INT          NULL,
  ADD COLUMN IF NOT EXISTS salary_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS employee_id  INT          NULL,
  ADD COLUMN IF NOT EXISTS client_id    INT          NULL,
  ADD COLUMN IF NOT EXISTS client_nom   VARCHAR(200) NULL;

-- Index pour les lookups fréquents
CREATE INDEX IF NOT EXISTS idx_fo_source   ON finance_operations(source_type, source_id);
CREATE INDEX IF NOT EXISTS idx_fo_invoice  ON finance_operations(invoice_id);
CREATE INDEX IF NOT EXISTS idx_fo_payment  ON finance_operations(payment_id);
CREATE INDEX IF NOT EXISTS idx_fo_salary   ON finance_operations(salary_id);
CREATE INDEX IF NOT EXISTS idx_fo_date     ON finance_operations(date_op);

-- Table fiches de paie sauvegardées
CREATE TABLE IF NOT EXISTS fiche_paie_files (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  salary_id   INT NOT NULL,
  employee_id INT NOT NULL,
  mois        DATE NOT NULL,
  file_path   VARCHAR(500) NOT NULL,
  genere_auto TINYINT(1) DEFAULT 0 COMMENT '1=auto le 1er du mois, 0=manuel',
  created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (salary_id)   REFERENCES employee_salaries(id) ON DELETE CASCADE,
  FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
  UNIQUE KEY uq_salary_file (salary_id)
);

SELECT 'Finance v2 migration OK' AS status;
