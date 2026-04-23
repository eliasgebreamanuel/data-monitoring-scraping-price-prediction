import logging
import pandas as pd
import re
import io
import time
from fastapi import APIRouter, UploadFile, File, HTTPException
from db.connection import get_connection
from uuid import UUID
from typing import List, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime

import subprocess
import os
from pathlib import Path
from fastapi.responses import FileResponse
from enum import Enum
import sys


router = APIRouter(prefix="/scraper", tags=["Scraper"])
logger = logging.getLogger(__name__)




# --- Helper Functions for Data Cleaning ---

def extract_unit(dimension_text: Any) -> str:
    """Extracts measurement units from a string with error handling and logging."""
    try:
        if pd.isna(dimension_text) or not isinstance(dimension_text, str):
            return ""
        
        pattern = r'\b(cm|mm|m|inch|in|ft|feet)(?:\.|\b)'
        match = re.search(pattern, dimension_text, re.IGNORECASE)
        
        if match:
            unit = match.group(1).lower()
            logger.debug("Extracted unit '%s' from dimension text: '%s'", unit, dimension_text)
            return unit
        
        return ""
    except Exception as e:
        logger.error("Unexpected error in extract_unit for value '%s': %s", dimension_text, e)
        return ""

def clean_price(price_raw: Any) -> Optional[float]:
    """Cleans and converts raw price strings to float with error handling and logging."""
    try:
        if pd.isna(price_raw) or price_raw is None:
            return None
        
        text = str(price_raw).strip().lower()
        if text in ['nan', 'none', '']:
            return None
        
        # Remove currency symbols and formatting
        cleaned = text.replace('€', '').replace('$', '').replace(',', '').strip()
        
        try:
            price_float = float(cleaned)
            return price_float
        except ValueError:
            logger.warning("Value conversion failed: Could not parse price '%s' as a number", price_raw)
            return None
            
    except Exception as e:
        logger.error("Unexpected error in clean_price for value '%s': %s", price_raw, e)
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




