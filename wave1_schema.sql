-- =============================================================================
-- REFERENCE ONLY — not the default migration applied by db.apply_schema.
--
-- Canonical schema for tooling and tests: db/schema.sql (hand-written DDL).
-- This file is a pg_dump snapshot (\restrict, SET *, verbose headers). Use only
-- if you explicitly set SCHEMA_SQL to this path; prefer db/schema.sql for reviews.
-- =============================================================================
--
-- PostgreSQL database dump
--

\restrict KapiYjKIcKKeSd0mOBnNA73hQ4ccLTbLx3Nlzk4tDHzPT7mmQYongrpC5SAmUj0

-- Dumped from database version 16.13 (Debian 16.13-1.pgdg13+1)
-- Dumped by pg_dump version 16.13 (Debian 16.13-1.pgdg13+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: ils_set_updated_at(); Type: FUNCTION; Schema: public; Owner: -
--

CREATE FUNCTION public.ils_set_updated_at() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    NEW.updated_at := now();
    RETURN NEW;
END;
$$;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: materials; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.materials (
    material_uuid uuid DEFAULT gen_random_uuid() NOT NULL,
    sku text,
    name text NOT NULL,
    description text,
    dimension text,
    unit_price numeric(14,4),
    material_image text,
    material_url text,
    category text,
    finish text,
    composition text,
    unit_of_measure text,
    last_scraped_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: supplier_material; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.supplier_material (
    supplier_material_uuid uuid DEFAULT gen_random_uuid() NOT NULL,
    supplier_uuid uuid NOT NULL,
    material_uuid uuid NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: suppliers; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.suppliers (
    supplier_uuid uuid DEFAULT gen_random_uuid() NOT NULL,
    name text NOT NULL,
    description text,
    location text,
    website text,
    type text,
    scraper_config_uuid uuid,
    last_sync_timestamp timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: materials materials_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.materials
    ADD CONSTRAINT materials_pkey PRIMARY KEY (material_uuid);


--
-- Name: supplier_material supplier_material_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.supplier_material
    ADD CONSTRAINT supplier_material_pkey PRIMARY KEY (supplier_material_uuid);


--
-- Name: supplier_material supplier_material_supplier_material_unique; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.supplier_material
    ADD CONSTRAINT supplier_material_supplier_material_unique UNIQUE (supplier_uuid, material_uuid);


--
-- Name: suppliers suppliers_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.suppliers
    ADD CONSTRAINT suppliers_pkey PRIMARY KEY (supplier_uuid);


--
-- Name: idx_supplier_material_material_uuid; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_supplier_material_material_uuid ON public.supplier_material USING btree (material_uuid);


--
-- Name: idx_supplier_material_supplier_uuid; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_supplier_material_supplier_uuid ON public.supplier_material USING btree (supplier_uuid);


--
-- Name: materials trg_materials_updated_at; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER trg_materials_updated_at BEFORE UPDATE ON public.materials FOR EACH ROW EXECUTE FUNCTION public.ils_set_updated_at();


--
-- Name: supplier_material trg_supplier_material_updated_at; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER trg_supplier_material_updated_at BEFORE UPDATE ON public.supplier_material FOR EACH ROW EXECUTE FUNCTION public.ils_set_updated_at();


--
-- Name: suppliers trg_suppliers_updated_at; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER trg_suppliers_updated_at BEFORE UPDATE ON public.suppliers FOR EACH ROW EXECUTE FUNCTION public.ils_set_updated_at();


--
-- Name: supplier_material supplier_material_material_uuid_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.supplier_material
    ADD CONSTRAINT supplier_material_material_uuid_fkey FOREIGN KEY (material_uuid) REFERENCES public.materials(material_uuid) ON DELETE CASCADE;


--
-- Name: supplier_material supplier_material_supplier_uuid_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.supplier_material
    ADD CONSTRAINT supplier_material_supplier_uuid_fkey FOREIGN KEY (supplier_uuid) REFERENCES public.suppliers(supplier_uuid) ON DELETE CASCADE;


--
-- PostgreSQL database dump complete
--

\unrestrict KapiYjKIcKKeSd0mOBnNA73hQ4ccLTbLx3Nlzk4tDHzPT7mmQYongrpC5SAmUj0

