-- ====================================================================
-- LIVE PRODUCTION & QUALITY MANAGEMENT SYSTEM
-- Migration: 005_add_composite_production_index.sql
-- Description: Composite index on production_records to accelerate
--              shift multi-motor duplicate checks and query lookups.
-- ====================================================================

BEGIN;

CREATE INDEX IF NOT EXISTS idx_prod_dup_check 
ON production_records(machine_id, date, shift_id, motor_serial_number);

COMMIT;