@router.post("/import-materials")
async def import_materials_from_csv(file: UploadFile = File(...)):
    """Accepts a CSV file, cleans the data, and imports records with explicit error handling."""
    route_path = "/scraper/import-materials"
    logger.info("Route %s: Starting file import for: %s", route_path, file.filename)
    start_time = time.time()

    # 1. Validate File Extension
    if not file.filename.endswith('.csv'):
        logger.warning("Route %s: Rejected file with invalid extension: %s", route_path, file.filename)
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload a CSV.")

    try:
        # 2. Try to Read CSV
        contents = await file.read()
        try:
            df = pd.read_csv(io.BytesIO(contents))
        except Exception as parse_err:
            logger.error("Route %s: Failed to parse CSV file. Error: %s", route_path, str(parse_err))
            raise HTTPException(status_code=400, detail=f"Invalid CSV format: {str(parse_err)}")

        df = df.replace({pd.NA: None})
        total_rows = len(df)
        logger.info("Route %s: CSV parsed. Total rows detected: %d", route_path, total_rows)

        inserted_count = 0
        
        # 3. Database Transaction
        with get_connection() as conn:
            with conn.cursor() as cur:
                insert_query = """
                INSERT INTO materials (
                    sku, name, description, dimension, unit_price, 
                    material_image, material_url, category, sub_category, 
                    location, unit_of_measurement
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                for index, row in df.iterrows():
                    # Get identifiers for logging
                    row_sku = row.get('sku', 'Unknown SKU')
                    row_name = row.get('name', 'Unknown Name')
                    
                    try:
                        price = clean_price(row.get('unit_price'))
                        unit = extract_unit(str(row.get('dimension', '')))
                        img_url = row.get('material_image') or row.get('material_images')

                        cur.execute(insert_query, (
                            row.get('sku'), row_name, row.get('description'),
                            row.get('dimension'), price, img_url, row.get('material_url'),
                            row.get('category'), row.get('sub_category'), row.get('location'),
                            row.get('unit_of_measurement') if row.get('unit_of_measurement') else unit
                        ))
                        inserted_count += 1
                        
                    except Exception as row_err:
                        # To log which row failed with detail information
                        logger.error(
                            "Route %s: Failed to process row %d (SKU: %s, Name: %s). Error: %s",
                            route_path, index + 2, row_sku, row_name, str(row_err)
                        )
                        raise row_err

                conn.commit()
        
        duration = round(time.time() - start_time, 2)
        logger.info("Route %s: Import successful. %d rows inserted in %s seconds.", route_path, inserted_count, duration)
        return {"status": "success", "rows_inserted": inserted_count}

    except HTTPException:
        # Re-raise FastAPIs own HTTP exceptions
        raise
    except Exception as exc:
        # EXPLICIT ERROR: Logs the full traceback and the specific error message
        logger.exception("Route %s: Import process aborted. Specific Reason: %s", route_path, str(exc))
        raise HTTPException(
            status_code=500, 
            detail=f"Database import failed. Explicit error: {str(exc)}"
        )



@router.post("/suppliers", response_model=SupplierResponse, status_code=201)
async def create_supplier(supplier: SupplierCreate):
    """Register a new supplier with explicit error handling."""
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
        # EXPLICIT ERROR: include str(exc) in logs and the response
        logger.exception("Route %s: Failed to create supplier. Reason: %s", route_path, str(exc))
        raise HTTPException(status_code=500, detail=f"Could not create supplier: {str(exc)}")

@router.get("/suppliers", response_model=List[SupplierResponse])
async def list_suppliers(limit: int = 20, offset: int = 0):
    """Retrieve a list of all suppliers with explicit error handling."""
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
        logger.exception("Route %s: Failed to list suppliers. Reason: %s", route_path, str(exc))
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")


@router.get("/suppliers/{supplier_uuid}", response_model=SupplierResponse)
async def get_supplier_details(supplier_uuid: UUID):
    """Get detailed information about a specific supplier with explicit error handling."""
    route_path = f"/scraper/suppliers/{supplier_uuid} (GET)"
    logger.info("Route %s: Fetching details", route_path)
    
    query = "SELECT * FROM suppliers WHERE supplier_uuid = %s"
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (str(supplier_uuid),))
                row = cur.fetchone()
                if not row:
                    logger.warning("Route %s: Supplier not found", route_path)
                    raise HTTPException(status_code=404, detail="Supplier not found")
                return row
    except HTTPException: raise
    except Exception as exc:
        logger.exception("Route %s: Failed to fetch supplier details. Reason: %s", route_path, str(exc))
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(exc)}")



@router.put("/suppliers/{supplier_uuid}", response_model=SupplierResponse)
async def update_supplier(supplier_uuid: UUID, update_data: SupplierUpdate):
    """Update details of an existing supplier with explicit error handling."""
    route_path = f"/scraper/suppliers/{supplier_uuid} (PUT)"
    fields = update_data.model_dump(exclude_unset=True)
    
    if not fields:
        raise HTTPException(status_code=400, detail="No fields provided for update")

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
                    raise HTTPException(status_code=404, detail="Supplier not found")
                conn.commit()
                logger.info("Route %s: Successfully updated supplier", route_path)
                return row
    except HTTPException: raise
    except Exception as exc:
        logger.exception("Route %s: Failed to update supplier. Reason: %s", route_path, str(exc))
        raise HTTPException(status_code=500, detail=f"Database update failed: {str(exc)}")


@router.delete("/suppliers/{supplier_uuid}")
async def delete_supplier(supplier_uuid: UUID):
    """Remove a supplier from the database with explicit error handling."""
    route_path = f"/scraper/suppliers/{supplier_uuid} (DELETE)"
    logger.info("Route %s: Attempting deletion", route_path)
    
    query = "DELETE FROM suppliers WHERE supplier_uuid = %s"
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (str(supplier_uuid),))
                if cur.rowcount == 0:
                    raise HTTPException(status_code=404, detail="Supplier not found")
                conn.commit()
                logger.info("Route %s: Successfully deleted supplier", route_path)
                return {"status": "success", "message": "Supplier deleted"}
    except HTTPException: raise
    except Exception as exc:
        logger.exception("Route %s: Failed to delete supplier. Reason: %s", route_path, str(exc))
        raise HTTPException(status_code=500, detail=f"Deletion failed: {str(exc)}")
    

class ScraperName(str, Enum):
    tomassini = "tomassini"
    natuzzi = "natuzzi"

@router.post("/run")
async def run_scraper_endpoint(supplier: ScraperName):
    """
    Triggers the scraper for the specified supplier and returns the resulting CSV file.
    Automatically handles FlareSolverr environment variables for Natuzzi.
    """
    route_path = f"/scraper/run?supplier={supplier}"
    logger.info("Route %s: Triggering scraping operation", route_path)
    
    # 1. Locate the Scraper directory
    current_file_path = Path(__file__).resolve()
    scraper_dir = None
    for p in [current_file_path.parent, current_file_path.parent.parent]:
        if (p / "run_bot.py").exists():
            scraper_dir = p
            break
            
    if not scraper_dir:
        raise HTTPException(status_code=500, detail="Could not locate the Scraper directory root.")

    output_dir = scraper_dir / "output"
    
    script_map = {
        ScraperName.tomassini: {
            "script": "run_bot.py",
            "output": output_dir / "tomassini_wardrobes.csv"
        },
        ScraperName.natuzzi: {
            "script": "run_natuzzi_bot.py",
            "output": output_dir / "natuzzi_editions.csv"
        }
    }

    target = script_map[supplier]
    script_path = scraper_dir / target["script"]
    csv_path = target["output"]

    # 2. Setup Environment Variables
    # We copy the existing environment and add the FlareSolverr URL if it's Natuzzi
    env_vars = os.environ.copy()
    if supplier == ScraperName.natuzzi:
        # This is the equivalent of $env:FLARESOLVERR_URL="..." in PowerShell
        env_vars["FLARESOLVERR_URL"] = "http://localhost:8191/v1"
        logger.info("Route %s: Injected FLARESOLVERR_URL for Natuzzi scraping", route_path)

    # 3. Execute the scraper
    try:
        logger.info("Starting subprocess in %s using %s", scraper_dir, sys.executable)
        
        result = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=str(scraper_dir), 
            env=env_vars,  # <--- This passes the environment variables to the script
            capture_output=True,
            text=True,
            check=True
        )
        
        logger.info("Subprocess finished successfully for %s", supplier)

    except subprocess.CalledProcessError as e:
        logger.error("Scraper script failed for %s with exit code %s", supplier, e.returncode)
        logger.error("Stderr: %s", e.stderr)
        raise HTTPException(
            status_code=500, 
            detail=f"Scraper failed. Error: {e.stderr}"
        )
    except Exception as exc:
        logger.exception("Unexpected error during scraping: %s", str(exc))
        raise HTTPException(status_code=500, detail=str(exc))

    # 4. Check and Return the File
    if not csv_path.exists():
        raise HTTPException(
            status_code=500, 
            detail=f"Scraper finished but CSV file was not found at {csv_path}"
        )

    return FileResponse(
        path=csv_path, 
        filename=csv_path.name, 
        media_type='text/csv'
    )