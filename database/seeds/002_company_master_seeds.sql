-- ====================================================================
-- LIVE PRODUCTION & QUALITY MANAGEMENT SYSTEM
-- Seed Script: 002_company_master_seeds.sql
-- Description: Non-destructive, duplicate-resistant seeding of 
--              company frames, customers, shifts, operators, and supervisor.
-- ====================================================================

-- 1. SEED COMPANY FRAMES
INSERT INTO frames (frame_code, frame_name, description, is_active)
VALUES 
    ('1848E', 'Frame 1848E', 'Standard Industrial 1848E Motor Frame', TRUE),
    ('UL-16', 'Frame UL-16', 'Heavy Duty UL-16 Motor Frame', TRUE),
    ('L-12', 'Frame L-12', 'Compact L-12 Motor Frame', TRUE),
    ('LSA53.1 XL11', 'Frame LSA53.1 XL11', 'LSA53.1 Series XL11 Profile', TRUE),
    ('LSA55.3 ZL18', 'Frame LSA55.3 ZL18', 'LSA55.3 Series ZL18 Profile', TRUE)
ON CONFLICT (frame_code) DO NOTHING;

-- 2. SEED COMPANY CUSTOMERS
INSERT INTO customers (customer_code, customer_name, contact_person, email, phone, is_active)
VALUES
    ('CAT', 'Caterpillar Inc. (CAT)', 'Procurement Team', 'cat_orders@nidec.com', '+91-80-45678901', TRUE),
    ('MAXWATT', 'Maxwatt Power Generators', 'Engineering Head', 'maxwatt_quality@nidec.com', '+91-80-45678902', TRUE),
    ('STERLING', 'Sterling Generators Pvt Ltd', 'Operations Director', 'sterling_ops@nidec.com', '+91-80-45678903', TRUE)
ON CONFLICT (customer_code) DO NOTHING;

-- 3. SEED COMPANY SHIFTS (including General Shift GEN)
INSERT INTO shifts (shift_name, start_time, end_time, description, is_active)
VALUES
    ('A', '06:00', '14:00', 'Shift A - Morning', TRUE),
    ('B', '14:00', '22:00', 'Shift B - Afternoon/Evening', TRUE),
    ('C', '22:00', '06:00', 'Shift C - Night', TRUE),
    ('GEN', '08:30', '17:00', 'General Shift - Day Operations', TRUE)
ON CONFLICT (shift_name) DO NOTHING;

-- 4. SEED COMPANY SUPERVISOR & OPERATORS
-- Password hash for 'Nidec@2026' generated via native bcrypt
-- Role IDs: 2 = Supervisor, 5 = Operator
INSERT INTO users (username, full_name, email, hashed_password, role_id, is_active, is_ad_user, department)
VALUES
    ('sachin_bs', 'Sachin B S', 'sachin.bs@nidec.com', '$2b$12$e08g1qUq5Ld87p4H9vK5ceZ9w2NfN3I7H9y4jK4M3L1vO0wY4q9Ku', 2, TRUE, TRUE, 'Production Supervision'),
    ('pradeep', 'Pradeep', 'pradeep@nidec.com', '$2b$12$e08g1qUq5Ld87p4H9vK5ceZ9w2NfN3I7H9y4jK4M3L1vO0wY4q9Ku', 5, TRUE, TRUE, 'Test Bed Operations'),
    ('saikumar', 'Saikumar', 'saikumar@nidec.com', '$2b$12$e08g1qUq5Ld87p4H9vK5ceZ9w2NfN3I7H9y4jK4M3L1vO0wY4q9Ku', 5, TRUE, TRUE, 'Test Bed Operations'),
    ('manjunath', 'Manjunath', 'manjunath@nidec.com', '$2b$12$e08g1qUq5Ld87p4H9vK5ceZ9w2NfN3I7H9y4jK4M3L1vO0wY4q9Ku', 5, TRUE, TRUE, 'Test Bed Operations'),
    ('venkatesh', 'Venkatesh', 'venkatesh@nidec.com', '$2b$12$e08g1qUq5Ld87p4H9vK5ceZ9w2NfN3I7H9y4jK4M3L1vO0wY4q9Ku', 5, TRUE, TRUE, 'Test Bed Operations')
ON CONFLICT (username) DO NOTHING;
