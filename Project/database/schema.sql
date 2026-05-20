-- Wave 1: suppliers, materials, and many-to-many link (PostgreSQL 16+).
-- UUID defaults use gen_random_uuid() (built-in since PostgreSQL 13).

BEGIN;

CREATE OR REPLACE FUNCTION ils_set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at := now();
    RETURN NEW;
END;
$$;

CREATE TABLE IF NOT EXISTS suppliers (
    supplier_uuid UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    description TEXT,
    location TEXT,
    website TEXT,
    type TEXT,
    scraper_config_uuid UUID,
    last_sync_timestamp TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS materials (
    material_uuid UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sku TEXT,
    name TEXT NOT NULL,
    description TEXT,
    dimension TEXT,
    unit_price NUMERIC(14, 4),
    material_image TEXT,
    material_url TEXT,
    category TEXT,
    finish TEXT,
    composition TEXT,
    unit_of_measure TEXT,
    last_scraped_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS supplier_material (
    supplier_material_uuid UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    supplier_uuid UUID NOT NULL REFERENCES suppliers (supplier_uuid) ON DELETE CASCADE,
    material_uuid UUID NOT NULL REFERENCES materials (material_uuid) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT supplier_material_supplier_material_unique UNIQUE (supplier_uuid, material_uuid)
);


CREATE TABLE IF NOT EXISTS users (
    user_uuid UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    first_name VARCHAR,
    middle_name VARCHAR,
    last_name VARCHAR,
    email VARCHAR,
    verification_code INT4,
    verification_code_expiry_time TIMESTAMPTZ,
    token VARCHAR,
    clerk_user_id VARCHAR,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

DROP TRIGGER IF EXISTS trg_users_updated_at ON users;
CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE PROCEDURE ils_set_updated_at();

CREATE TABLE IF NOT EXISTS projects (
    project_uuid UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    project_name TEXT NOT NULL,
    address TEXT NOT NULL,
    project_type TEXT NOT NULL,
    scope_of_work TEXT NOT NULL,

    hard_costs NUMERIC(14, 2) NOT NULL,
    soft_costs NUMERIC(14, 2) NOT NULL,

    permit_numbers TEXT[] NOT NULL,

    contract_type TEXT NOT NULL,
    start_date DATE NOT NULL,

    milestones_title TEXT NOT NULL,
    milestone_description TEXT NOT NULL,
    milestone_start_date DATE NOT NULL,
    milestone_end_date DATE NOT NULL,

    completion_date DATE NOT NULL,
    final_occupancy_date DATE NOT NULL,

    owner_uuid UUID NOT NULL REFERENCES users(user_uuid) ON DELETE CASCADE,

    currency TEXT NOT NULL,
    project_status TEXT NOT NULL,
    bim_model TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_projects_owner_uuid
    ON projects (owner_uuid);

DROP TRIGGER IF EXISTS trg_projects_updated_at ON projects;
CREATE TRIGGER trg_projects_updated_at
    BEFORE UPDATE ON projects
    FOR EACH ROW
    EXECUTE PROCEDURE ils_set_updated_at();

CREATE INDEX IF NOT EXISTS idx_supplier_material_supplier_uuid
    ON supplier_material (supplier_uuid);
CREATE INDEX IF NOT EXISTS idx_supplier_material_material_uuid
    ON supplier_material (material_uuid);

DROP TRIGGER IF EXISTS trg_suppliers_updated_at ON suppliers;
CREATE TRIGGER trg_suppliers_updated_at
    BEFORE UPDATE ON suppliers
    FOR EACH ROW
    EXECUTE PROCEDURE ils_set_updated_at();

DROP TRIGGER IF EXISTS trg_materials_updated_at ON materials;
CREATE TRIGGER trg_materials_updated_at
    BEFORE UPDATE ON materials
    FOR EACH ROW
    EXECUTE PROCEDURE ils_set_updated_at();

DROP TRIGGER IF EXISTS trg_supplier_material_updated_at ON supplier_material;
CREATE TRIGGER trg_supplier_material_updated_at
    BEFORE UPDATE ON supplier_material
    FOR EACH ROW
    EXECUTE PROCEDURE ils_set_updated_at();

COMMIT;
