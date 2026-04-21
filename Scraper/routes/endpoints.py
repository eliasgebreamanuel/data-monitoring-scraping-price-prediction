import logging
import pandas as pd
import re
import io
import time
from fastapi import APIRouter, UploadFile, File, HTTPException
from db.connection import get_connection
from uuid import UUID
from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime

router = APIRouter(prefix="/scraper", tags=["Scraper"])
logger = logging.getLogger(__name__)

# --- Helper Functions for Data Cleaning ---

def extract_unit(dimension_text):
    if pd.isna(dimension_text) or not isinstance(dimension_text, str):
        return ""
    pattern = r'\b(cm|mm|m|inch|in|ft|feet)(?:\.|\b)'
    match = re.search(pattern, dimension_text, re.IGNORECASE)
    return match.group(1).lower() if match else ""

def clean_price(price_raw):
    if pd.isna(price_raw) or price_raw is None:
        return None
    text = str(price_raw).strip().lower()
    if text in ['nan', 'none', '']:
        return None
    cleaned = text.replace('€', '').replace('$', '').replace(',', '').strip()
    try:
        return float(cleaned)
    except ValueError:
        return None

# --- Pydantic Models for Suppliers ---

class SupplierBase(BaseModel):
    name: str = Field(..., example="Tomassini Furniture")
    description: Optional[str] = None
    location: Optional[str] = None
    website: Optional[str] = None
    type: Optional[str] = Field(None, description="Manufacturer, Retailer, etc.")

class SupplierCreate(SupplierBase):
    pass

class SupplierUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    website: Optional[str] = None
    type: Optional[str] = None

class SupplierResponse(SupplierBase):
    supplier_uuid: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# --- API Endpoints ---

