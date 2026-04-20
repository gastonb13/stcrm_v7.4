-- ============================================================
-- STCRM v7.4 - Migration SQL basée sur dump réel stcrm2.sql
-- Coller dans Adminer > stcrm2 > Commande SQL
-- ============================================================
USE stcrm2;

-- company_settings: ajouter colonnes manquantes
ALTER TABLE company_settings
  ADD COLUMN IF NOT EXISTS transfert_footer TEXT DEFAULT NULL,
  ADD COLUMN IF NOT EXISTS show_prices_on_bl TINYINT(1) DEFAULT 0,
  ADD COLUMN IF NOT EXISTS require_depot_on_lot TINYINT(1) DEFAULT 1;

-- depot 1 était actif=NULL dans le dump
UPDATE depots SET actif = 1 WHERE actif IS NULL;

-- S'assurer que la ligne settings existe
INSERT IGNORE INTO company_settings (id, company_name, currency)
VALUES (1, 'Mon Entreprise', 'TND');

SELECT 'Migration OK - 3 colonnes ajoutées à company_settings' AS status;
