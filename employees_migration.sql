-- ============================================================
-- STCRM v7.4 - Migration Module Employés
-- Coller dans Adminer > stcrm2 > Commande SQL
-- ============================================================
USE stcrm2;

-- TABLE: employees
CREATE TABLE IF NOT EXISTS employees (
  id                INT AUTO_INCREMENT PRIMARY KEY,
  user_id           INT NULL,
  matricule         VARCHAR(50) NULL,
  nom               VARCHAR(100) NOT NULL,
  prenom            VARCHAR(100) NOT NULL,
  date_naissance    DATE NULL,
  cin               VARCHAR(50) NULL,
  cin_expiry        DATE NULL,
  photo_path        VARCHAR(500) NULL,
  poste             VARCHAR(150) NULL,
  departement       VARCHAR(100) NULL,
  date_embauche     DATE NULL,
  type_contrat      ENUM('cdi','cdd','stage','freelance','autre') DEFAULT 'cdi',
  statut            ENUM('actif','inactif','conge','suspendu') DEFAULT 'actif',
  telephone         VARCHAR(30) NULL,
  email             VARCHAR(150) NULL,
  adresse           TEXT NULL,
  contact_urgence   VARCHAR(200) NULL,
  tel_urgence       VARCHAR(30) NULL,
  notes             TEXT NULL,
  created_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at        DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- TABLE: employee_salaries
CREATE TABLE IF NOT EXISTS employee_salaries (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  employee_id   INT NOT NULL,
  montant_base  DECIMAL(10,3) NOT NULL,
  bonus         DECIMAL(10,3) DEFAULT 0,
  deductions    DECIMAL(10,3) DEFAULT 0,
  net           DECIMAL(10,3) GENERATED ALWAYS AS (montant_base + bonus - deductions) STORED,
  mois          DATE NOT NULL COMMENT 'Premier jour du mois concerné',
  notes         TEXT NULL,
  created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
);

-- TABLE: employee_documents
CREATE TABLE IF NOT EXISTS employee_documents (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  employee_id   INT NOT NULL,
  type          ENUM('cin','permis','contrat','certificat','diplome','assurance','autre') DEFAULT 'autre',
  nom           VARCHAR(200) NOT NULL,
  fichier_path  VARCHAR(500) NOT NULL,
  fichier_nom   VARCHAR(200) NOT NULL,
  date_expiry   DATE NULL,
  notes         TEXT NULL,
  created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
);

-- TABLE: resources (véhicules, équipements)
CREATE TABLE IF NOT EXISTS resources (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  type            ENUM('vehicule','equipement','autre') NOT NULL DEFAULT 'equipement',
  nom             VARCHAR(200) NOT NULL,
  description     TEXT NULL,
  numero_serie    VARCHAR(100) NULL,
  immatriculation VARCHAR(50)  NULL,
  marque          VARCHAR(100) NULL,
  modele          VARCHAR(100) NULL,
  annee           INT          NULL,
  statut          ENUM('disponible','assigne','maintenance','hors_service') DEFAULT 'disponible',
  notes           TEXT NULL,
  created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- TABLE: resource_assignments
CREATE TABLE IF NOT EXISTS resource_assignments (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  resource_id   INT NOT NULL,
  employee_id   INT NOT NULL,
  date_debut    DATE NOT NULL,
  date_fin      DATE NULL,
  notes         TEXT NULL,
  created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (resource_id)  REFERENCES resources(id)  ON DELETE CASCADE,
  FOREIGN KEY (employee_id)  REFERENCES employees(id)  ON DELETE CASCADE
);

SELECT 'Migration Employés OK — 4 tables créées' AS status;
