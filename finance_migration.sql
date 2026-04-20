USE stcrm2;

CREATE TABLE IF NOT EXISTS finance_operations (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  type        ENUM('recette','depense') NOT NULL,
  categorie   VARCHAR(100) NOT NULL,
  montant     DECIMAL(12,3) NOT NULL,
  description TEXT NULL,
  date_op     DATE NOT NULL,
  reference   VARCHAR(100) NULL,
  user_id     INT NULL,
  notes       TEXT NULL,
  created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

SELECT 'Finance migration OK' AS status;