@router.post("/import-materials")
async def import_materials_from_csv(file: UploadFile = File(...)):
    """Accepts a CSV file, cleans the data, and imports records."""
    route_path = "/scraper/import-materials"
    logger.info("Route %s: Starting file import for: %s", route_path, file.filename)
    start_time = time.time()

    if not file.filename.endswith('.csv'):
        logger.warning("Route %s: Rejected file with invalid extension: %s", route_path, file.filename)
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload a CSV.")

    try:
        contents = await file.read()
        df = pd.read_csv(io.BytesIO(contents))
        df = df.replace({pd.NA: None})
        total_rows = len(df)
        
        logger.info("Route %s: CSV parsed. Total rows detected: %d", route_path, total_rows)

        with get_connection() as conn:
            with conn.cursor() as cur:
                insert_query = """
                INSERT INTO materials (
                    sku, name, description, dimension, unit_price, 
                    material_image, material_url, category, sub_category, 
                    location, unit_of_measurement
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                inserted_count = 0
                for _, row in df.iterrows():
                    price = clean_price(row.get('unit_price'))
                    unit = extract_unit(str(row.get('dimension', '')))
                    img_url = row.get('material_image') or row.get('material_images')

                    cur.execute(insert_query, (
                        row.get('sku'), row.get('name'), row.get('description'),
                        row.get('dimension'), price, img_url, row.get('material_url'),
                        row.get('category'), row.get('sub_category'), row.get('location'),
                        row.get('unit_of_measurement') if row.get('unit_of_measurement') else unit
                    ))
                    inserted_count += 1

                conn.commit()
        
        duration = round(time.time() - start_time, 2)
        logger.info("Route %s: Import successful. %d rows inserted in %s seconds.", route_path, inserted_count, duration)
        return {"status": "success", "rows_inserted": inserted_count}

    except Exception as exc:
        logger.exception("Route %s: Unexpected error during CSV import", route_path)
        raise HTTPException(status_code=500, detail="Database import failed.")

@router.post("/suppliers", response_model=SupplierResponse, status_code=201)
async def create_supplier(supplier: SupplierCreate):
    """Register a new supplier."""
    route_path = "/scraper/suppliers (POST)"
    logger.info("Route %s: Registering new supplier: %s", route_path, supplier.name)
    
    query = """
    INSERT INTO suppliers (name, description, location, website, type)
    VALUES (%s, %s, %s, %s, %s)
    RETURNING supplier_uuid, name, description, location, website, type, created_at, updated_at;
    """
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (supplier.name, supplier.description, supplier.location, supplier.website, supplier.type))
                row = cur.fetchone()
                conn.commit()
                logger.info("Route %s: Successfully created supplier with UUID: %s", route_path, row['supplier_uuid'])
                return row
    except Exception as exc:
        logger.exception("Route %s: Database error while creating supplier", route_path)
        raise HTTPException(status_code=500, detail="Could not create supplier")

@router.get("/suppliers", response_model=List[SupplierResponse])
async def list_suppliers(limit: int = 20, offset: int = 0):
    """Retrieve a list of all suppliers with pagination."""
    route_path = "/scraper/suppliers (GET LIST)"
    logger.info("Route %s: Fetching suppliers (limit=%d, offset=%d)", route_path, limit, offset)
    
    query = "SELECT * FROM suppliers ORDER BY name ASC LIMIT %s OFFSET %s"
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (limit, offset))
                rows = cur.fetchall()
                logger.info("Route %s: Returned %d suppliers", route_path, len(rows))
                return rows
    except Exception as exc:
        logger.exception("Route %s: Database error while listing suppliers", route_path)
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/suppliers/{supplier_uuid}", response_model=SupplierResponse)
async def get_supplier_details(supplier_uuid: UUID):
    """Get detailed information about a specific supplier."""
    route_path = f"/scraper/suppliers/{supplier_uuid} (GET)"
    logger.info("Route %s: Fetching details", route_path)
    
    query = "SELECT * FROM suppliers WHERE supplier_uuid = %s"
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (str(supplier_uuid),))
                row = cur.fetchone()
                if not row:
                    logger.warning("Route %s: Supplier not found in database", route_path)
                    raise HTTPException(status_code=404, detail="Supplier not found")
                return row
    except HTTPException: raise
    except Exception as exc:
        logger.exception("Route %s: Database error fetching details", route_path)
        raise HTTPException(status_code=500, detail="Internal server error")

@router.put("/suppliers/{supplier_uuid}", response_model=SupplierResponse)
async def update_supplier(supplier_uuid: UUID, update_data: SupplierUpdate):
    """Update details of an existing supplier."""
    route_path = f"/scraper/suppliers/{supplier_uuid} (PUT)"
    fields = update_data.model_dump(exclude_unset=True)
    
    if not fields:
        logger.warning("Route %s: Update called with no fields provided", route_path)
        raise HTTPException(status_code=400, detail="No fields provided for update")

    logger.info("Route %s: Updating fields: %s", route_path, list(fields.keys()))
    
    set_clause = ", ".join([f"{k} = %s" for k in fields.keys()])
    values = list(fields.values())
    values.append(str(supplier_uuid))
    query = f"UPDATE suppliers SET {set_clause} WHERE supplier_uuid = %s RETURNING *;"

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, values)
                row = cur.fetchone()
                if not row:
                    logger.warning("Route %s: Update failed, supplier not found", route_path)
                    raise HTTPException(status_code=404, detail="Supplier not found")
                conn.commit()
                logger.info("Route %s: Successfully updated supplier", route_path)
                return row
    except HTTPException: raise
    except Exception as exc:
        logger.exception("Route %s: Database error during update", route_path)
        raise HTTPException(status_code=500, detail="Internal server error")

@router.delete("/suppliers/{supplier_uuid}")
async def delete_supplier(supplier_uuid: UUID):
    """Remove a supplier from the database."""
    route_path = f"/scraper/suppliers/{supplier_uuid} (DELETE)"
    logger.info("Route %s: Attempting deletion", route_path)
    
    query = "DELETE FROM suppliers WHERE supplier_uuid = %s"
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (str(supplier_uuid),))
                if cur.rowcount == 0:
                    logger.warning("Route %s: Delete failed, supplier not found", route_path)
                    raise HTTPException(status_code=404, detail="Supplier not found")
                conn.commit()
                logger.info("Route %s: Successfully deleted supplier", route_path)
                return {"status": "success", "message": "Supplier deleted"}
    except HTTPException: raise
    except Exception as exc:
        logger.exception("Route %s: Database error during deletion", route_path)
        raise HTTPException(status_code=500, detail="Internal server error")
