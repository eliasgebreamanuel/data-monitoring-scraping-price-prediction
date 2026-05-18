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
    location TEXT DEFAULT 'ITALY',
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
    source TEXT NOT NULL DEFAULT 'WEBSITE' CHECK (source IN ('WEBSITE', 'PDF')),
    location TEXT DEFAULT 'ITALY',
    category TEXT,
    finish TEXT,
    composition TEXT,
    unit_of_measure TEXT,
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

CREATE TABLE IF NOT EXISTS "Report" (
    report_uuid UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL,
    qa VARCHAR[] NOT NULL,
    qto VARCHAR[],
    boq VARCHAR[],
    bom VARCHAR[] NOT NULL,
    consolidation_report VARCHAR[],
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

DO $$
BEGIN
    IF to_regclass('public.projects') IS NOT NULL THEN
        BEGIN
            ALTER TABLE "Report"
                ADD CONSTRAINT fk_reports_project_id
                FOREIGN KEY (project_id) REFERENCES projects (project_uuid);
        EXCEPTION
            WHEN duplicate_object THEN
                NULL;
        END;
    END IF;
END;
$$;

CREATE INDEX IF NOT EXISTS idx_supplier_material_supplier_uuid
    ON supplier_material (supplier_uuid);
CREATE INDEX IF NOT EXISTS idx_supplier_material_material_uuid
    ON supplier_material (material_uuid);

-- Triggers for updated_at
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

DROP TRIGGER IF EXISTS trg_reports_updated_at ON "Report";
CREATE TRIGGER trg_reports_updated_at
    BEFORE UPDATE ON "Report"
    FOR EACH ROW
    EXECUTE PROCEDURE ils_set_updated_at();

COMMIT;