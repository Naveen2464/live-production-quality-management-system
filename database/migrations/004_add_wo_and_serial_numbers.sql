-- ====================================================================
-- LIVE PRODUCTION & QUALITY MANAGEMENT SYSTEM
-- Migration: 004_add_wo_and_serial_numbers.sql
-- Description: Non-destructive addition of wo_number and 
--              motor_serial_number to production_records table.
-- ====================================================================

BEGIN;

-- 1. Add nullable wo_number to production_records
ALTER TABLE production_records 
ADD COLUMN IF NOT EXISTS wo_number VARCHAR(100);

-- 2. Add nullable motor_serial_number to production_records
ALTER TABLE production_records 
ADD COLUMN IF NOT EXISTS motor_serial_number VARCHAR(100);

-- 3. Create indexes for rapid search and Power BI filtering
CREATE INDEX IF NOT EXISTS idx_prod_wo_number ON production_records(wo_number);
CREATE INDEX IF NOT EXISTS idx_prod_motor_serial ON production_records(motor_serial_number);

COMMIT;
