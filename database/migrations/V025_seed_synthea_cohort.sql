-- =============================================================================
-- Migration: V025_seed_synthea_cohort.sql
-- Description: Automated Synthea cohort import (25 patients)
-- Engine: PostgreSQL 18
-- =============================================================================

BEGIN;

-- 1. Synthea Patient Auth Users
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', 'ananya.saxena.3cf9fe@example.org', '$2a$12$synthetic_synthea_hash', 'Ananya', 'Saxena', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('dc78fbee-2325-43e3-947f-bd9f5e203222', 'pooja.mehta.dc78fb@example.org', '$2a$12$synthetic_synthea_hash', 'Pooja', 'Mehta', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'diya.mehta.7746de@example.org', '$2a$12$synthetic_synthea_hash', 'Diya', 'Mehta', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('c6f49b9e-50da-4d74-a926-b5eb8dd3f720', 'tanvi.reddy.c6f49b@example.org', '$2a$12$synthetic_synthea_hash', 'Tanvi', 'Reddy', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('acb51b2d-bdb4-45ef-9491-cee62797a4b9', 'arjun.bose.acb51b@example.org', '$2a$12$synthetic_synthea_hash', 'Arjun', 'Bose', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('825730f4-a6b2-4ffd-8046-62655b7fae02', 'ananya.verma.825730@example.org', '$2a$12$synthetic_synthea_hash', 'Ananya', 'Verma', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('f7c10697-f927-4115-8502-6d80cc871840', 'ananya.kapoor.f7c106@example.org', '$2a$12$synthetic_synthea_hash', 'Ananya', 'Kapoor', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('3b5db988-4582-4982-958d-825c6b90327b', 'sanjay.chopra.3b5db9@example.org', '$2a$12$synthetic_synthea_hash', 'Sanjay', 'Chopra', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('55f55c34-c260-4d1b-925b-d2c0dd406e74', 'sanjay.kapoor.55f55c@example.org', '$2a$12$synthetic_synthea_hash', 'Sanjay', 'Kapoor', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('ab58ef7b-3175-4ae1-aeca-ab84a8deb661', 'kabir.mehta.ab58ef@example.org', '$2a$12$synthetic_synthea_hash', 'Kabir', 'Mehta', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('d8eeabc9-6baf-4df2-ac0b-600416d18e38', 'kavita.bose.d8eeab@example.org', '$2a$12$synthetic_synthea_hash', 'Kavita', 'Bose', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('d7eb5e93-23e3-4038-9de7-1e4500f70ad3', 'rohan.bose.d7eb5e@example.org', '$2a$12$synthetic_synthea_hash', 'Rohan', 'Bose', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('03def804-aabb-49fc-be71-86babf798938', 'manish.iyer.03def8@example.org', '$2a$12$synthetic_synthea_hash', 'Manish', 'Iyer', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('edb38444-3105-4d3e-88e7-395e6df54383', 'aarav.kapoor.edb384@example.org', '$2a$12$synthetic_synthea_hash', 'Aarav', 'Kapoor', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('c2c3ce21-8658-4f6e-a406-deaeec0a6ab5', 'karan.reddy.c2c3ce@example.org', '$2a$12$synthetic_synthea_hash', 'Karan', 'Reddy', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'meera.kulkarni.dfe3c7@example.org', '$2a$12$synthetic_synthea_hash', 'Meera', 'Kulkarni', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('68ed6428-16f9-4c4a-9fde-4be821b6eb75', 'neha.chopra.68ed64@example.org', '$2a$12$synthetic_synthea_hash', 'Neha', 'Chopra', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'aarav.joshi.5d9c0f@example.org', '$2a$12$synthetic_synthea_hash', 'Aarav', 'Joshi', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('cda3667c-fa17-4e39-b552-ceca13750eab', 'karan.verma.cda366@example.org', '$2a$12$synthetic_synthea_hash', 'Karan', 'Verma', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'rajesh.mehta.b7de17@example.org', '$2a$12$synthetic_synthea_hash', 'Rajesh', 'Mehta', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('b170db3b-b9aa-42cf-8ea1-cf757fe06d68', 'meera.bose.b170db@example.org', '$2a$12$synthetic_synthea_hash', 'Meera', 'Bose', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', 'manish.saxena.92a5b6@example.org', '$2a$12$synthetic_synthea_hash', 'Manish', 'Saxena', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', 'diya.kulkarni.7547ab@example.org', '$2a$12$synthetic_synthea_hash', 'Diya', 'Kulkarni', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('ee1ebd7c-0f32-452b-b425-63b211ce686f', 'manish.kapoor.ee1ebd@example.org', '$2a$12$synthetic_synthea_hash', 'Manish', 'Kapoor', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO auth.users (id, email, password_hash, first_name, last_name, role_id, is_active)
VALUES ('b4621545-66c4-43a4-a9cb-c42edf112d85', 'ritu.kapoor.b46215@example.org', '$2a$12$synthetic_synthea_hash', 'Ritu', 'Kapoor', '0d2e7e87-ad5c-4e54-ad2d-3e272f9de1e1', TRUE)
ON CONFLICT (id) DO NOTHING;

-- 2. Clinical Patients Profile
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', '1972-04-08', 'Female', 'B+', '9877526903', 'House 387, Koramangala, Bengaluru, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('dc78fbee-2325-43e3-947f-bd9f5e203222', 'dc78fbee-2325-43e3-947f-bd9f5e203222', '1984-07-09', 'Female', 'O+', '9801849724', 'House 360, Salt Lake City, Kolkata, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('7746de99-0445-4aa5-80bc-5b82e1a8ab83', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', '1995-03-26', 'Female', 'A+', '9839493650', 'House 315, Aundh, Pune, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('c6f49b9e-50da-4d74-a926-b5eb8dd3f720', 'c6f49b9e-50da-4d74-a926-b5eb8dd3f720', '1983-09-15', 'Female', 'AB-', '9845114129', 'House 136, Bandra West, Mumbai, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('acb51b2d-bdb4-45ef-9491-cee62797a4b9', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', '2001-01-22', 'Male', 'O+', '9850827105', 'House 41, Bandra West, Mumbai, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('825730f4-a6b2-4ffd-8046-62655b7fae02', '825730f4-a6b2-4ffd-8046-62655b7fae02', '1992-08-17', 'Female', 'A-', '9844452820', 'House 39, Koramangala, Bengaluru, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('f7c10697-f927-4115-8502-6d80cc871840', 'f7c10697-f927-4115-8502-6d80cc871840', '1995-07-27', 'Female', 'A-', '9857385369', 'House 32, Adyar, Chennai, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('3b5db988-4582-4982-958d-825c6b90327b', '3b5db988-4582-4982-958d-825c6b90327b', '1994-12-05', 'Male', 'AB+', '9839046565', 'House 93, Salt Lake City, Kolkata, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('55f55c34-c260-4d1b-925b-d2c0dd406e74', '55f55c34-c260-4d1b-925b-d2c0dd406e74', '1979-10-07', 'Male', 'AB-', '9806823416', 'House 32, Adyar, Chennai, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('ab58ef7b-3175-4ae1-aeca-ab84a8deb661', 'ab58ef7b-3175-4ae1-aeca-ab84a8deb661', '1996-12-01', 'Male', 'A-', '9845302436', 'House 408, Bandra West, Mumbai, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('d8eeabc9-6baf-4df2-ac0b-600416d18e38', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', '1995-04-09', 'Female', 'AB+', '9884967874', 'House 49, Navrangpura, Ahmedabad, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('d7eb5e93-23e3-4038-9de7-1e4500f70ad3', 'd7eb5e93-23e3-4038-9de7-1e4500f70ad3', '1956-12-18', 'Male', 'B+', '9890938138', 'House 189, Connaught Place, New Delhi, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('03def804-aabb-49fc-be71-86babf798938', '03def804-aabb-49fc-be71-86babf798938', '1959-10-23', 'Male', 'B+', '9822109256', 'House 62, Salt Lake City, Kolkata, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('edb38444-3105-4d3e-88e7-395e6df54383', 'edb38444-3105-4d3e-88e7-395e6df54383', '1973-04-13', 'Male', 'AB-', '9886402329', 'House 166, Salt Lake City, Kolkata, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('c2c3ce21-8658-4f6e-a406-deaeec0a6ab5', 'c2c3ce21-8658-4f6e-a406-deaeec0a6ab5', '1966-01-09', 'Male', 'AB-', '9838386619', 'House 68, Navrangpura, Ahmedabad, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', '1960-03-08', 'Female', 'O-', '9848857070', 'House 292, Koramangala, Bengaluru, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('68ed6428-16f9-4c4a-9fde-4be821b6eb75', '68ed6428-16f9-4c4a-9fde-4be821b6eb75', '1999-08-10', 'Female', 'A+', '9891445802', 'House 426, Aundh, Pune, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', '1981-02-08', 'Male', 'O-', '9867436922', 'House 246, Bandra West, Mumbai, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('cda3667c-fa17-4e39-b552-ceca13750eab', 'cda3667c-fa17-4e39-b552-ceca13750eab', '2001-03-14', 'Male', 'B+', '9849173245', 'House 48, Koramangala, Bengaluru, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', '1969-08-21', 'Male', 'AB+', '9840376496', 'House 245, Adyar, Chennai, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('b170db3b-b9aa-42cf-8ea1-cf757fe06d68', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', '1973-12-28', 'Female', 'B-', '9800005242', 'House 421, Banjara Hills, Hyderabad, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', '1989-07-19', 'Male', 'AB+', '9834547055', 'House 222, Koramangala, Bengaluru, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', '1956-03-01', 'Female', 'O+', '9815773507', 'House 414, Banjara Hills, Hyderabad, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('ee1ebd7c-0f32-452b-b425-63b211ce686f', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '1996-11-25', 'Male', 'O+', '9879491724', 'House 230, Salt Lake City, Kolkata, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.patients (id, user_id, date_of_birth, gender, blood_group, phone, address, emergency_contact_name, emergency_contact_phone)
VALUES ('b4621545-66c4-43a4-a9cb-c42edf112d85', 'b4621545-66c4-43a4-a9cb-c42edf112d85', '1964-12-21', 'Female', 'AB+', '9805465928', 'House 56, Connaught Place, New Delhi, DL', 'Emergency Contact', '9999988888')
ON CONFLICT (id) DO NOTHING;

-- 3. Hospital Appointments (Encounters)
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('b74a3037-7e5d-4667-92b3-0ed3579b94f2', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', 'ed020202-0000-4000-8000-000000000002', '2026-03-22T15:00:00+00:00', '2026-03-22T15:00:00+00:00', '2026-03-22T15:20:00+00:00', 'completed', 'History of coronary artery bypass', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('06e99315-4c5e-4592-b5ad-f4df6134c30c', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', 'ed020202-0000-4000-8000-000000000002', '2026-04-29T13:00:00+00:00', '2026-04-29T13:00:00+00:00', '2026-04-29T13:15:00+00:00', 'completed', 'History of coronary artery bypass', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('9541b3b9-d9e7-4c0e-826d-e9ae7a91ec79', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', 'ed020202-0000-4000-8000-000000000002', '2026-08-16T13:00:00+00:00', '2026-08-16T13:00:00+00:00', '2026-08-16T13:15:00+00:00', 'completed', 'Migraine disorder', 'ambulatory')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('ad1c9b08-6241-48c9-b73c-19755acaf934', 'dc78fbee-2325-43e3-947f-bd9f5e203222', 'ed010101-0000-4000-8000-000000000001', '2026-07-17T16:00:00+00:00', '2026-07-17T16:00:00+00:00', '2026-07-17T16:30:00+00:00', 'completed', 'History of coronary artery bypass', 'ambulatory')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('a8f83bc6-8251-4a36-a8db-403863580577', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'ed020202-0000-4000-8000-000000000002', '2026-06-17T13:00:00+00:00', '2026-06-17T13:00:00+00:00', '2026-06-17T13:25:00+00:00', 'completed', 'Essential hypertension', 'outpatient')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('e3b3cd3b-75a9-4da8-8c82-b28c36626ac9', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'ed020202-0000-4000-8000-000000000002', '2026-07-13T12:00:00+00:00', '2026-07-13T12:00:00+00:00', '2026-07-13T12:20:00+00:00', 'completed', 'Acute bronchitis', 'ambulatory')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('6da55dca-29fa-4c92-840c-9b32dab6e59f', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'ed010101-0000-4000-8000-000000000001', '2026-04-02T10:00:00+00:00', '2026-04-02T10:00:00+00:00', '2026-04-02T10:15:00+00:00', 'completed', 'History of coronary artery bypass', 'ambulatory')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('edddaee0-3a70-42f2-895d-56a8af61cb0a', 'c6f49b9e-50da-4d74-a926-b5eb8dd3f720', 'ed010101-0000-4000-8000-000000000001', '2026-02-17T09:00:00+00:00', '2026-02-17T09:00:00+00:00', '2026-02-17T09:25:00+00:00', 'completed', 'Essential hypertension', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('bb66dd06-f01d-4a4a-a4ef-06eff1a389c1', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', 'ed010101-0000-4000-8000-000000000001', '2026-05-29T12:00:00+00:00', '2026-05-29T12:00:00+00:00', '2026-05-29T12:15:00+00:00', 'completed', 'History of coronary artery bypass', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('35ed15d2-4523-44a3-802f-6ef481eb53af', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', 'ed010101-0000-4000-8000-000000000001', '2026-03-14T15:00:00+00:00', '2026-03-14T15:00:00+00:00', '2026-03-14T15:15:00+00:00', 'completed', 'Myocardial infarction', 'outpatient')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('26eac6c8-2a31-4f43-8a1c-89b168a26254', '825730f4-a6b2-4ffd-8046-62655b7fae02', 'ed020202-0000-4000-8000-000000000002', '2026-04-04T09:00:00+00:00', '2026-04-04T09:00:00+00:00', '2026-04-04T09:45:00+00:00', 'completed', 'Essential hypertension', 'outpatient')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('9eb30c7a-0c77-40ca-a43d-c760ae5918ee', '825730f4-a6b2-4ffd-8046-62655b7fae02', 'ed020202-0000-4000-8000-000000000002', '2026-02-02T16:00:00+00:00', '2026-02-02T16:00:00+00:00', '2026-02-02T16:45:00+00:00', 'completed', 'Pneumonia', 'ambulatory')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('dc470221-0606-4f67-9f65-d4c2a74df331', '825730f4-a6b2-4ffd-8046-62655b7fae02', 'ed010101-0000-4000-8000-000000000001', '2026-07-06T09:00:00+00:00', '2026-07-06T09:00:00+00:00', '2026-07-06T09:45:00+00:00', 'completed', 'Asthma', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('8371c159-8a1c-40df-8b6b-f632e0ee6c38', 'f7c10697-f927-4115-8502-6d80cc871840', 'ed010101-0000-4000-8000-000000000001', '2026-02-28T10:00:00+00:00', '2026-02-28T10:00:00+00:00', '2026-02-28T10:20:00+00:00', 'completed', 'Acute pharyngitis', 'ambulatory')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('46bb9ff8-ed3e-413b-969c-fb3e8792de15', '3b5db988-4582-4982-958d-825c6b90327b', 'ed010101-0000-4000-8000-000000000001', '2026-03-12T10:00:00+00:00', '2026-03-12T10:00:00+00:00', '2026-03-12T10:30:00+00:00', 'completed', 'Type 2 diabetes mellitus', 'outpatient')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('69f6aa25-ff28-49c6-815b-814a2cf08dcf', '3b5db988-4582-4982-958d-825c6b90327b', 'ed010101-0000-4000-8000-000000000001', '2026-08-16T13:00:00+00:00', '2026-08-16T13:00:00+00:00', '2026-08-16T13:25:00+00:00', 'completed', 'Acute pharyngitis', 'outpatient')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('7c7ed735-7586-453d-a3b1-ca858aa58b4b', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'ed010101-0000-4000-8000-000000000001', '2026-03-03T13:00:00+00:00', '2026-03-03T13:00:00+00:00', '2026-03-03T13:45:00+00:00', 'completed', 'Asthma', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('b3e67d18-601b-48af-9592-8505ebdca025', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'ed020202-0000-4000-8000-000000000002', '2026-05-14T09:00:00+00:00', '2026-05-14T09:00:00+00:00', '2026-05-14T09:25:00+00:00', 'completed', 'Asthma', 'ambulatory')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('be48ab8d-52ab-4f93-8a10-f1adc3708e23', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'ed020202-0000-4000-8000-000000000002', '2026-04-13T14:00:00+00:00', '2026-04-13T14:00:00+00:00', '2026-04-13T14:15:00+00:00', 'completed', 'Migraine disorder', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('5d745693-8338-429d-b240-c43e0c4456cf', 'ab58ef7b-3175-4ae1-aeca-ab84a8deb661', 'ed020202-0000-4000-8000-000000000002', '2026-08-24T16:00:00+00:00', '2026-08-24T16:00:00+00:00', '2026-08-24T16:45:00+00:00', 'completed', 'Acute pharyngitis', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('a212b80a-f7b1-4e83-8809-9c9f47de96c6', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'ed010101-0000-4000-8000-000000000001', '2026-03-11T12:00:00+00:00', '2026-03-11T12:00:00+00:00', '2026-03-11T12:15:00+00:00', 'completed', 'Myocardial infarction', 'outpatient')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('bf193f43-4915-4cf9-9861-fe3298bc527b', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'ed020202-0000-4000-8000-000000000002', '2026-06-02T09:00:00+00:00', '2026-06-02T09:00:00+00:00', '2026-06-02T09:25:00+00:00', 'completed', 'Asthma', 'outpatient')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('507b995d-c1ea-4e64-973e-297e0a94ce9f', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'ed020202-0000-4000-8000-000000000002', '2026-05-30T11:00:00+00:00', '2026-05-30T11:00:00+00:00', '2026-05-30T11:45:00+00:00', 'completed', 'Acute pharyngitis', 'ambulatory')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('50e04f66-1d7e-4fbe-ae74-40db729e5c81', 'd7eb5e93-23e3-4038-9de7-1e4500f70ad3', 'ed010101-0000-4000-8000-000000000001', '2026-03-04T16:00:00+00:00', '2026-03-04T16:00:00+00:00', '2026-03-04T16:15:00+00:00', 'completed', 'Pneumonia', 'ambulatory')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('a3fbacc9-aa44-4376-b844-198dae0b3b08', '03def804-aabb-49fc-be71-86babf798938', 'ed010101-0000-4000-8000-000000000001', '2026-04-28T09:00:00+00:00', '2026-04-28T09:00:00+00:00', '2026-04-28T09:30:00+00:00', 'completed', 'History of coronary artery bypass', 'ambulatory')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('a4975b14-36d6-4774-85cf-174866154006', '03def804-aabb-49fc-be71-86babf798938', 'ed010101-0000-4000-8000-000000000001', '2026-05-30T15:00:00+00:00', '2026-05-30T15:00:00+00:00', '2026-05-30T15:45:00+00:00', 'completed', 'Asthma', 'outpatient')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('d24832fc-05e6-4bd8-84e3-93c4a4bf7694', '03def804-aabb-49fc-be71-86babf798938', 'ed020202-0000-4000-8000-000000000002', '2026-06-04T12:00:00+00:00', '2026-06-04T12:00:00+00:00', '2026-06-04T12:25:00+00:00', 'completed', 'Asthma', 'outpatient')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('52298d12-da3c-4862-9b81-003a61da7636', 'edb38444-3105-4d3e-88e7-395e6df54383', 'ed010101-0000-4000-8000-000000000001', '2026-04-19T13:00:00+00:00', '2026-04-19T13:00:00+00:00', '2026-04-19T13:20:00+00:00', 'completed', 'Essential hypertension', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('108ec811-3ef3-4d92-9a1b-35c8132b25d7', 'edb38444-3105-4d3e-88e7-395e6df54383', 'ed010101-0000-4000-8000-000000000001', '2026-02-25T12:00:00+00:00', '2026-02-25T12:00:00+00:00', '2026-02-25T12:25:00+00:00', 'completed', 'Migraine disorder', 'outpatient')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('d76c7e6c-494c-4df0-93c7-d3bd16c0fb3c', 'c2c3ce21-8658-4f6e-a406-deaeec0a6ab5', 'ed010101-0000-4000-8000-000000000001', '2026-03-02T15:00:00+00:00', '2026-03-02T15:00:00+00:00', '2026-03-02T15:45:00+00:00', 'completed', 'Pneumonia', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('da736dbe-a47b-47ac-b96f-0273b3466da5', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'ed010101-0000-4000-8000-000000000001', '2026-04-13T16:00:00+00:00', '2026-04-13T16:00:00+00:00', '2026-04-13T16:15:00+00:00', 'completed', 'Migraine disorder', 'outpatient')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('76a01bce-4c62-40b0-934c-0730c4299d51', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'ed010101-0000-4000-8000-000000000001', '2026-05-23T10:00:00+00:00', '2026-05-23T10:00:00+00:00', '2026-05-23T10:30:00+00:00', 'completed', 'Asthma', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('c6488526-253e-4a67-9536-9efd6409d37a', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'ed010101-0000-4000-8000-000000000001', '2026-03-30T09:00:00+00:00', '2026-03-30T09:00:00+00:00', '2026-03-30T09:25:00+00:00', 'completed', 'Pneumonia', 'ambulatory')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('2739b4d4-c6d2-47d2-947d-fd1b65bdbf83', '68ed6428-16f9-4c4a-9fde-4be821b6eb75', 'ed020202-0000-4000-8000-000000000002', '2026-07-18T16:00:00+00:00', '2026-07-18T16:00:00+00:00', '2026-07-18T16:30:00+00:00', 'completed', 'Type 2 diabetes mellitus', 'ambulatory')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('cd5c014b-5e7f-41ae-b6fb-22688b64c5b3', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'ed020202-0000-4000-8000-000000000002', '2026-03-09T15:00:00+00:00', '2026-03-09T15:00:00+00:00', '2026-03-09T15:20:00+00:00', 'completed', 'Pneumonia', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('e2087b73-5bc2-41b4-98c7-411cb6b89300', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'ed020202-0000-4000-8000-000000000002', '2026-06-30T16:00:00+00:00', '2026-06-30T16:00:00+00:00', '2026-06-30T16:20:00+00:00', 'completed', 'History of coronary artery bypass', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('7c27bb9d-e6c4-499b-a52b-9c278101d0eb', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'ed020202-0000-4000-8000-000000000002', '2026-03-31T15:00:00+00:00', '2026-03-31T15:00:00+00:00', '2026-03-31T15:15:00+00:00', 'completed', 'Acute bronchitis', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('ce7dd4aa-5f13-4a30-9100-5aeb9b60816a', 'cda3667c-fa17-4e39-b552-ceca13750eab', 'ed020202-0000-4000-8000-000000000002', '2026-07-10T16:00:00+00:00', '2026-07-10T16:00:00+00:00', '2026-07-10T16:45:00+00:00', 'completed', 'Type 2 diabetes mellitus', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('00490143-106d-4ccb-a29e-b32ac464a7b5', 'cda3667c-fa17-4e39-b552-ceca13750eab', 'ed020202-0000-4000-8000-000000000002', '2026-02-07T09:00:00+00:00', '2026-02-07T09:00:00+00:00', '2026-02-07T09:25:00+00:00', 'completed', 'Type 2 diabetes mellitus', 'outpatient')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('ea98385b-a396-40d2-98e4-aa188ea50886', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'ed020202-0000-4000-8000-000000000002', '2026-05-19T13:00:00+00:00', '2026-05-19T13:00:00+00:00', '2026-05-19T13:30:00+00:00', 'completed', 'Asthma', 'ambulatory')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('9404ae72-d2b5-4140-bb1c-06f5b3b98730', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'ed020202-0000-4000-8000-000000000002', '2026-04-11T09:00:00+00:00', '2026-04-11T09:00:00+00:00', '2026-04-11T09:45:00+00:00', 'completed', 'Type 2 diabetes mellitus', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('d899b1cb-0cd8-4295-81cd-0bd246f2c0ac', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'ed020202-0000-4000-8000-000000000002', '2026-07-10T10:00:00+00:00', '2026-07-10T10:00:00+00:00', '2026-07-10T10:15:00+00:00', 'completed', 'Asthma', 'outpatient')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('747e15a2-50b5-4126-8862-9653d290467d', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', 'ed020202-0000-4000-8000-000000000002', '2026-02-23T15:00:00+00:00', '2026-02-23T15:00:00+00:00', '2026-02-23T15:15:00+00:00', 'completed', 'Asthma', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('9c86a4b9-573d-4034-bc1f-61cd3aa3b0b7', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', 'ed010101-0000-4000-8000-000000000001', '2026-02-06T14:00:00+00:00', '2026-02-06T14:00:00+00:00', '2026-02-06T14:45:00+00:00', 'completed', 'Migraine disorder', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('27c95eab-7bd4-43b9-b094-e0787459a7ff', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', 'ed020202-0000-4000-8000-000000000002', '2026-05-24T12:00:00+00:00', '2026-05-24T12:00:00+00:00', '2026-05-24T12:25:00+00:00', 'completed', 'Essential hypertension', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('5bf17b07-76cc-4033-8ade-25bae1e8b619', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', 'ed020202-0000-4000-8000-000000000002', '2026-02-12T14:00:00+00:00', '2026-02-12T14:00:00+00:00', '2026-02-12T14:20:00+00:00', 'completed', 'Hyperlipidemia', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('18df8c69-314b-4b98-8ca2-69251439fa48', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', 'ed010101-0000-4000-8000-000000000001', '2026-05-25T14:00:00+00:00', '2026-05-25T14:00:00+00:00', '2026-05-25T14:45:00+00:00', 'completed', 'Pneumonia', 'ambulatory')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('6dc9caae-dea3-4373-9506-23306e4cd155', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', 'ed020202-0000-4000-8000-000000000002', '2026-06-02T15:00:00+00:00', '2026-06-02T15:00:00+00:00', '2026-06-02T15:30:00+00:00', 'completed', 'Essential hypertension', 'outpatient')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('581f9947-17f0-4993-ad4f-c33d4b559231', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', 'ed010101-0000-4000-8000-000000000001', '2026-04-06T14:00:00+00:00', '2026-04-06T14:00:00+00:00', '2026-04-06T14:20:00+00:00', 'completed', 'History of coronary artery bypass', 'ambulatory')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('3bccb128-67fb-4a88-b38b-d40f8eaee608', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', 'ed010101-0000-4000-8000-000000000001', '2026-07-21T10:00:00+00:00', '2026-07-21T10:00:00+00:00', '2026-07-21T10:30:00+00:00', 'completed', 'Acute bronchitis', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('2d2ec51d-11be-4bf7-a5f3-ea4b34e56c2d', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', 'ed010101-0000-4000-8000-000000000001', '2026-06-22T14:00:00+00:00', '2026-06-22T14:00:00+00:00', '2026-06-22T14:15:00+00:00', 'completed', 'Asthma', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('cd7146f9-ee1e-4239-9280-b9782f641c74', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'ed020202-0000-4000-8000-000000000002', '2026-02-21T09:00:00+00:00', '2026-02-21T09:00:00+00:00', '2026-02-21T09:20:00+00:00', 'completed', 'Hyperlipidemia', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('bf13415f-ed1c-4375-9c98-6e417bd211f7', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'ed010101-0000-4000-8000-000000000001', '2026-02-28T13:00:00+00:00', '2026-02-28T13:00:00+00:00', '2026-02-28T13:45:00+00:00', 'completed', 'History of coronary artery bypass', 'wellness')
ON CONFLICT (id) DO NOTHING;
INSERT INTO hospital.appointments (id, patient_id, doctor_id, scheduled_at, started_at, ended_at, status, reason, notes)
VALUES ('ce537615-a054-4cbc-9a67-f4949fd22389', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'ed010101-0000-4000-8000-000000000001', '2026-04-24T10:00:00+00:00', '2026-04-24T10:00:00+00:00', '2026-04-24T10:15:00+00:00', 'completed', 'History of coronary artery bypass', 'wellness')
ON CONFLICT (id) DO NOTHING;

-- 4. Clinical Medical Records (Encounters)
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('b74a3037-7e5d-4667-92b3-0ed3579b94f2', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', 'ed020202-0000-4000-8000-000000000002', 'b74a3037-7e5d-4667-92b3-0ed3579b94f2', '2026-03-22T15:00:00+00:00', 'History of coronary artery bypass', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('06e99315-4c5e-4592-b5ad-f4df6134c30c', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', 'ed020202-0000-4000-8000-000000000002', '06e99315-4c5e-4592-b5ad-f4df6134c30c', '2026-04-29T13:00:00+00:00', 'History of coronary artery bypass', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('9541b3b9-d9e7-4c0e-826d-e9ae7a91ec79', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', 'ed020202-0000-4000-8000-000000000002', '9541b3b9-d9e7-4c0e-826d-e9ae7a91ec79', '2026-08-16T13:00:00+00:00', 'Migraine disorder', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('ad1c9b08-6241-48c9-b73c-19755acaf934', 'dc78fbee-2325-43e3-947f-bd9f5e203222', 'ed010101-0000-4000-8000-000000000001', 'ad1c9b08-6241-48c9-b73c-19755acaf934', '2026-07-17T16:00:00+00:00', 'History of coronary artery bypass', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('a8f83bc6-8251-4a36-a8db-403863580577', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'ed020202-0000-4000-8000-000000000002', 'a8f83bc6-8251-4a36-a8db-403863580577', '2026-06-17T13:00:00+00:00', 'Essential hypertension', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('e3b3cd3b-75a9-4da8-8c82-b28c36626ac9', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'ed020202-0000-4000-8000-000000000002', 'e3b3cd3b-75a9-4da8-8c82-b28c36626ac9', '2026-07-13T12:00:00+00:00', 'Acute bronchitis', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('6da55dca-29fa-4c92-840c-9b32dab6e59f', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'ed010101-0000-4000-8000-000000000001', '6da55dca-29fa-4c92-840c-9b32dab6e59f', '2026-04-02T10:00:00+00:00', 'History of coronary artery bypass', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('edddaee0-3a70-42f2-895d-56a8af61cb0a', 'c6f49b9e-50da-4d74-a926-b5eb8dd3f720', 'ed010101-0000-4000-8000-000000000001', 'edddaee0-3a70-42f2-895d-56a8af61cb0a', '2026-02-17T09:00:00+00:00', 'Essential hypertension', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('bb66dd06-f01d-4a4a-a4ef-06eff1a389c1', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', 'ed010101-0000-4000-8000-000000000001', 'bb66dd06-f01d-4a4a-a4ef-06eff1a389c1', '2026-05-29T12:00:00+00:00', 'History of coronary artery bypass', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('35ed15d2-4523-44a3-802f-6ef481eb53af', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', 'ed010101-0000-4000-8000-000000000001', '35ed15d2-4523-44a3-802f-6ef481eb53af', '2026-03-14T15:00:00+00:00', 'Myocardial infarction', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('26eac6c8-2a31-4f43-8a1c-89b168a26254', '825730f4-a6b2-4ffd-8046-62655b7fae02', 'ed020202-0000-4000-8000-000000000002', '26eac6c8-2a31-4f43-8a1c-89b168a26254', '2026-04-04T09:00:00+00:00', 'Essential hypertension', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('9eb30c7a-0c77-40ca-a43d-c760ae5918ee', '825730f4-a6b2-4ffd-8046-62655b7fae02', 'ed020202-0000-4000-8000-000000000002', '9eb30c7a-0c77-40ca-a43d-c760ae5918ee', '2026-02-02T16:00:00+00:00', 'Pneumonia', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('dc470221-0606-4f67-9f65-d4c2a74df331', '825730f4-a6b2-4ffd-8046-62655b7fae02', 'ed010101-0000-4000-8000-000000000001', 'dc470221-0606-4f67-9f65-d4c2a74df331', '2026-07-06T09:00:00+00:00', 'Asthma', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('8371c159-8a1c-40df-8b6b-f632e0ee6c38', 'f7c10697-f927-4115-8502-6d80cc871840', 'ed010101-0000-4000-8000-000000000001', '8371c159-8a1c-40df-8b6b-f632e0ee6c38', '2026-02-28T10:00:00+00:00', 'Acute pharyngitis', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('46bb9ff8-ed3e-413b-969c-fb3e8792de15', '3b5db988-4582-4982-958d-825c6b90327b', 'ed010101-0000-4000-8000-000000000001', '46bb9ff8-ed3e-413b-969c-fb3e8792de15', '2026-03-12T10:00:00+00:00', 'Type 2 diabetes mellitus', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('69f6aa25-ff28-49c6-815b-814a2cf08dcf', '3b5db988-4582-4982-958d-825c6b90327b', 'ed010101-0000-4000-8000-000000000001', '69f6aa25-ff28-49c6-815b-814a2cf08dcf', '2026-08-16T13:00:00+00:00', 'Acute pharyngitis', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('7c7ed735-7586-453d-a3b1-ca858aa58b4b', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'ed010101-0000-4000-8000-000000000001', '7c7ed735-7586-453d-a3b1-ca858aa58b4b', '2026-03-03T13:00:00+00:00', 'Asthma', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('b3e67d18-601b-48af-9592-8505ebdca025', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'ed020202-0000-4000-8000-000000000002', 'b3e67d18-601b-48af-9592-8505ebdca025', '2026-05-14T09:00:00+00:00', 'Asthma', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('be48ab8d-52ab-4f93-8a10-f1adc3708e23', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'ed020202-0000-4000-8000-000000000002', 'be48ab8d-52ab-4f93-8a10-f1adc3708e23', '2026-04-13T14:00:00+00:00', 'Migraine disorder', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('5d745693-8338-429d-b240-c43e0c4456cf', 'ab58ef7b-3175-4ae1-aeca-ab84a8deb661', 'ed020202-0000-4000-8000-000000000002', '5d745693-8338-429d-b240-c43e0c4456cf', '2026-08-24T16:00:00+00:00', 'Acute pharyngitis', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('a212b80a-f7b1-4e83-8809-9c9f47de96c6', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'ed010101-0000-4000-8000-000000000001', 'a212b80a-f7b1-4e83-8809-9c9f47de96c6', '2026-03-11T12:00:00+00:00', 'Myocardial infarction', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('bf193f43-4915-4cf9-9861-fe3298bc527b', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'ed020202-0000-4000-8000-000000000002', 'bf193f43-4915-4cf9-9861-fe3298bc527b', '2026-06-02T09:00:00+00:00', 'Asthma', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('507b995d-c1ea-4e64-973e-297e0a94ce9f', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'ed020202-0000-4000-8000-000000000002', '507b995d-c1ea-4e64-973e-297e0a94ce9f', '2026-05-30T11:00:00+00:00', 'Acute pharyngitis', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('50e04f66-1d7e-4fbe-ae74-40db729e5c81', 'd7eb5e93-23e3-4038-9de7-1e4500f70ad3', 'ed010101-0000-4000-8000-000000000001', '50e04f66-1d7e-4fbe-ae74-40db729e5c81', '2026-03-04T16:00:00+00:00', 'Pneumonia', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('a3fbacc9-aa44-4376-b844-198dae0b3b08', '03def804-aabb-49fc-be71-86babf798938', 'ed010101-0000-4000-8000-000000000001', 'a3fbacc9-aa44-4376-b844-198dae0b3b08', '2026-04-28T09:00:00+00:00', 'History of coronary artery bypass', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('a4975b14-36d6-4774-85cf-174866154006', '03def804-aabb-49fc-be71-86babf798938', 'ed010101-0000-4000-8000-000000000001', 'a4975b14-36d6-4774-85cf-174866154006', '2026-05-30T15:00:00+00:00', 'Asthma', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('d24832fc-05e6-4bd8-84e3-93c4a4bf7694', '03def804-aabb-49fc-be71-86babf798938', 'ed020202-0000-4000-8000-000000000002', 'd24832fc-05e6-4bd8-84e3-93c4a4bf7694', '2026-06-04T12:00:00+00:00', 'Asthma', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('52298d12-da3c-4862-9b81-003a61da7636', 'edb38444-3105-4d3e-88e7-395e6df54383', 'ed010101-0000-4000-8000-000000000001', '52298d12-da3c-4862-9b81-003a61da7636', '2026-04-19T13:00:00+00:00', 'Essential hypertension', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('108ec811-3ef3-4d92-9a1b-35c8132b25d7', 'edb38444-3105-4d3e-88e7-395e6df54383', 'ed010101-0000-4000-8000-000000000001', '108ec811-3ef3-4d92-9a1b-35c8132b25d7', '2026-02-25T12:00:00+00:00', 'Migraine disorder', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('d76c7e6c-494c-4df0-93c7-d3bd16c0fb3c', 'c2c3ce21-8658-4f6e-a406-deaeec0a6ab5', 'ed010101-0000-4000-8000-000000000001', 'd76c7e6c-494c-4df0-93c7-d3bd16c0fb3c', '2026-03-02T15:00:00+00:00', 'Pneumonia', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('da736dbe-a47b-47ac-b96f-0273b3466da5', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'ed010101-0000-4000-8000-000000000001', 'da736dbe-a47b-47ac-b96f-0273b3466da5', '2026-04-13T16:00:00+00:00', 'Migraine disorder', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('76a01bce-4c62-40b0-934c-0730c4299d51', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'ed010101-0000-4000-8000-000000000001', '76a01bce-4c62-40b0-934c-0730c4299d51', '2026-05-23T10:00:00+00:00', 'Asthma', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('c6488526-253e-4a67-9536-9efd6409d37a', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'ed010101-0000-4000-8000-000000000001', 'c6488526-253e-4a67-9536-9efd6409d37a', '2026-03-30T09:00:00+00:00', 'Pneumonia', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('2739b4d4-c6d2-47d2-947d-fd1b65bdbf83', '68ed6428-16f9-4c4a-9fde-4be821b6eb75', 'ed020202-0000-4000-8000-000000000002', '2739b4d4-c6d2-47d2-947d-fd1b65bdbf83', '2026-07-18T16:00:00+00:00', 'Type 2 diabetes mellitus', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('cd5c014b-5e7f-41ae-b6fb-22688b64c5b3', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'ed020202-0000-4000-8000-000000000002', 'cd5c014b-5e7f-41ae-b6fb-22688b64c5b3', '2026-03-09T15:00:00+00:00', 'Pneumonia', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('e2087b73-5bc2-41b4-98c7-411cb6b89300', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'ed020202-0000-4000-8000-000000000002', 'e2087b73-5bc2-41b4-98c7-411cb6b89300', '2026-06-30T16:00:00+00:00', 'History of coronary artery bypass', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('7c27bb9d-e6c4-499b-a52b-9c278101d0eb', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'ed020202-0000-4000-8000-000000000002', '7c27bb9d-e6c4-499b-a52b-9c278101d0eb', '2026-03-31T15:00:00+00:00', 'Acute bronchitis', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('ce7dd4aa-5f13-4a30-9100-5aeb9b60816a', 'cda3667c-fa17-4e39-b552-ceca13750eab', 'ed020202-0000-4000-8000-000000000002', 'ce7dd4aa-5f13-4a30-9100-5aeb9b60816a', '2026-07-10T16:00:00+00:00', 'Type 2 diabetes mellitus', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('00490143-106d-4ccb-a29e-b32ac464a7b5', 'cda3667c-fa17-4e39-b552-ceca13750eab', 'ed020202-0000-4000-8000-000000000002', '00490143-106d-4ccb-a29e-b32ac464a7b5', '2026-02-07T09:00:00+00:00', 'Type 2 diabetes mellitus', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('ea98385b-a396-40d2-98e4-aa188ea50886', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'ed020202-0000-4000-8000-000000000002', 'ea98385b-a396-40d2-98e4-aa188ea50886', '2026-05-19T13:00:00+00:00', 'Asthma', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('9404ae72-d2b5-4140-bb1c-06f5b3b98730', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'ed020202-0000-4000-8000-000000000002', '9404ae72-d2b5-4140-bb1c-06f5b3b98730', '2026-04-11T09:00:00+00:00', 'Type 2 diabetes mellitus', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('d899b1cb-0cd8-4295-81cd-0bd246f2c0ac', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'ed020202-0000-4000-8000-000000000002', 'd899b1cb-0cd8-4295-81cd-0bd246f2c0ac', '2026-07-10T10:00:00+00:00', 'Asthma', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('747e15a2-50b5-4126-8862-9653d290467d', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', 'ed020202-0000-4000-8000-000000000002', '747e15a2-50b5-4126-8862-9653d290467d', '2026-02-23T15:00:00+00:00', 'Asthma', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('9c86a4b9-573d-4034-bc1f-61cd3aa3b0b7', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', 'ed010101-0000-4000-8000-000000000001', '9c86a4b9-573d-4034-bc1f-61cd3aa3b0b7', '2026-02-06T14:00:00+00:00', 'Migraine disorder', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('27c95eab-7bd4-43b9-b094-e0787459a7ff', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', 'ed020202-0000-4000-8000-000000000002', '27c95eab-7bd4-43b9-b094-e0787459a7ff', '2026-05-24T12:00:00+00:00', 'Essential hypertension', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('5bf17b07-76cc-4033-8ade-25bae1e8b619', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', 'ed020202-0000-4000-8000-000000000002', '5bf17b07-76cc-4033-8ade-25bae1e8b619', '2026-02-12T14:00:00+00:00', 'Hyperlipidemia', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('18df8c69-314b-4b98-8ca2-69251439fa48', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', 'ed010101-0000-4000-8000-000000000001', '18df8c69-314b-4b98-8ca2-69251439fa48', '2026-05-25T14:00:00+00:00', 'Pneumonia', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('6dc9caae-dea3-4373-9506-23306e4cd155', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', 'ed020202-0000-4000-8000-000000000002', '6dc9caae-dea3-4373-9506-23306e4cd155', '2026-06-02T15:00:00+00:00', 'Essential hypertension', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('581f9947-17f0-4993-ad4f-c33d4b559231', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', 'ed010101-0000-4000-8000-000000000001', '581f9947-17f0-4993-ad4f-c33d4b559231', '2026-04-06T14:00:00+00:00', 'History of coronary artery bypass', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('3bccb128-67fb-4a88-b38b-d40f8eaee608', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', 'ed010101-0000-4000-8000-000000000001', '3bccb128-67fb-4a88-b38b-d40f8eaee608', '2026-07-21T10:00:00+00:00', 'Acute bronchitis', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('2d2ec51d-11be-4bf7-a5f3-ea4b34e56c2d', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', 'ed010101-0000-4000-8000-000000000001', '2d2ec51d-11be-4bf7-a5f3-ea4b34e56c2d', '2026-06-22T14:00:00+00:00', 'Asthma', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('cd7146f9-ee1e-4239-9280-b9782f641c74', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'ed020202-0000-4000-8000-000000000002', 'cd7146f9-ee1e-4239-9280-b9782f641c74', '2026-02-21T09:00:00+00:00', 'Hyperlipidemia', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('bf13415f-ed1c-4375-9c98-6e417bd211f7', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'ed010101-0000-4000-8000-000000000001', 'bf13415f-ed1c-4375-9c98-6e417bd211f7', '2026-02-28T13:00:00+00:00', 'History of coronary artery bypass', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.medical_records (id, patient_id, doctor_id, appointment_id, visit_date, chief_complaint, clinical_notes, treatment_plan, status)
VALUES ('ce537615-a054-4cbc-9a67-f4949fd22389', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'ed010101-0000-4000-8000-000000000001', 'ce537615-a054-4cbc-9a67-f4949fd22389', '2026-04-24T10:00:00+00:00', 'History of coronary artery bypass', 'Routine consultation and examination documented.', 'Standard clinical care plan and patient advisory.', 'finalized')
ON CONFLICT (id) DO NOTHING;

-- 5. Clinical Diagnoses
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('e0c30747-34e7-5120-96d1-f341a9915f4e', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', 'b74a3037-7e5d-4667-92b3-0ed3579b94f2', '399211009', 'SNOMED-CT', 'History of coronary artery bypass', 'active', '2026-03-22 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('db8722ab-5859-531a-b2d5-af38c87161f3', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', '06e99315-4c5e-4592-b5ad-f4df6134c30c', '399211009', 'SNOMED-CT', 'History of coronary artery bypass', 'active', '2026-04-29 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('cd5b5f37-690a-5f42-b7f9-ba1a83a7ff57', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', '9541b3b9-d9e7-4c0e-826d-e9ae7a91ec79', '37796009', 'SNOMED-CT', 'Migraine disorder', 'active', '2026-08-16 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('2671127c-645b-5875-a11f-6f7ad3dd5d2c', 'dc78fbee-2325-43e3-947f-bd9f5e203222', 'ad1c9b08-6241-48c9-b73c-19755acaf934', '399211009', 'SNOMED-CT', 'History of coronary artery bypass', 'active', '2026-07-17 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('f666600c-bcd9-5925-8962-913b969e8a71', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'a8f83bc6-8251-4a36-a8db-403863580577', '38341003', 'SNOMED-CT', 'Essential hypertension', 'active', '2026-06-17 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('9501145f-cf1d-5fbd-b7a9-0207c39e9309', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'e3b3cd3b-75a9-4da8-8c82-b28c36626ac9', '10509002', 'SNOMED-CT', 'Acute bronchitis', 'active', '2026-07-13 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('86cbbb26-af87-5506-b919-31e53ae15642', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', '6da55dca-29fa-4c92-840c-9b32dab6e59f', '399211009', 'SNOMED-CT', 'History of coronary artery bypass', 'active', '2026-04-02 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('36b7aaf9-e42f-5245-85e6-325b8e73d5e5', 'c6f49b9e-50da-4d74-a926-b5eb8dd3f720', 'edddaee0-3a70-42f2-895d-56a8af61cb0a', '38341003', 'SNOMED-CT', 'Essential hypertension', 'active', '2026-02-17 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('7d29b599-4fd5-5716-af7d-cd45f8880a95', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', 'bb66dd06-f01d-4a4a-a4ef-06eff1a389c1', '399211009', 'SNOMED-CT', 'History of coronary artery bypass', 'active', '2026-05-29 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('07160f4f-b483-5c1a-9d03-4271489c906e', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', '35ed15d2-4523-44a3-802f-6ef481eb53af', '22298006', 'SNOMED-CT', 'Myocardial infarction', 'active', '2026-03-14 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('cea3317f-33ae-55bf-a63d-4430cb1fefb1', '825730f4-a6b2-4ffd-8046-62655b7fae02', '26eac6c8-2a31-4f43-8a1c-89b168a26254', '38341003', 'SNOMED-CT', 'Essential hypertension', 'active', '2026-04-04 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('6127df8b-6927-5112-a864-67b8a58e31d3', '825730f4-a6b2-4ffd-8046-62655b7fae02', '9eb30c7a-0c77-40ca-a43d-c760ae5918ee', '233604007', 'SNOMED-CT', 'Pneumonia', 'active', '2026-02-02 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('028b821d-52a6-539f-a8e8-64e2185f3e14', '825730f4-a6b2-4ffd-8046-62655b7fae02', 'dc470221-0606-4f67-9f65-d4c2a74df331', '195967001', 'SNOMED-CT', 'Asthma', 'active', '2026-07-06 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('99c04390-a7a3-5dad-b6f2-739ded0094eb', 'f7c10697-f927-4115-8502-6d80cc871840', '8371c159-8a1c-40df-8b6b-f632e0ee6c38', '70687000', 'SNOMED-CT', 'Acute pharyngitis', 'active', '2026-02-28 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('881ac50a-f332-5bb4-b6a6-393af6daed75', '3b5db988-4582-4982-958d-825c6b90327b', '46bb9ff8-ed3e-413b-969c-fb3e8792de15', '44054006', 'SNOMED-CT', 'Type 2 diabetes mellitus', 'active', '2026-03-12 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('282bc94c-4008-53e5-8d3e-ed5398187710', '3b5db988-4582-4982-958d-825c6b90327b', '69f6aa25-ff28-49c6-815b-814a2cf08dcf', '70687000', 'SNOMED-CT', 'Acute pharyngitis', 'active', '2026-08-16 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('db2112dd-d867-598c-8145-2cf54b5cda33', '55f55c34-c260-4d1b-925b-d2c0dd406e74', '7c7ed735-7586-453d-a3b1-ca858aa58b4b', '195967001', 'SNOMED-CT', 'Asthma', 'active', '2026-03-03 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('8e19ceb8-1b5c-5c8d-a0f7-a00f89e19aaa', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'b3e67d18-601b-48af-9592-8505ebdca025', '195967001', 'SNOMED-CT', 'Asthma', 'active', '2026-05-14 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('d5e3b9c2-900e-5c25-9541-fe0b1cf90b5f', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'be48ab8d-52ab-4f93-8a10-f1adc3708e23', '37796009', 'SNOMED-CT', 'Migraine disorder', 'active', '2026-04-13 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('697ddf54-3b36-5db8-957e-ca8bad699a7a', 'ab58ef7b-3175-4ae1-aeca-ab84a8deb661', '5d745693-8338-429d-b240-c43e0c4456cf', '70687000', 'SNOMED-CT', 'Acute pharyngitis', 'active', '2026-08-24 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('751fb89d-7c74-5e88-b9b3-f479555be593', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'a212b80a-f7b1-4e83-8809-9c9f47de96c6', '22298006', 'SNOMED-CT', 'Myocardial infarction', 'active', '2026-03-11 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('4ccba20b-b463-5417-9566-7f8ad19b41a0', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'bf193f43-4915-4cf9-9861-fe3298bc527b', '195967001', 'SNOMED-CT', 'Asthma', 'active', '2026-06-02 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('cd67f6d2-4467-54be-b480-65e55381d879', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', '507b995d-c1ea-4e64-973e-297e0a94ce9f', '70687000', 'SNOMED-CT', 'Acute pharyngitis', 'active', '2026-05-30 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('7208e8ca-e6cf-5de8-a1e4-54da94a00646', 'd7eb5e93-23e3-4038-9de7-1e4500f70ad3', '50e04f66-1d7e-4fbe-ae74-40db729e5c81', '233604007', 'SNOMED-CT', 'Pneumonia', 'active', '2026-03-04 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('51284b37-6b7c-5cdb-be52-3e327ba69f77', '03def804-aabb-49fc-be71-86babf798938', 'a3fbacc9-aa44-4376-b844-198dae0b3b08', '399211009', 'SNOMED-CT', 'History of coronary artery bypass', 'active', '2026-04-28 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('a01fb861-8a9b-5aef-a6e1-34528938a469', '03def804-aabb-49fc-be71-86babf798938', 'a4975b14-36d6-4774-85cf-174866154006', '195967001', 'SNOMED-CT', 'Asthma', 'active', '2026-05-30 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('c73944c1-d89a-5e4a-bf12-3e7fec77419f', '03def804-aabb-49fc-be71-86babf798938', 'd24832fc-05e6-4bd8-84e3-93c4a4bf7694', '195967001', 'SNOMED-CT', 'Asthma', 'active', '2026-06-04 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('43988840-13db-5e12-9c1b-b36acf76cd7f', 'edb38444-3105-4d3e-88e7-395e6df54383', '52298d12-da3c-4862-9b81-003a61da7636', '38341003', 'SNOMED-CT', 'Essential hypertension', 'active', '2026-04-19 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('2f780783-018d-5f25-8ce7-8020c1b54007', 'edb38444-3105-4d3e-88e7-395e6df54383', '108ec811-3ef3-4d92-9a1b-35c8132b25d7', '37796009', 'SNOMED-CT', 'Migraine disorder', 'active', '2026-02-25 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('c7bbdd62-e6ce-5828-967c-eb67a86e61ad', 'c2c3ce21-8658-4f6e-a406-deaeec0a6ab5', 'd76c7e6c-494c-4df0-93c7-d3bd16c0fb3c', '233604007', 'SNOMED-CT', 'Pneumonia', 'active', '2026-03-02 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('350e5068-7fff-5d89-a4cc-3522d51344b6', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'da736dbe-a47b-47ac-b96f-0273b3466da5', '37796009', 'SNOMED-CT', 'Migraine disorder', 'active', '2026-04-13 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('e48562ea-43ac-53d5-8170-473c5beab5e4', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', '76a01bce-4c62-40b0-934c-0730c4299d51', '195967001', 'SNOMED-CT', 'Asthma', 'active', '2026-05-23 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('49403ab4-5264-506c-8bd6-e22609e8b5e7', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'c6488526-253e-4a67-9536-9efd6409d37a', '233604007', 'SNOMED-CT', 'Pneumonia', 'active', '2026-03-30 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('819b4878-4ead-59f9-83d6-a8a00e61ce8e', '68ed6428-16f9-4c4a-9fde-4be821b6eb75', '2739b4d4-c6d2-47d2-947d-fd1b65bdbf83', '44054006', 'SNOMED-CT', 'Type 2 diabetes mellitus', 'active', '2026-07-18 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('c368f89d-084f-55b9-bbf3-3a77a038e794', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'cd5c014b-5e7f-41ae-b6fb-22688b64c5b3', '233604007', 'SNOMED-CT', 'Pneumonia', 'active', '2026-03-09 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('f8560aa3-cb80-5af9-8fc2-264b149fc551', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'e2087b73-5bc2-41b4-98c7-411cb6b89300', '399211009', 'SNOMED-CT', 'History of coronary artery bypass', 'active', '2026-06-30 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('a4429504-cfa9-57d3-b998-aaca88c78d86', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', '7c27bb9d-e6c4-499b-a52b-9c278101d0eb', '10509002', 'SNOMED-CT', 'Acute bronchitis', 'active', '2026-03-31 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('19d81d5d-6637-5bcf-a8eb-b35e4c83620b', 'cda3667c-fa17-4e39-b552-ceca13750eab', 'ce7dd4aa-5f13-4a30-9100-5aeb9b60816a', '44054006', 'SNOMED-CT', 'Type 2 diabetes mellitus', 'active', '2026-07-10 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('51b31bee-1a2f-5327-93fe-f7c76ce3185d', 'cda3667c-fa17-4e39-b552-ceca13750eab', '00490143-106d-4ccb-a29e-b32ac464a7b5', '44054006', 'SNOMED-CT', 'Type 2 diabetes mellitus', 'active', '2026-02-07 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('b27a5b53-491a-5981-9368-655ade5a69b7', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'ea98385b-a396-40d2-98e4-aa188ea50886', '195967001', 'SNOMED-CT', 'Asthma', 'active', '2026-05-19 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('5dc6e610-0a25-5089-aa51-8243099dd74d', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', '9404ae72-d2b5-4140-bb1c-06f5b3b98730', '44054006', 'SNOMED-CT', 'Type 2 diabetes mellitus', 'active', '2026-04-11 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('11d50638-015b-5068-bbb6-fa7730b9defd', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'd899b1cb-0cd8-4295-81cd-0bd246f2c0ac', '195967001', 'SNOMED-CT', 'Asthma', 'active', '2026-07-10 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('ab185e04-731b-5753-9e36-1b425f3b73ef', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', '747e15a2-50b5-4126-8862-9653d290467d', '195967001', 'SNOMED-CT', 'Asthma', 'active', '2026-02-23 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('3e8f9fa5-fe47-5bc5-8764-38cc65daa3fb', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', '9c86a4b9-573d-4034-bc1f-61cd3aa3b0b7', '37796009', 'SNOMED-CT', 'Migraine disorder', 'active', '2026-02-06 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('da374484-514e-5d6c-94ce-c967d686de90', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', '27c95eab-7bd4-43b9-b094-e0787459a7ff', '38341003', 'SNOMED-CT', 'Essential hypertension', 'active', '2026-05-24 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('847cc314-5e99-5627-a8ba-7945476c7082', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', '5bf17b07-76cc-4033-8ade-25bae1e8b619', '55822004', 'SNOMED-CT', 'Hyperlipidemia', 'active', '2026-02-12 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('9d5bf9ab-e5a9-586f-8c23-5b6d08ca1a75', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', '18df8c69-314b-4b98-8ca2-69251439fa48', '233604007', 'SNOMED-CT', 'Pneumonia', 'active', '2026-05-25 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('8cf09a20-065b-518a-9657-2268024c2181', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', '6dc9caae-dea3-4373-9506-23306e4cd155', '38341003', 'SNOMED-CT', 'Essential hypertension', 'active', '2026-06-02 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('706fee79-b626-5177-9763-e26b410d0104', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '581f9947-17f0-4993-ad4f-c33d4b559231', '399211009', 'SNOMED-CT', 'History of coronary artery bypass', 'active', '2026-04-06 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('b6b3dd8b-5dd9-5525-8fac-8e1c80c81b77', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '3bccb128-67fb-4a88-b38b-d40f8eaee608', '10509002', 'SNOMED-CT', 'Acute bronchitis', 'active', '2026-07-21 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('a00dcf83-807a-5a71-bacd-eafdde0f9a1c', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '2d2ec51d-11be-4bf7-a5f3-ea4b34e56c2d', '195967001', 'SNOMED-CT', 'Asthma', 'active', '2026-06-22 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('89ebd76f-ac01-5203-bb7f-074b91cb2b84', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'cd7146f9-ee1e-4239-9280-b9782f641c74', '55822004', 'SNOMED-CT', 'Hyperlipidemia', 'active', '2026-02-21 09:00:00+05:30', 'ed020202-0000-4000-8000-000000000002')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('414d04df-916c-5490-9f59-108fb8ba21bb', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'bf13415f-ed1c-4375-9c98-6e417bd211f7', '399211009', 'SNOMED-CT', 'History of coronary artery bypass', 'active', '2026-02-28 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.diagnoses (id, patient_id, medical_record_id, diagnosis_code, coding_system, diagnosis_name, status, diagnosed_at, diagnosed_by)
VALUES ('7209f8c8-7eac-562e-b02d-69f70185308f', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'ce537615-a054-4cbc-9a67-f4949fd22389', '399211009', 'SNOMED-CT', 'History of coronary artery bypass', 'active', '2026-04-24 09:00:00+05:30', 'ed010101-0000-4000-8000-000000000001')
ON CONFLICT (id) DO NOTHING;

-- 6. Pharmacy Medications Master
INSERT INTO pharmacy.medications (id, name, generic_name, form, strength, manufacturer, is_active)
VALUES ('3cd185ab-c340-59ad-8fe1-c164bd43ec51', 'Amoxicillin 500 MG Oral Capsule', 'Amoxicillin', 'Tablet', 'Standard', 'Synthea Formulary', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO pharmacy.medications (id, name, generic_name, form, strength, manufacturer, is_active)
VALUES ('f01990be-a833-558b-ae7e-375e6f0db7e3', 'Lisinopril 10 MG Oral Tablet', 'Lisinopril', 'Tablet', 'Standard', 'Synthea Formulary', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO pharmacy.medications (id, name, generic_name, form, strength, manufacturer, is_active)
VALUES ('5a673a9d-0ead-5527-a03d-f9f908da4fdd', 'Metformin hydrochloride 500 MG Oral Tablet', 'Metformin', 'Tablet', 'Standard', 'Synthea Formulary', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO pharmacy.medications (id, name, generic_name, form, strength, manufacturer, is_active)
VALUES ('26735cb8-3969-516c-b013-6a83304f38ed', 'Amlodipine 5 MG Oral Tablet', 'Amlodipine', 'Tablet', 'Standard', 'Synthea Formulary', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO pharmacy.medications (id, name, generic_name, form, strength, manufacturer, is_active)
VALUES ('8321e7cc-ecfe-5966-a67b-13fcb58e1d5b', 'Paracetamol 500 MG Oral Tablet', 'Paracetamol', 'Tablet', 'Standard', 'Synthea Formulary', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO pharmacy.medications (id, name, generic_name, form, strength, manufacturer, is_active)
VALUES ('76a7dc17-b084-5146-a6a7-8e4f64e65a9a', 'Atorvastatin 20 MG Oral Tablet', 'Atorvastatin', 'Tablet', 'Standard', 'Synthea Formulary', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO pharmacy.medications (id, name, generic_name, form, strength, manufacturer, is_active)
VALUES ('9ba0b0d9-0b5c-53af-9a2e-b04dfc85f1bc', 'Azithromycin 250 MG Oral Tablet', 'Azithromycin', 'Tablet', 'Standard', 'Synthea Formulary', TRUE)
ON CONFLICT (id) DO NOTHING;
INSERT INTO pharmacy.medications (id, name, generic_name, form, strength, manufacturer, is_active)
VALUES ('68599803-f1e5-5d31-ae6f-f7c3adbf5d04', 'Omeprazole 20 MG Oral Capsule', 'Omeprazole', 'Tablet', 'Standard', 'Synthea Formulary', TRUE)
ON CONFLICT (id) DO NOTHING;

-- 7. Clinical Prescriptions
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('e97587a3-a102-54f0-9bf2-4778bcfa0c90', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', 'ed020202-0000-4000-8000-000000000002', 'b74a3037-7e5d-4667-92b3-0ed3579b94f2', '3cd185ab-c340-59ad-8fe1-c164bd43ec51', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-03-22', '2026-05-21', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('8a6a60db-97e3-527a-b23b-6058849e0516', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', 'ed020202-0000-4000-8000-000000000002', '06e99315-4c5e-4592-b5ad-f4df6134c30c', 'f01990be-a833-558b-ae7e-375e6f0db7e3', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-04-29', '2026-06-28', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('1e565c25-81e7-5ccf-a577-391161291c96', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', 'ed020202-0000-4000-8000-000000000002', '9541b3b9-d9e7-4c0e-826d-e9ae7a91ec79', '5a673a9d-0ead-5527-a03d-f9f908da4fdd', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-08-16', '2026-10-15', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('6a05c620-c3c8-55a9-9a4b-2c3faa487834', 'dc78fbee-2325-43e3-947f-bd9f5e203222', 'ed010101-0000-4000-8000-000000000001', 'ad1c9b08-6241-48c9-b73c-19755acaf934', '26735cb8-3969-516c-b013-6a83304f38ed', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-07-17', '2026-09-15', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('8536d177-2079-5a88-aa26-7c47a2b89b5f', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'ed020202-0000-4000-8000-000000000002', 'a8f83bc6-8251-4a36-a8db-403863580577', '8321e7cc-ecfe-5966-a67b-13fcb58e1d5b', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-06-17', '2026-08-16', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('465b8ac1-5ec1-57b7-b7ce-4e9817eab222', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'ed020202-0000-4000-8000-000000000002', 'e3b3cd3b-75a9-4da8-8c82-b28c36626ac9', '76a7dc17-b084-5146-a6a7-8e4f64e65a9a', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-07-13', '2026-09-11', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('49cd5b29-1f11-56e1-b2c7-faea8cad8228', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'ed010101-0000-4000-8000-000000000001', '6da55dca-29fa-4c92-840c-9b32dab6e59f', 'f01990be-a833-558b-ae7e-375e6f0db7e3', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-04-02', '2026-06-01', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('ad76b3a1-7173-5e7c-bb50-431539cf3f0f', 'c6f49b9e-50da-4d74-a926-b5eb8dd3f720', 'ed010101-0000-4000-8000-000000000001', 'edddaee0-3a70-42f2-895d-56a8af61cb0a', '9ba0b0d9-0b5c-53af-9a2e-b04dfc85f1bc', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-02-17', '2026-04-18', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('8aaa8666-cb10-5afc-991a-83aa009a7f77', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', 'ed010101-0000-4000-8000-000000000001', 'bb66dd06-f01d-4a4a-a4ef-06eff1a389c1', '76a7dc17-b084-5146-a6a7-8e4f64e65a9a', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-05-29', '2026-07-28', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('56ab6f47-dcdb-59a7-bfc8-5f9a063eb78d', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', 'ed010101-0000-4000-8000-000000000001', '35ed15d2-4523-44a3-802f-6ef481eb53af', '76a7dc17-b084-5146-a6a7-8e4f64e65a9a', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-03-14', '2026-05-13', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('d74cd2d3-2dac-58dd-84c6-bc20778bbf50', '825730f4-a6b2-4ffd-8046-62655b7fae02', 'ed020202-0000-4000-8000-000000000002', '26eac6c8-2a31-4f43-8a1c-89b168a26254', '5a673a9d-0ead-5527-a03d-f9f908da4fdd', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-04-04', '2026-06-03', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('e4f788e7-b31c-5b6b-9a1e-9ac805a286af', '825730f4-a6b2-4ffd-8046-62655b7fae02', 'ed020202-0000-4000-8000-000000000002', '9eb30c7a-0c77-40ca-a43d-c760ae5918ee', '8321e7cc-ecfe-5966-a67b-13fcb58e1d5b', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-02-02', '2026-04-03', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('78faf5ed-873a-5d47-ac8e-d9967529b8a5', '825730f4-a6b2-4ffd-8046-62655b7fae02', 'ed010101-0000-4000-8000-000000000001', 'dc470221-0606-4f67-9f65-d4c2a74df331', '8321e7cc-ecfe-5966-a67b-13fcb58e1d5b', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-07-06', '2026-09-04', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('1ab44ae0-59b4-53ac-bbd0-a81b9121a807', 'f7c10697-f927-4115-8502-6d80cc871840', 'ed010101-0000-4000-8000-000000000001', '8371c159-8a1c-40df-8b6b-f632e0ee6c38', 'f01990be-a833-558b-ae7e-375e6f0db7e3', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-02-28', '2026-04-29', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('1596e0c4-f8f9-5fac-a21c-f70ecafcd679', '3b5db988-4582-4982-958d-825c6b90327b', 'ed010101-0000-4000-8000-000000000001', '46bb9ff8-ed3e-413b-969c-fb3e8792de15', '5a673a9d-0ead-5527-a03d-f9f908da4fdd', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-03-12', '2026-05-11', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('c4cd4c85-2989-59a2-b690-35114bd12832', '3b5db988-4582-4982-958d-825c6b90327b', 'ed010101-0000-4000-8000-000000000001', '69f6aa25-ff28-49c6-815b-814a2cf08dcf', '3cd185ab-c340-59ad-8fe1-c164bd43ec51', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-08-16', '2026-10-15', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('6628c9b0-1e5b-57ab-a363-138a3e92c9ed', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'ed010101-0000-4000-8000-000000000001', '7c7ed735-7586-453d-a3b1-ca858aa58b4b', '8321e7cc-ecfe-5966-a67b-13fcb58e1d5b', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-03-03', '2026-05-02', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('8d38d201-3c42-5b3d-8160-16177af4b887', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'ed020202-0000-4000-8000-000000000002', 'b3e67d18-601b-48af-9592-8505ebdca025', '5a673a9d-0ead-5527-a03d-f9f908da4fdd', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-05-14', '2026-07-13', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('fcc0b90d-39b6-56e2-981d-24d4758d434e', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'ed020202-0000-4000-8000-000000000002', 'be48ab8d-52ab-4f93-8a10-f1adc3708e23', 'f01990be-a833-558b-ae7e-375e6f0db7e3', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-04-13', '2026-06-12', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('ff491be5-a0a5-5f3a-bccb-a0a7e5ef829c', 'ab58ef7b-3175-4ae1-aeca-ab84a8deb661', 'ed020202-0000-4000-8000-000000000002', '5d745693-8338-429d-b240-c43e0c4456cf', 'f01990be-a833-558b-ae7e-375e6f0db7e3', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-08-24', '2026-10-23', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('ef823670-f2a4-5f5f-8d07-c5161b77c220', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'ed010101-0000-4000-8000-000000000001', 'a212b80a-f7b1-4e83-8809-9c9f47de96c6', '9ba0b0d9-0b5c-53af-9a2e-b04dfc85f1bc', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-03-11', '2026-05-10', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('2ce7fe92-d64b-5ad4-9402-d92b20bf3f9b', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'ed020202-0000-4000-8000-000000000002', 'bf193f43-4915-4cf9-9861-fe3298bc527b', '26735cb8-3969-516c-b013-6a83304f38ed', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-06-02', '2026-08-01', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('7e5560c6-37f3-5f83-8b76-7837929e7427', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'ed020202-0000-4000-8000-000000000002', '507b995d-c1ea-4e64-973e-297e0a94ce9f', '3cd185ab-c340-59ad-8fe1-c164bd43ec51', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-05-30', '2026-07-29', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('4b57a262-0f24-589a-ae95-f158bff8721a', 'd7eb5e93-23e3-4038-9de7-1e4500f70ad3', 'ed010101-0000-4000-8000-000000000001', '50e04f66-1d7e-4fbe-ae74-40db729e5c81', '76a7dc17-b084-5146-a6a7-8e4f64e65a9a', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-03-04', '2026-05-03', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('5e13b850-7faa-5b09-a6df-9df3c15cedf2', '03def804-aabb-49fc-be71-86babf798938', 'ed010101-0000-4000-8000-000000000001', 'a3fbacc9-aa44-4376-b844-198dae0b3b08', '68599803-f1e5-5d31-ae6f-f7c3adbf5d04', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-04-28', '2026-06-27', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('4316309a-6884-5882-ad87-1490a604cf2b', '03def804-aabb-49fc-be71-86babf798938', 'ed010101-0000-4000-8000-000000000001', 'a4975b14-36d6-4774-85cf-174866154006', '26735cb8-3969-516c-b013-6a83304f38ed', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-05-30', '2026-07-29', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('2f2a82af-ea4f-5936-afe7-8a4bc285238a', '03def804-aabb-49fc-be71-86babf798938', 'ed020202-0000-4000-8000-000000000002', 'd24832fc-05e6-4bd8-84e3-93c4a4bf7694', '68599803-f1e5-5d31-ae6f-f7c3adbf5d04', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-06-04', '2026-08-03', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('d8ed3d34-1f76-5331-ac40-446cc2a0a287', 'edb38444-3105-4d3e-88e7-395e6df54383', 'ed010101-0000-4000-8000-000000000001', '52298d12-da3c-4862-9b81-003a61da7636', '8321e7cc-ecfe-5966-a67b-13fcb58e1d5b', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-04-19', '2026-06-18', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('6a582f61-925a-58f2-8771-795903986f24', 'edb38444-3105-4d3e-88e7-395e6df54383', 'ed010101-0000-4000-8000-000000000001', '108ec811-3ef3-4d92-9a1b-35c8132b25d7', '68599803-f1e5-5d31-ae6f-f7c3adbf5d04', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-02-25', '2026-04-26', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('e941f888-41bc-5590-9243-5a4daa5fc6bc', 'c2c3ce21-8658-4f6e-a406-deaeec0a6ab5', 'ed010101-0000-4000-8000-000000000001', 'd76c7e6c-494c-4df0-93c7-d3bd16c0fb3c', '5a673a9d-0ead-5527-a03d-f9f908da4fdd', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-03-02', '2026-05-01', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('3c7996fd-ce97-594a-a774-55cb2dc29d96', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'ed010101-0000-4000-8000-000000000001', 'da736dbe-a47b-47ac-b96f-0273b3466da5', '8321e7cc-ecfe-5966-a67b-13fcb58e1d5b', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-04-13', '2026-06-12', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('84fdfd7b-b030-576a-bd58-12c81a552838', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'ed010101-0000-4000-8000-000000000001', '76a01bce-4c62-40b0-934c-0730c4299d51', '5a673a9d-0ead-5527-a03d-f9f908da4fdd', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-05-23', '2026-07-22', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('cdb62c81-c65f-583d-a8ce-291c532f6db2', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'ed010101-0000-4000-8000-000000000001', 'c6488526-253e-4a67-9536-9efd6409d37a', '68599803-f1e5-5d31-ae6f-f7c3adbf5d04', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-03-30', '2026-05-29', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('494ad54c-0b93-57cc-a3ce-d134d6c813a9', '68ed6428-16f9-4c4a-9fde-4be821b6eb75', 'ed020202-0000-4000-8000-000000000002', '2739b4d4-c6d2-47d2-947d-fd1b65bdbf83', '68599803-f1e5-5d31-ae6f-f7c3adbf5d04', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-07-18', '2026-09-16', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('cbacb178-ab3f-585f-b63c-60a5afd5257d', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'ed020202-0000-4000-8000-000000000002', 'cd5c014b-5e7f-41ae-b6fb-22688b64c5b3', '8321e7cc-ecfe-5966-a67b-13fcb58e1d5b', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-03-09', '2026-05-08', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('85a7c9cc-0366-54f5-8160-020e43da59ce', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'ed020202-0000-4000-8000-000000000002', 'e2087b73-5bc2-41b4-98c7-411cb6b89300', '9ba0b0d9-0b5c-53af-9a2e-b04dfc85f1bc', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-06-30', '2026-08-29', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('7f344acd-0853-5829-89ba-76520d8a8eb5', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'ed020202-0000-4000-8000-000000000002', '7c27bb9d-e6c4-499b-a52b-9c278101d0eb', '3cd185ab-c340-59ad-8fe1-c164bd43ec51', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-03-31', '2026-05-30', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('64557980-bde3-5df2-97b0-8e811d9de5dd', 'cda3667c-fa17-4e39-b552-ceca13750eab', 'ed020202-0000-4000-8000-000000000002', 'ce7dd4aa-5f13-4a30-9100-5aeb9b60816a', '8321e7cc-ecfe-5966-a67b-13fcb58e1d5b', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-07-10', '2026-09-08', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('7fbf1110-0809-5be3-aa32-54b7df54a5a2', 'cda3667c-fa17-4e39-b552-ceca13750eab', 'ed020202-0000-4000-8000-000000000002', '00490143-106d-4ccb-a29e-b32ac464a7b5', '9ba0b0d9-0b5c-53af-9a2e-b04dfc85f1bc', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-02-07', '2026-04-08', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('f9bc1fad-dcbb-57e4-b973-5c4aec715a26', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'ed020202-0000-4000-8000-000000000002', 'ea98385b-a396-40d2-98e4-aa188ea50886', '9ba0b0d9-0b5c-53af-9a2e-b04dfc85f1bc', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-05-19', '2026-07-18', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('8007f9a1-f4f1-5b16-8487-3570f17c1916', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'ed020202-0000-4000-8000-000000000002', '9404ae72-d2b5-4140-bb1c-06f5b3b98730', '26735cb8-3969-516c-b013-6a83304f38ed', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-04-11', '2026-06-10', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('f85a74cc-2f15-58c9-bdf8-b7f2ee36aa4a', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'ed020202-0000-4000-8000-000000000002', 'd899b1cb-0cd8-4295-81cd-0bd246f2c0ac', '3cd185ab-c340-59ad-8fe1-c164bd43ec51', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-07-10', '2026-09-08', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('fb058b79-dd60-5fc4-8e5e-b9bd287780da', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', 'ed020202-0000-4000-8000-000000000002', '747e15a2-50b5-4126-8862-9653d290467d', '68599803-f1e5-5d31-ae6f-f7c3adbf5d04', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-02-23', '2026-04-24', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('1e29d96a-811f-56a1-9260-d0e9ce9734e3', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', 'ed010101-0000-4000-8000-000000000001', '9c86a4b9-573d-4034-bc1f-61cd3aa3b0b7', '5a673a9d-0ead-5527-a03d-f9f908da4fdd', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-02-06', '2026-04-07', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('c433178d-3a2e-548a-8b6a-1706aac62267', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', 'ed020202-0000-4000-8000-000000000002', '27c95eab-7bd4-43b9-b094-e0787459a7ff', '76a7dc17-b084-5146-a6a7-8e4f64e65a9a', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-05-24', '2026-07-23', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('b017b835-9e6f-5a71-bf93-ebb4c69e6a67', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', 'ed020202-0000-4000-8000-000000000002', '5bf17b07-76cc-4033-8ade-25bae1e8b619', '26735cb8-3969-516c-b013-6a83304f38ed', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-02-12', '2026-04-13', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('4f54c1b6-8935-5ddf-a29d-e2d5276472be', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', 'ed010101-0000-4000-8000-000000000001', '18df8c69-314b-4b98-8ca2-69251439fa48', '76a7dc17-b084-5146-a6a7-8e4f64e65a9a', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-05-25', '2026-07-24', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('b316d718-58b2-58b6-b197-b1b02f799bb7', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', 'ed020202-0000-4000-8000-000000000002', '6dc9caae-dea3-4373-9506-23306e4cd155', '8321e7cc-ecfe-5966-a67b-13fcb58e1d5b', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-06-02', '2026-08-01', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('a75f7152-18ac-5bc7-9605-fc183eb8fe7f', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', 'ed010101-0000-4000-8000-000000000001', '581f9947-17f0-4993-ad4f-c33d4b559231', '3cd185ab-c340-59ad-8fe1-c164bd43ec51', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-04-06', '2026-06-05', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('ad3bd39b-0a95-5557-af8f-35527f8be9c2', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', 'ed010101-0000-4000-8000-000000000001', '3bccb128-67fb-4a88-b38b-d40f8eaee608', '3cd185ab-c340-59ad-8fe1-c164bd43ec51', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-07-21', '2026-09-19', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('4f9fe457-714d-5493-b416-41b50e3b07f4', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', 'ed010101-0000-4000-8000-000000000001', '2d2ec51d-11be-4bf7-a5f3-ea4b34e56c2d', '3cd185ab-c340-59ad-8fe1-c164bd43ec51', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-06-22', '2026-08-21', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('361acec2-74d6-559c-a4fd-825fc97e153c', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'ed020202-0000-4000-8000-000000000002', 'cd7146f9-ee1e-4239-9280-b9782f641c74', '9ba0b0d9-0b5c-53af-9a2e-b04dfc85f1bc', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-02-21', '2026-04-22', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('d009ce7d-37e8-5e16-9635-0322560f0f3c', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'ed010101-0000-4000-8000-000000000001', 'bf13415f-ed1c-4375-9c98-6e417bd211f7', '8321e7cc-ecfe-5966-a67b-13fcb58e1d5b', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-02-28', '2026-04-29', 'completed')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.prescriptions (id, patient_id, doctor_id, medical_record_id, medication_id, dosage, frequency, route, duration, start_date, end_date, status)
VALUES ('ecb062fa-0c9f-5750-93ea-870536dc93c4', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'ed010101-0000-4000-8000-000000000001', 'ce537615-a054-4cbc-9a67-f4949fd22389', '76a7dc17-b084-5146-a6a7-8e4f64e65a9a', 'Standard dose as indicated', 'Once daily', 'Oral', '30 days', '2026-04-24', '2026-06-23', 'completed')
ON CONFLICT (id) DO NOTHING;

-- 8. Clinical Allergies
INSERT INTO clinical.allergies (id, patient_id, allergen, allergen_type, severity, reaction, status, recorded_at)
VALUES ('01dfaf2e-60df-57ad-bc6e-26cbf1113d0f', 'c6f49b9e-50da-4d74-a926-b5eb8dd3f720', 'Allergy to penicillin', 'drug', 'severe', 'Hives and pruritus', 'active', '2023-11-19 09:00:00+05:30')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.allergies (id, patient_id, allergen, allergen_type, severity, reaction, status, recorded_at)
VALUES ('05a67945-9b67-5eef-838b-7d7a1ee43fcb', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'Allergy to cephalosporin', 'drug', 'moderate', 'Urticaria', 'active', '2024-12-13 09:00:00+05:30')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.allergies (id, patient_id, allergen, allergen_type, severity, reaction, status, recorded_at)
VALUES ('2159d539-e35e-525d-89a8-f73d6daaf28f', 'edb38444-3105-4d3e-88e7-395e6df54383', 'Allergy to penicillin', 'drug', 'severe', 'Hives and pruritus', 'active', '2024-02-14 09:00:00+05:30')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.allergies (id, patient_id, allergen, allergen_type, severity, reaction, status, recorded_at)
VALUES ('47a9b1f7-681f-5c7d-8488-ff7cdc9a7250', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'Allergy to aspirin', 'drug', 'severe', 'Bronchospasm', 'active', '2024-10-30 09:00:00+05:30')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.allergies (id, patient_id, allergen, allergen_type, severity, reaction, status, recorded_at)
VALUES ('71a6b5c6-2339-5aad-bc6e-ea550c0851f2', '68ed6428-16f9-4c4a-9fde-4be821b6eb75', 'Allergy to sulfonamides', 'drug', 'moderate', 'Erythematous rash', 'active', '2023-09-28 09:00:00+05:30')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.allergies (id, patient_id, allergen, allergen_type, severity, reaction, status, recorded_at)
VALUES ('408fbfde-40cd-5fd6-88ba-f9d998426003', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', 'Allergy to sulfonamides', 'drug', 'moderate', 'Erythematous rash', 'active', '2024-08-22 09:00:00+05:30')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.allergies (id, patient_id, allergen, allergen_type, severity, reaction, status, recorded_at)
VALUES ('dbf22607-30ba-53a0-8f5b-ddc039e763a8', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', 'Allergy to sulfonamides', 'drug', 'moderate', 'Erythematous rash', 'active', '2023-04-17 09:00:00+05:30')
ON CONFLICT (id) DO NOTHING;

-- 9. Clinical Vitals
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('d8b38f44-6ef0-5490-bb2b-e957dcb52ff4', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', 'b74a3037-7e5d-4667-92b3-0ed3579b94f2', 36.8, 72, 19, 127, 70, 98.0, 65.3, 167.7, '2026-03-22T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('86fc4617-b10d-531a-b098-ac8255b59a67', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', '06e99315-4c5e-4592-b5ad-f4df6134c30c', 36.8, 67, 18, 117, 82, 98.0, 78.3, 163.8, '2026-04-29T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('98e9b23b-7539-53d0-9597-a024540b39f2', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', '9541b3b9-d9e7-4c0e-826d-e9ae7a91ec79', 36.8, 91, 19, 134, 78, 98.0, 61.0, 180.0, '2026-08-16T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('7bd52698-8093-52e0-80c1-c5959acaec4f', 'dc78fbee-2325-43e3-947f-bd9f5e203222', 'ad1c9b08-6241-48c9-b73c-19755acaf934', 36.8, 77, 19, 126, 74, 98.0, 64.7, 171.8, '2026-07-17T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('205a283d-1963-5e5b-a2c7-5c04e5670425', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'a8f83bc6-8251-4a36-a8db-403863580577', 36.8, 91, 14, 137, 75, 98.0, 87.4, 183.6, '2026-06-17T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('0a8c3427-654b-5c6c-b75e-b3c26dd6f6c8', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'e3b3cd3b-75a9-4da8-8c82-b28c36626ac9', 36.8, 62, 18, 144, 86, 98.0, 55.7, 164.7, '2026-07-13T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('d1a46968-6838-5b30-a2a7-f6b12c459e5b', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', '6da55dca-29fa-4c92-840c-9b32dab6e59f', 36.8, 70, 19, 144, 74, 98.0, 75.3, 169.3, '2026-04-02T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('6fe97893-38f1-54bd-b51d-15e198185096', 'c6f49b9e-50da-4d74-a926-b5eb8dd3f720', 'edddaee0-3a70-42f2-895d-56a8af61cb0a', 36.8, 93, 15, 125, 78, 98.0, 81.8, 171.2, '2026-02-17T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('900ccc43-ddb4-5363-bb38-e30ba781db6a', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', 'bb66dd06-f01d-4a4a-a4ef-06eff1a389c1', 36.8, 62, 14, 116, 71, 98.0, 86.4, 182.8, '2026-05-29T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('3fda9c8a-e4de-5915-81f5-777cac9c5144', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', '35ed15d2-4523-44a3-802f-6ef481eb53af', 36.8, 89, 19, 139, 79, 98.0, 91.8, 183.7, '2026-03-14T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('24e4c669-007c-5320-9367-69233a84c50d', '825730f4-a6b2-4ffd-8046-62655b7fae02', '26eac6c8-2a31-4f43-8a1c-89b168a26254', 36.8, 78, 15, 143, 80, 98.0, 66.6, 175.1, '2026-04-04T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('7e3741b3-54f5-522e-b2c1-a40c469dc6ca', '825730f4-a6b2-4ffd-8046-62655b7fae02', '9eb30c7a-0c77-40ca-a43d-c760ae5918ee', 36.8, 75, 18, 114, 87, 98.0, 89.5, 163.0, '2026-02-02T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('9d4c43a6-a0ee-545f-9f02-f757f78da1b4', '825730f4-a6b2-4ffd-8046-62655b7fae02', 'dc470221-0606-4f67-9f65-d4c2a74df331', 36.8, 78, 14, 116, 74, 98.0, 82.5, 181.7, '2026-07-06T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('1fc6cfab-c99b-5f4e-b48f-3856e07467df', 'f7c10697-f927-4115-8502-6d80cc871840', '8371c159-8a1c-40df-8b6b-f632e0ee6c38', 36.8, 71, 17, 133, 88, 98.0, 66.4, 158.8, '2026-02-28T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('2fd70226-63b9-5dc9-a294-871b616585fb', '3b5db988-4582-4982-958d-825c6b90327b', '46bb9ff8-ed3e-413b-969c-fb3e8792de15', 36.8, 91, 16, 124, 76, 98.0, 84.4, 164.2, '2026-03-12T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('73576286-5d8c-5c9d-95f5-83b9f30e1eeb', '3b5db988-4582-4982-958d-825c6b90327b', '69f6aa25-ff28-49c6-815b-814a2cf08dcf', 36.8, 63, 14, 144, 80, 98.0, 64.7, 181.3, '2026-08-16T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('def156ea-42ed-5e31-a3af-209611351dbc', '55f55c34-c260-4d1b-925b-d2c0dd406e74', '7c7ed735-7586-453d-a3b1-ca858aa58b4b', 36.8, 87, 19, 136, 80, 98.0, 59.7, 163.9, '2026-03-03T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('47b94601-628e-5993-8759-f50ad36aba34', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'b3e67d18-601b-48af-9592-8505ebdca025', 36.8, 82, 17, 137, 88, 98.0, 80.0, 168.3, '2026-05-14T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('014dcbf2-2342-5a17-825f-424a48cc7c54', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'be48ab8d-52ab-4f93-8a10-f1adc3708e23', 36.8, 74, 15, 129, 77, 98.0, 64.1, 155.7, '2026-04-13T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('27254357-0fcb-59d3-b35c-9a6ec9925ab5', 'ab58ef7b-3175-4ae1-aeca-ab84a8deb661', '5d745693-8338-429d-b240-c43e0c4456cf', 36.8, 94, 17, 130, 84, 98.0, 75.3, 179.9, '2026-08-24T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('a9ffac8e-a4d1-5b90-9880-9546d6c337e8', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'a212b80a-f7b1-4e83-8809-9c9f47de96c6', 36.8, 91, 17, 131, 87, 98.0, 85.8, 156.9, '2026-03-11T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('f451050f-0b7d-5fab-84cf-3ce0ce926856', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'bf193f43-4915-4cf9-9861-fe3298bc527b', 36.8, 76, 17, 136, 87, 98.0, 71.1, 161.6, '2026-06-02T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('29c2dcb7-3b3a-5a40-8cbf-8b282fe3c0be', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', '507b995d-c1ea-4e64-973e-297e0a94ce9f', 36.8, 63, 14, 135, 88, 98.0, 60.0, 174.3, '2026-05-30T11:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('0851c36d-49d6-54bd-bcca-84998106f66f', 'd7eb5e93-23e3-4038-9de7-1e4500f70ad3', '50e04f66-1d7e-4fbe-ae74-40db729e5c81', 36.8, 85, 15, 139, 78, 98.0, 90.7, 173.2, '2026-03-04T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('733d3982-8e1e-5c1b-8d7a-60c649a9f022', '03def804-aabb-49fc-be71-86babf798938', 'a3fbacc9-aa44-4376-b844-198dae0b3b08', 36.8, 91, 19, 137, 81, 98.0, 61.5, 159.6, '2026-04-28T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('f118e0c4-8f68-5edb-8138-2640c47b9dcc', '03def804-aabb-49fc-be71-86babf798938', 'a4975b14-36d6-4774-85cf-174866154006', 36.8, 79, 17, 125, 72, 98.0, 72.2, 162.3, '2026-05-30T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('1384c023-97ec-58cc-a7ca-bf4185a97cdd', '03def804-aabb-49fc-be71-86babf798938', 'd24832fc-05e6-4bd8-84e3-93c4a4bf7694', 36.8, 79, 18, 127, 89, 98.0, 90.1, 155.3, '2026-06-04T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('a089ea83-ad1a-55ab-b2c7-a5d2eb9e43b5', 'edb38444-3105-4d3e-88e7-395e6df54383', '52298d12-da3c-4862-9b81-003a61da7636', 36.8, 69, 19, 122, 80, 98.0, 83.2, 171.1, '2026-04-19T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('f237119f-e321-5530-9efd-c3d3220d72c2', 'edb38444-3105-4d3e-88e7-395e6df54383', '108ec811-3ef3-4d92-9a1b-35c8132b25d7', 36.8, 62, 19, 121, 79, 98.0, 65.1, 171.0, '2026-02-25T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('1581f698-4ee3-547c-8441-bdd897417038', 'c2c3ce21-8658-4f6e-a406-deaeec0a6ab5', 'd76c7e6c-494c-4df0-93c7-d3bd16c0fb3c', 36.8, 86, 17, 124, 86, 98.0, 66.0, 182.3, '2026-03-02T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('9d3244e4-cf43-58e2-bf7e-6bb012092451', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'da736dbe-a47b-47ac-b96f-0273b3466da5', 36.8, 69, 18, 122, 83, 98.0, 60.5, 161.7, '2026-04-13T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('c586eebc-05d1-5e4b-a29f-b2f670ef447e', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', '76a01bce-4c62-40b0-934c-0730c4299d51', 36.8, 94, 18, 135, 78, 98.0, 58.0, 169.8, '2026-05-23T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('31ea8c75-3709-5d57-aaa0-0dbbda2ac502', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'c6488526-253e-4a67-9536-9efd6409d37a', 36.8, 95, 19, 121, 85, 98.0, 65.3, 168.3, '2026-03-30T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('bee8bfc8-b3c9-51a3-8f0e-a09b6f64bb3e', '68ed6428-16f9-4c4a-9fde-4be821b6eb75', '2739b4d4-c6d2-47d2-947d-fd1b65bdbf83', 36.8, 93, 19, 143, 81, 98.0, 56.9, 168.3, '2026-07-18T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('b85d373a-9916-5940-a3d5-7e52a2c11109', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'cd5c014b-5e7f-41ae-b6fb-22688b64c5b3', 36.8, 79, 20, 118, 72, 98.0, 70.4, 178.7, '2026-03-09T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('4ccf11ab-2547-5ac4-ba1c-0e92919abed4', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'e2087b73-5bc2-41b4-98c7-411cb6b89300', 36.8, 83, 18, 140, 81, 98.0, 69.0, 177.9, '2026-06-30T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('dd2c98f5-4e26-53bb-b42d-750003ece146', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', '7c27bb9d-e6c4-499b-a52b-9c278101d0eb', 36.8, 86, 19, 140, 82, 98.0, 79.1, 178.8, '2026-03-31T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('1b1f872e-09f0-512c-adf2-7496b6e980b8', 'cda3667c-fa17-4e39-b552-ceca13750eab', 'ce7dd4aa-5f13-4a30-9100-5aeb9b60816a', 36.8, 80, 15, 114, 77, 98.0, 71.1, 177.4, '2026-07-10T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('858190d9-8925-5609-9eab-6bc3e7e055c5', 'cda3667c-fa17-4e39-b552-ceca13750eab', '00490143-106d-4ccb-a29e-b32ac464a7b5', 36.8, 89, 15, 132, 81, 98.0, 70.2, 162.3, '2026-02-07T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('1e36a28b-4c49-5214-8847-d03237828116', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'ea98385b-a396-40d2-98e4-aa188ea50886', 36.8, 68, 15, 134, 85, 98.0, 68.3, 166.4, '2026-05-19T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('b62d72d1-f682-50ff-bbfa-55d2931e14c1', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', '9404ae72-d2b5-4140-bb1c-06f5b3b98730', 36.8, 76, 18, 141, 79, 98.0, 63.1, 179.1, '2026-04-11T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('e00bf14f-c0a3-52c1-bb73-b67159922dff', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'd899b1cb-0cd8-4295-81cd-0bd246f2c0ac', 36.8, 85, 19, 112, 88, 98.0, 88.7, 158.9, '2026-07-10T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('746c5c3b-3d9b-571e-a6e8-df9b1b26dca5', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', '747e15a2-50b5-4126-8862-9653d290467d', 36.8, 85, 19, 117, 84, 98.0, 64.7, 177.5, '2026-02-23T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('3dc6eb54-7c72-5bbb-ab62-27cebd7db7c5', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', '9c86a4b9-573d-4034-bc1f-61cd3aa3b0b7', 36.8, 91, 19, 114, 90, 98.0, 70.1, 164.1, '2026-02-06T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('15650176-d1fe-56dc-9c22-d45ddf435f57', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', '27c95eab-7bd4-43b9-b094-e0787459a7ff', 36.8, 84, 14, 133, 87, 98.0, 62.0, 166.9, '2026-05-24T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('0685e00f-46e4-5ffd-a1e5-bb22904457f0', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', '5bf17b07-76cc-4033-8ade-25bae1e8b619', 36.8, 75, 18, 123, 72, 98.0, 87.2, 161.5, '2026-02-12T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('db1c2ae3-2155-59f1-9f05-196c8f58a1c3', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', '18df8c69-314b-4b98-8ca2-69251439fa48', 36.8, 76, 18, 138, 86, 98.0, 84.0, 156.3, '2026-05-25T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('d2ddab95-d38f-5364-b337-eee8fa7f9ca1', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', '6dc9caae-dea3-4373-9506-23306e4cd155', 36.8, 67, 16, 138, 72, 98.0, 57.4, 173.2, '2026-06-02T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('168ff0dc-ba51-5b23-9e30-571f3af82456', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '581f9947-17f0-4993-ad4f-c33d4b559231', 36.8, 67, 17, 115, 72, 98.0, 82.3, 157.9, '2026-04-06T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('4e188fa3-8625-517c-a98c-d36ea08d8a4d', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '3bccb128-67fb-4a88-b38b-d40f8eaee608', 36.8, 80, 18, 137, 71, 98.0, 58.8, 164.4, '2026-07-21T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('e64a3323-98b5-5f8b-80cb-c4f6f80137bc', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '2d2ec51d-11be-4bf7-a5f3-ea4b34e56c2d', 36.8, 63, 18, 124, 83, 98.0, 85.7, 182.9, '2026-06-22T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('88386d54-9fec-518a-89a2-4f3b54dc50c7', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'cd7146f9-ee1e-4239-9280-b9782f641c74', 36.8, 79, 17, 113, 72, 98.0, 73.0, 174.9, '2026-02-21T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('3c24fe02-1c19-51e2-a21a-0d6a2726a15c', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'bf13415f-ed1c-4375-9c98-6e417bd211f7', 36.8, 76, 17, 129, 71, 98.0, 57.0, 184.5, '2026-02-28T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.vitals (id, patient_id, medical_record_id, temperature, heart_rate, respiratory_rate, systolic_bp, diastolic_bp, oxygen_saturation, weight, height, recorded_at, recorded_by)
VALUES ('51be8fd6-a607-5700-9377-f24597d25c3a', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'ce537615-a054-4cbc-9a67-f4949fd22389', 36.8, 70, 17, 137, 75, 98.0, 63.5, 171.0, '2026-04-24T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;

-- 10. Clinical Lab Results
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('85e78ca6-c1a3-5fa3-b12f-d399775b0514', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', 'b74a3037-7e5d-4667-92b3-0ed3579b94f2', 'Fasting Blood Glucose', '1558-6', '96.8', 96.8, 'mg/dL', FALSE, 'completed', '2026-03-22T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('1a1cb83d-b9db-573e-a289-31139a23347a', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', 'b74a3037-7e5d-4667-92b3-0ed3579b94f2', 'Hemoglobin A1c', '4548-4', '7.2', 7.2, '%', FALSE, 'completed', '2026-03-22T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('01d611c8-f1eb-57dd-8611-ba0139421ee1', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', 'b74a3037-7e5d-4667-92b3-0ed3579b94f2', 'Total Cholesterol', '2093-3', '168.2', 168.2, 'mg/dL', FALSE, 'completed', '2026-03-22T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('42f4fb93-7ec7-5886-8ad6-8ab6b2fd8615', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', 'b74a3037-7e5d-4667-92b3-0ed3579b94f2', 'Serum Creatinine', '2160-0', '0.89', 0.89, 'mg/dL', FALSE, 'completed', '2026-03-22T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('98a6dbaa-9e21-525d-b9b4-662e58e8a227', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', '06e99315-4c5e-4592-b5ad-f4df6134c30c', 'Fasting Blood Glucose', '1558-6', '133.7', 133.7, 'mg/dL', FALSE, 'completed', '2026-04-29T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('4b17ebaa-597b-5b4e-baf8-4ad784b89141', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', '06e99315-4c5e-4592-b5ad-f4df6134c30c', 'Hemoglobin A1c', '4548-4', '6.1', 6.1, '%', FALSE, 'completed', '2026-04-29T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('a8e03859-a8d2-50f6-8f35-6e452e294ece', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', '06e99315-4c5e-4592-b5ad-f4df6134c30c', 'Total Cholesterol', '2093-3', '175.4', 175.4, 'mg/dL', FALSE, 'completed', '2026-04-29T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('89abd7dd-252c-5d21-a748-4f97e884d302', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', '06e99315-4c5e-4592-b5ad-f4df6134c30c', 'Serum Creatinine', '2160-0', '0.73', 0.73, 'mg/dL', FALSE, 'completed', '2026-04-29T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('0bea58c0-cee7-59bf-85dd-eacb2c199556', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', '9541b3b9-d9e7-4c0e-826d-e9ae7a91ec79', 'Fasting Blood Glucose', '1558-6', '104.5', 104.5, 'mg/dL', FALSE, 'completed', '2026-08-16T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('49800a4d-996d-5c38-85d9-a2ec45310f25', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', '9541b3b9-d9e7-4c0e-826d-e9ae7a91ec79', 'Hemoglobin A1c', '4548-4', '6.9', 6.9, '%', FALSE, 'completed', '2026-08-16T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('f094ae5c-a4da-5255-91f6-cd5de15d669a', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', '9541b3b9-d9e7-4c0e-826d-e9ae7a91ec79', 'Total Cholesterol', '2093-3', '216.1', 216.1, 'mg/dL', FALSE, 'completed', '2026-08-16T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('f390f7d2-ced0-5f5c-9771-657111db54f7', '3cf9fec0-0ea1-4583-8cac-0f10a4bec59c', '9541b3b9-d9e7-4c0e-826d-e9ae7a91ec79', 'Serum Creatinine', '2160-0', '1.04', 1.04, 'mg/dL', FALSE, 'completed', '2026-08-16T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('c9258258-3861-5270-9370-f6c5d8dd063a', 'dc78fbee-2325-43e3-947f-bd9f5e203222', 'ad1c9b08-6241-48c9-b73c-19755acaf934', 'Fasting Blood Glucose', '1558-6', '117.2', 117.2, 'mg/dL', FALSE, 'completed', '2026-07-17T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('4ea40902-a451-5bc1-a92e-61f41f2599eb', 'dc78fbee-2325-43e3-947f-bd9f5e203222', 'ad1c9b08-6241-48c9-b73c-19755acaf934', 'Hemoglobin A1c', '4548-4', '7.5', 7.5, '%', FALSE, 'completed', '2026-07-17T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('f3b9804e-e8b9-5d9d-b288-0d8d4730a436', 'dc78fbee-2325-43e3-947f-bd9f5e203222', 'ad1c9b08-6241-48c9-b73c-19755acaf934', 'Total Cholesterol', '2093-3', '192.0', 192.0, 'mg/dL', FALSE, 'completed', '2026-07-17T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('849a1cb5-cbaa-5bbc-b4df-895f19ff6e4b', 'dc78fbee-2325-43e3-947f-bd9f5e203222', 'ad1c9b08-6241-48c9-b73c-19755acaf934', 'Serum Creatinine', '2160-0', '0.81', 0.81, 'mg/dL', FALSE, 'completed', '2026-07-17T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('e538b947-6a0c-5c76-a353-b9c81ad73244', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'a8f83bc6-8251-4a36-a8db-403863580577', 'Fasting Blood Glucose', '1558-6', '99.5', 99.5, 'mg/dL', FALSE, 'completed', '2026-06-17T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('7c8c02fc-9781-5758-af21-2fcdb660ed82', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'a8f83bc6-8251-4a36-a8db-403863580577', 'Hemoglobin A1c', '4548-4', '6.5', 6.5, '%', FALSE, 'completed', '2026-06-17T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('761c2296-fd0e-57c2-9345-7cc1aec48ce7', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'a8f83bc6-8251-4a36-a8db-403863580577', 'Total Cholesterol', '2093-3', '174.3', 174.3, 'mg/dL', FALSE, 'completed', '2026-06-17T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('ff9369fe-5992-5c51-a341-b58873f41e07', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'a8f83bc6-8251-4a36-a8db-403863580577', 'Serum Creatinine', '2160-0', '1.16', 1.16, 'mg/dL', FALSE, 'completed', '2026-06-17T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('40707e65-091a-53b2-906b-e1eb01d82287', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'e3b3cd3b-75a9-4da8-8c82-b28c36626ac9', 'Fasting Blood Glucose', '1558-6', '136.1', 136.1, 'mg/dL', FALSE, 'completed', '2026-07-13T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('30784bba-2e7f-5576-9cf7-d0a03737ed51', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'e3b3cd3b-75a9-4da8-8c82-b28c36626ac9', 'Hemoglobin A1c', '4548-4', '7.5', 7.5, '%', FALSE, 'completed', '2026-07-13T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('1e41abd9-e3bd-505c-b377-54f3831a08ba', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'e3b3cd3b-75a9-4da8-8c82-b28c36626ac9', 'Total Cholesterol', '2093-3', '226.5', 226.5, 'mg/dL', FALSE, 'completed', '2026-07-13T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('7dca6788-f78b-5d5b-83fd-476808a2efbf', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', 'e3b3cd3b-75a9-4da8-8c82-b28c36626ac9', 'Serum Creatinine', '2160-0', '0.85', 0.85, 'mg/dL', FALSE, 'completed', '2026-07-13T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('9c7e1323-b0c4-5e16-ad03-6b0bce6be695', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', '6da55dca-29fa-4c92-840c-9b32dab6e59f', 'Fasting Blood Glucose', '1558-6', '99.6', 99.6, 'mg/dL', FALSE, 'completed', '2026-04-02T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('9ea43add-7108-599d-a322-c60f8ce95ffa', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', '6da55dca-29fa-4c92-840c-9b32dab6e59f', 'Hemoglobin A1c', '4548-4', '7.5', 7.5, '%', FALSE, 'completed', '2026-04-02T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('23b305ed-4851-51b8-8f79-ce958f86db28', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', '6da55dca-29fa-4c92-840c-9b32dab6e59f', 'Total Cholesterol', '2093-3', '193.9', 193.9, 'mg/dL', FALSE, 'completed', '2026-04-02T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('b27c94ae-e26d-50a6-af0a-ab9a3130d305', '7746de99-0445-4aa5-80bc-5b82e1a8ab83', '6da55dca-29fa-4c92-840c-9b32dab6e59f', 'Serum Creatinine', '2160-0', '0.81', 0.81, 'mg/dL', FALSE, 'completed', '2026-04-02T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('d2cb81aa-9450-5f08-bf26-5a75ecb9f406', 'c6f49b9e-50da-4d74-a926-b5eb8dd3f720', 'edddaee0-3a70-42f2-895d-56a8af61cb0a', 'Fasting Blood Glucose', '1558-6', '133.5', 133.5, 'mg/dL', FALSE, 'completed', '2026-02-17T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('2e189906-9251-5448-8af3-1fd6fcc752a0', 'c6f49b9e-50da-4d74-a926-b5eb8dd3f720', 'edddaee0-3a70-42f2-895d-56a8af61cb0a', 'Hemoglobin A1c', '4548-4', '6.7', 6.7, '%', FALSE, 'completed', '2026-02-17T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('9901156c-24e4-529a-927c-436a17077637', 'c6f49b9e-50da-4d74-a926-b5eb8dd3f720', 'edddaee0-3a70-42f2-895d-56a8af61cb0a', 'Total Cholesterol', '2093-3', '179.4', 179.4, 'mg/dL', FALSE, 'completed', '2026-02-17T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('a510b08a-e25f-52d7-99bc-23bd4780d029', 'c6f49b9e-50da-4d74-a926-b5eb8dd3f720', 'edddaee0-3a70-42f2-895d-56a8af61cb0a', 'Serum Creatinine', '2160-0', '0.94', 0.94, 'mg/dL', FALSE, 'completed', '2026-02-17T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('b96bfa6a-4132-5a66-b768-34b11e0b0618', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', 'bb66dd06-f01d-4a4a-a4ef-06eff1a389c1', 'Fasting Blood Glucose', '1558-6', '94.1', 94.1, 'mg/dL', FALSE, 'completed', '2026-05-29T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('b4f6586b-6f53-5381-b7ea-34a09cb10e5c', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', 'bb66dd06-f01d-4a4a-a4ef-06eff1a389c1', 'Hemoglobin A1c', '4548-4', '6.5', 6.5, '%', FALSE, 'completed', '2026-05-29T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('ce132799-dbb0-528e-9887-60f0d82d0c13', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', 'bb66dd06-f01d-4a4a-a4ef-06eff1a389c1', 'Total Cholesterol', '2093-3', '177.1', 177.1, 'mg/dL', FALSE, 'completed', '2026-05-29T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('4b193530-e04c-5baf-8f92-033d799c06af', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', 'bb66dd06-f01d-4a4a-a4ef-06eff1a389c1', 'Serum Creatinine', '2160-0', '0.9', 0.9, 'mg/dL', FALSE, 'completed', '2026-05-29T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('9b54a9c7-a019-5b04-96cb-97ed74fa6793', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', '35ed15d2-4523-44a3-802f-6ef481eb53af', 'Fasting Blood Glucose', '1558-6', '115.6', 115.6, 'mg/dL', FALSE, 'completed', '2026-03-14T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('527755ca-04b5-56f0-a030-b439a9c78988', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', '35ed15d2-4523-44a3-802f-6ef481eb53af', 'Hemoglobin A1c', '4548-4', '7.1', 7.1, '%', FALSE, 'completed', '2026-03-14T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('54fb7e55-7132-5e31-8c3d-3f20ea7a4812', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', '35ed15d2-4523-44a3-802f-6ef481eb53af', 'Total Cholesterol', '2093-3', '172.4', 172.4, 'mg/dL', FALSE, 'completed', '2026-03-14T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('e53cfcaa-cb10-5883-a552-3abb0a22d8f4', 'acb51b2d-bdb4-45ef-9491-cee62797a4b9', '35ed15d2-4523-44a3-802f-6ef481eb53af', 'Serum Creatinine', '2160-0', '0.85', 0.85, 'mg/dL', FALSE, 'completed', '2026-03-14T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('cc93afeb-1e3f-5c6d-afca-c2784db22aca', '825730f4-a6b2-4ffd-8046-62655b7fae02', '26eac6c8-2a31-4f43-8a1c-89b168a26254', 'Fasting Blood Glucose', '1558-6', '99.6', 99.6, 'mg/dL', FALSE, 'completed', '2026-04-04T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('da91aa8d-67cd-5067-8373-2ab9b0daa9be', '825730f4-a6b2-4ffd-8046-62655b7fae02', '26eac6c8-2a31-4f43-8a1c-89b168a26254', 'Hemoglobin A1c', '4548-4', '5.5', 5.5, '%', FALSE, 'completed', '2026-04-04T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('3b559600-fd89-5f5c-9e82-7cbd8fc421db', '825730f4-a6b2-4ffd-8046-62655b7fae02', '26eac6c8-2a31-4f43-8a1c-89b168a26254', 'Total Cholesterol', '2093-3', '211.6', 211.6, 'mg/dL', FALSE, 'completed', '2026-04-04T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('a4d379f6-ac0f-5165-927c-2ce4004c0c59', '825730f4-a6b2-4ffd-8046-62655b7fae02', '26eac6c8-2a31-4f43-8a1c-89b168a26254', 'Serum Creatinine', '2160-0', '0.93', 0.93, 'mg/dL', FALSE, 'completed', '2026-04-04T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('d4649097-e2d3-557f-a028-2446ba9e3431', '825730f4-a6b2-4ffd-8046-62655b7fae02', '9eb30c7a-0c77-40ca-a43d-c760ae5918ee', 'Fasting Blood Glucose', '1558-6', '133.4', 133.4, 'mg/dL', FALSE, 'completed', '2026-02-02T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('517825dd-fd76-5daa-a4df-59fdece0da85', '825730f4-a6b2-4ffd-8046-62655b7fae02', '9eb30c7a-0c77-40ca-a43d-c760ae5918ee', 'Hemoglobin A1c', '4548-4', '7.5', 7.5, '%', FALSE, 'completed', '2026-02-02T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('4c6f9ef9-0501-54bc-8e93-b6e30381905f', '825730f4-a6b2-4ffd-8046-62655b7fae02', '9eb30c7a-0c77-40ca-a43d-c760ae5918ee', 'Total Cholesterol', '2093-3', '189.6', 189.6, 'mg/dL', FALSE, 'completed', '2026-02-02T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('8a362ab2-bc52-53ef-a3c2-34e35a50526e', '825730f4-a6b2-4ffd-8046-62655b7fae02', '9eb30c7a-0c77-40ca-a43d-c760ae5918ee', 'Serum Creatinine', '2160-0', '0.78', 0.78, 'mg/dL', FALSE, 'completed', '2026-02-02T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('8b88d7a4-ef5e-5941-a9e0-657c029a7c7b', '825730f4-a6b2-4ffd-8046-62655b7fae02', 'dc470221-0606-4f67-9f65-d4c2a74df331', 'Fasting Blood Glucose', '1558-6', '93.5', 93.5, 'mg/dL', FALSE, 'completed', '2026-07-06T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('b4cfccab-8ed6-5843-a4de-a19725e9fa50', '825730f4-a6b2-4ffd-8046-62655b7fae02', 'dc470221-0606-4f67-9f65-d4c2a74df331', 'Hemoglobin A1c', '4548-4', '5.9', 5.9, '%', FALSE, 'completed', '2026-07-06T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('e061aaab-3752-5bb1-89ff-49e88f3a4c18', '825730f4-a6b2-4ffd-8046-62655b7fae02', 'dc470221-0606-4f67-9f65-d4c2a74df331', 'Total Cholesterol', '2093-3', '176.9', 176.9, 'mg/dL', FALSE, 'completed', '2026-07-06T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('f0b6ce5a-a579-5b20-99e3-4d91ed38d29f', '825730f4-a6b2-4ffd-8046-62655b7fae02', 'dc470221-0606-4f67-9f65-d4c2a74df331', 'Serum Creatinine', '2160-0', '0.87', 0.87, 'mg/dL', FALSE, 'completed', '2026-07-06T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('daf9a558-8f09-5b76-93b2-a5b652bc8663', 'f7c10697-f927-4115-8502-6d80cc871840', '8371c159-8a1c-40df-8b6b-f632e0ee6c38', 'Fasting Blood Glucose', '1558-6', '134.4', 134.4, 'mg/dL', FALSE, 'completed', '2026-02-28T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('d20d1c43-16f8-5fc8-8ce2-9cc5b7f3bd7d', 'f7c10697-f927-4115-8502-6d80cc871840', '8371c159-8a1c-40df-8b6b-f632e0ee6c38', 'Hemoglobin A1c', '4548-4', '7.3', 7.3, '%', FALSE, 'completed', '2026-02-28T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('359e64b8-e99a-5854-ba44-919311418c0a', 'f7c10697-f927-4115-8502-6d80cc871840', '8371c159-8a1c-40df-8b6b-f632e0ee6c38', 'Total Cholesterol', '2093-3', '228.9', 228.9, 'mg/dL', FALSE, 'completed', '2026-02-28T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('eccdf220-f5cf-588e-961e-a01cb44b31aa', 'f7c10697-f927-4115-8502-6d80cc871840', '8371c159-8a1c-40df-8b6b-f632e0ee6c38', 'Serum Creatinine', '2160-0', '1.15', 1.15, 'mg/dL', FALSE, 'completed', '2026-02-28T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('f555c363-20c8-5312-b82a-0a480fafa132', '3b5db988-4582-4982-958d-825c6b90327b', '46bb9ff8-ed3e-413b-969c-fb3e8792de15', 'Fasting Blood Glucose', '1558-6', '97.5', 97.5, 'mg/dL', FALSE, 'completed', '2026-03-12T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('c891c521-e785-5f08-ad98-5b0587e54fcd', '3b5db988-4582-4982-958d-825c6b90327b', '46bb9ff8-ed3e-413b-969c-fb3e8792de15', 'Hemoglobin A1c', '4548-4', '5.3', 5.3, '%', FALSE, 'completed', '2026-03-12T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('f70024a8-144f-5656-87b8-666758c258a1', '3b5db988-4582-4982-958d-825c6b90327b', '46bb9ff8-ed3e-413b-969c-fb3e8792de15', 'Total Cholesterol', '2093-3', '175.5', 175.5, 'mg/dL', FALSE, 'completed', '2026-03-12T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('299c9e8c-86dd-55da-98b2-cc91d49bbd17', '3b5db988-4582-4982-958d-825c6b90327b', '46bb9ff8-ed3e-413b-969c-fb3e8792de15', 'Serum Creatinine', '2160-0', '0.86', 0.86, 'mg/dL', FALSE, 'completed', '2026-03-12T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('cbf2b665-c5fc-591b-81ad-b579e75ec8a1', '3b5db988-4582-4982-958d-825c6b90327b', '69f6aa25-ff28-49c6-815b-814a2cf08dcf', 'Fasting Blood Glucose', '1558-6', '116.9', 116.9, 'mg/dL', FALSE, 'completed', '2026-08-16T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('036e7a76-a532-5969-83fa-7b73698542d7', '3b5db988-4582-4982-958d-825c6b90327b', '69f6aa25-ff28-49c6-815b-814a2cf08dcf', 'Hemoglobin A1c', '4548-4', '7.8', 7.8, '%', FALSE, 'completed', '2026-08-16T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('5bfa5b5e-f77b-5947-b901-8a0739b59035', '3b5db988-4582-4982-958d-825c6b90327b', '69f6aa25-ff28-49c6-815b-814a2cf08dcf', 'Total Cholesterol', '2093-3', '163.1', 163.1, 'mg/dL', FALSE, 'completed', '2026-08-16T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('8205b9ed-f11a-5d28-bfdd-a63417d829d1', '3b5db988-4582-4982-958d-825c6b90327b', '69f6aa25-ff28-49c6-815b-814a2cf08dcf', 'Serum Creatinine', '2160-0', '1.0', 1.0, 'mg/dL', FALSE, 'completed', '2026-08-16T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('fd0b0c77-fceb-5ee6-88c5-745e14f6e202', '55f55c34-c260-4d1b-925b-d2c0dd406e74', '7c7ed735-7586-453d-a3b1-ca858aa58b4b', 'Fasting Blood Glucose', '1558-6', '108.1', 108.1, 'mg/dL', FALSE, 'completed', '2026-03-03T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('548d4def-e4a1-5955-8859-2dd042565117', '55f55c34-c260-4d1b-925b-d2c0dd406e74', '7c7ed735-7586-453d-a3b1-ca858aa58b4b', 'Hemoglobin A1c', '4548-4', '7.6', 7.6, '%', FALSE, 'completed', '2026-03-03T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('7c56edb3-ec0b-5316-abe2-9b429582e371', '55f55c34-c260-4d1b-925b-d2c0dd406e74', '7c7ed735-7586-453d-a3b1-ca858aa58b4b', 'Total Cholesterol', '2093-3', '214.2', 214.2, 'mg/dL', FALSE, 'completed', '2026-03-03T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('d3e359f8-b321-5c6c-9ec6-975018bcfc11', '55f55c34-c260-4d1b-925b-d2c0dd406e74', '7c7ed735-7586-453d-a3b1-ca858aa58b4b', 'Serum Creatinine', '2160-0', '1.15', 1.15, 'mg/dL', FALSE, 'completed', '2026-03-03T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('8d5f1093-d356-5377-a813-f348db328083', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'b3e67d18-601b-48af-9592-8505ebdca025', 'Fasting Blood Glucose', '1558-6', '113.1', 113.1, 'mg/dL', FALSE, 'completed', '2026-05-14T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('56a190ad-bee9-5f86-ac69-674b37c4e9f6', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'b3e67d18-601b-48af-9592-8505ebdca025', 'Hemoglobin A1c', '4548-4', '7.3', 7.3, '%', FALSE, 'completed', '2026-05-14T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('0a2725c6-c18d-5e29-bb90-4d0dc0996c44', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'b3e67d18-601b-48af-9592-8505ebdca025', 'Total Cholesterol', '2093-3', '236.8', 236.8, 'mg/dL', FALSE, 'completed', '2026-05-14T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('3396888b-8890-53a7-89f5-3a06d7511fe6', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'b3e67d18-601b-48af-9592-8505ebdca025', 'Serum Creatinine', '2160-0', '1.07', 1.07, 'mg/dL', FALSE, 'completed', '2026-05-14T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('21d1296a-258d-543c-bdb6-e55987a0cf95', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'be48ab8d-52ab-4f93-8a10-f1adc3708e23', 'Fasting Blood Glucose', '1558-6', '111.1', 111.1, 'mg/dL', FALSE, 'completed', '2026-04-13T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('134786ff-bbf5-58be-8985-1b4649fd2492', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'be48ab8d-52ab-4f93-8a10-f1adc3708e23', 'Hemoglobin A1c', '4548-4', '7.4', 7.4, '%', FALSE, 'completed', '2026-04-13T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('577935b7-3eb0-5c88-a0ab-d1b071a7ba5d', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'be48ab8d-52ab-4f93-8a10-f1adc3708e23', 'Total Cholesterol', '2093-3', '165.8', 165.8, 'mg/dL', FALSE, 'completed', '2026-04-13T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('7efbd10e-1565-54ac-b3ad-3a9a38906089', '55f55c34-c260-4d1b-925b-d2c0dd406e74', 'be48ab8d-52ab-4f93-8a10-f1adc3708e23', 'Serum Creatinine', '2160-0', '0.91', 0.91, 'mg/dL', FALSE, 'completed', '2026-04-13T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('3b1d7e00-0e8a-5b9a-9829-9ec767fdeb7f', 'ab58ef7b-3175-4ae1-aeca-ab84a8deb661', '5d745693-8338-429d-b240-c43e0c4456cf', 'Fasting Blood Glucose', '1558-6', '134.3', 134.3, 'mg/dL', FALSE, 'completed', '2026-08-24T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('9f9251a8-0f28-586b-b850-042abbf48838', 'ab58ef7b-3175-4ae1-aeca-ab84a8deb661', '5d745693-8338-429d-b240-c43e0c4456cf', 'Hemoglobin A1c', '4548-4', '7.1', 7.1, '%', FALSE, 'completed', '2026-08-24T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('3e023562-56a4-5470-8026-85a2ed313fe4', 'ab58ef7b-3175-4ae1-aeca-ab84a8deb661', '5d745693-8338-429d-b240-c43e0c4456cf', 'Total Cholesterol', '2093-3', '198.0', 198.0, 'mg/dL', FALSE, 'completed', '2026-08-24T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('29f76dd7-24db-5ad2-8e92-a2ad5961f10f', 'ab58ef7b-3175-4ae1-aeca-ab84a8deb661', '5d745693-8338-429d-b240-c43e0c4456cf', 'Serum Creatinine', '2160-0', '0.83', 0.83, 'mg/dL', FALSE, 'completed', '2026-08-24T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('c0d8096a-6490-5775-9975-7e9843e4ab4f', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'a212b80a-f7b1-4e83-8809-9c9f47de96c6', 'Fasting Blood Glucose', '1558-6', '106.4', 106.4, 'mg/dL', FALSE, 'completed', '2026-03-11T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('8d680d1a-222d-502c-9006-2a3de2ba15d3', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'a212b80a-f7b1-4e83-8809-9c9f47de96c6', 'Hemoglobin A1c', '4548-4', '7.2', 7.2, '%', FALSE, 'completed', '2026-03-11T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('00e65735-44ef-5b24-bd22-6b22a582d5b5', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'a212b80a-f7b1-4e83-8809-9c9f47de96c6', 'Total Cholesterol', '2093-3', '235.7', 235.7, 'mg/dL', FALSE, 'completed', '2026-03-11T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('8f52a4d2-11ed-5f9e-a498-805e9a3896f4', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'a212b80a-f7b1-4e83-8809-9c9f47de96c6', 'Serum Creatinine', '2160-0', '0.71', 0.71, 'mg/dL', FALSE, 'completed', '2026-03-11T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('7959dbc3-bd5d-58bd-817e-149cc1b003cd', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'bf193f43-4915-4cf9-9861-fe3298bc527b', 'Fasting Blood Glucose', '1558-6', '86.6', 86.6, 'mg/dL', FALSE, 'completed', '2026-06-02T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('543c3d25-1869-541e-9a16-d137b5ce2d83', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'bf193f43-4915-4cf9-9861-fe3298bc527b', 'Hemoglobin A1c', '4548-4', '6.1', 6.1, '%', FALSE, 'completed', '2026-06-02T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('f84c2fc8-44e6-52bd-8fe1-21224d586ea0', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'bf193f43-4915-4cf9-9861-fe3298bc527b', 'Total Cholesterol', '2093-3', '214.3', 214.3, 'mg/dL', FALSE, 'completed', '2026-06-02T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('e5e501b7-efa4-5d6f-b687-c17ab857b99f', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', 'bf193f43-4915-4cf9-9861-fe3298bc527b', 'Serum Creatinine', '2160-0', '0.9', 0.9, 'mg/dL', FALSE, 'completed', '2026-06-02T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('19af67c3-f807-5d85-b33e-68164dcd091a', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', '507b995d-c1ea-4e64-973e-297e0a94ce9f', 'Fasting Blood Glucose', '1558-6', '110.4', 110.4, 'mg/dL', FALSE, 'completed', '2026-05-30T11:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('73c55283-a4e8-5c18-8175-b62439b9f980', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', '507b995d-c1ea-4e64-973e-297e0a94ce9f', 'Hemoglobin A1c', '4548-4', '5.3', 5.3, '%', FALSE, 'completed', '2026-05-30T11:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('c1ff725c-4e5a-5e34-8e23-235200ac4fa6', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', '507b995d-c1ea-4e64-973e-297e0a94ce9f', 'Total Cholesterol', '2093-3', '190.3', 190.3, 'mg/dL', FALSE, 'completed', '2026-05-30T11:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('69c3c328-1bd4-5abb-a8d4-b48e523136f9', 'd8eeabc9-6baf-4df2-ac0b-600416d18e38', '507b995d-c1ea-4e64-973e-297e0a94ce9f', 'Serum Creatinine', '2160-0', '0.81', 0.81, 'mg/dL', FALSE, 'completed', '2026-05-30T11:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('0660939e-861c-57c8-9c2f-d439e23df9d5', 'd7eb5e93-23e3-4038-9de7-1e4500f70ad3', '50e04f66-1d7e-4fbe-ae74-40db729e5c81', 'Fasting Blood Glucose', '1558-6', '124.5', 124.5, 'mg/dL', FALSE, 'completed', '2026-03-04T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('79ee4d99-d31d-5873-a8c0-debff83a7743', 'd7eb5e93-23e3-4038-9de7-1e4500f70ad3', '50e04f66-1d7e-4fbe-ae74-40db729e5c81', 'Hemoglobin A1c', '4548-4', '7.2', 7.2, '%', FALSE, 'completed', '2026-03-04T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('a6c3189a-d707-5621-a13a-9d026611c841', 'd7eb5e93-23e3-4038-9de7-1e4500f70ad3', '50e04f66-1d7e-4fbe-ae74-40db729e5c81', 'Total Cholesterol', '2093-3', '173.1', 173.1, 'mg/dL', FALSE, 'completed', '2026-03-04T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('9b7859fa-37ee-5601-89d8-ab1fd67225a9', 'd7eb5e93-23e3-4038-9de7-1e4500f70ad3', '50e04f66-1d7e-4fbe-ae74-40db729e5c81', 'Serum Creatinine', '2160-0', '0.86', 0.86, 'mg/dL', FALSE, 'completed', '2026-03-04T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('dd83a90d-e4cf-5bb9-ab18-d1256246800a', '03def804-aabb-49fc-be71-86babf798938', 'a3fbacc9-aa44-4376-b844-198dae0b3b08', 'Fasting Blood Glucose', '1558-6', '113.7', 113.7, 'mg/dL', FALSE, 'completed', '2026-04-28T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('fcd87fed-0b46-5324-90ed-0c02ab53b47f', '03def804-aabb-49fc-be71-86babf798938', 'a3fbacc9-aa44-4376-b844-198dae0b3b08', 'Hemoglobin A1c', '4548-4', '6.9', 6.9, '%', FALSE, 'completed', '2026-04-28T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('611221b8-6f9d-59cf-802c-30d4d911d000', '03def804-aabb-49fc-be71-86babf798938', 'a3fbacc9-aa44-4376-b844-198dae0b3b08', 'Total Cholesterol', '2093-3', '209.3', 209.3, 'mg/dL', FALSE, 'completed', '2026-04-28T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('af26e07d-4cbf-5ed4-b019-252a0cd2f2d8', '03def804-aabb-49fc-be71-86babf798938', 'a3fbacc9-aa44-4376-b844-198dae0b3b08', 'Serum Creatinine', '2160-0', '1.16', 1.16, 'mg/dL', FALSE, 'completed', '2026-04-28T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('d90b0437-1dc8-594d-9c29-ab86fbc28d52', '03def804-aabb-49fc-be71-86babf798938', 'a4975b14-36d6-4774-85cf-174866154006', 'Fasting Blood Glucose', '1558-6', '118.6', 118.6, 'mg/dL', FALSE, 'completed', '2026-05-30T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('e4a48146-8b5d-5d1b-ada6-07201fb313c4', '03def804-aabb-49fc-be71-86babf798938', 'a4975b14-36d6-4774-85cf-174866154006', 'Hemoglobin A1c', '4548-4', '6.2', 6.2, '%', FALSE, 'completed', '2026-05-30T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('db9a23a9-6ac1-564d-8e1e-d2515462e6d8', '03def804-aabb-49fc-be71-86babf798938', 'a4975b14-36d6-4774-85cf-174866154006', 'Total Cholesterol', '2093-3', '162.3', 162.3, 'mg/dL', FALSE, 'completed', '2026-05-30T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('009d9b20-eaa4-57d4-a515-5e5d19ea5c85', '03def804-aabb-49fc-be71-86babf798938', 'a4975b14-36d6-4774-85cf-174866154006', 'Serum Creatinine', '2160-0', '1.13', 1.13, 'mg/dL', FALSE, 'completed', '2026-05-30T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('6ad87220-60b4-5efe-bcef-53f6d1cd01f2', '03def804-aabb-49fc-be71-86babf798938', 'd24832fc-05e6-4bd8-84e3-93c4a4bf7694', 'Fasting Blood Glucose', '1558-6', '89.7', 89.7, 'mg/dL', FALSE, 'completed', '2026-06-04T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('1ddc40c0-12f4-5ce8-be01-1aca5f69ff13', '03def804-aabb-49fc-be71-86babf798938', 'd24832fc-05e6-4bd8-84e3-93c4a4bf7694', 'Hemoglobin A1c', '4548-4', '7.1', 7.1, '%', FALSE, 'completed', '2026-06-04T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('888d27fe-eff3-56d9-82a1-30a6a2fcba5d', '03def804-aabb-49fc-be71-86babf798938', 'd24832fc-05e6-4bd8-84e3-93c4a4bf7694', 'Total Cholesterol', '2093-3', '199.1', 199.1, 'mg/dL', FALSE, 'completed', '2026-06-04T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('49b4518a-5db7-55c8-b109-722681092b3b', '03def804-aabb-49fc-be71-86babf798938', 'd24832fc-05e6-4bd8-84e3-93c4a4bf7694', 'Serum Creatinine', '2160-0', '1.08', 1.08, 'mg/dL', FALSE, 'completed', '2026-06-04T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('f13c3cb0-4511-5835-ae6d-5ab3f5826aa8', 'edb38444-3105-4d3e-88e7-395e6df54383', '52298d12-da3c-4862-9b81-003a61da7636', 'Fasting Blood Glucose', '1558-6', '95.2', 95.2, 'mg/dL', FALSE, 'completed', '2026-04-19T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('545aa079-cc19-56c4-90d8-df95350e1bfa', 'edb38444-3105-4d3e-88e7-395e6df54383', '52298d12-da3c-4862-9b81-003a61da7636', 'Hemoglobin A1c', '4548-4', '5.8', 5.8, '%', FALSE, 'completed', '2026-04-19T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('1481ead4-2118-5a71-8acd-482448215759', 'edb38444-3105-4d3e-88e7-395e6df54383', '52298d12-da3c-4862-9b81-003a61da7636', 'Total Cholesterol', '2093-3', '198.7', 198.7, 'mg/dL', FALSE, 'completed', '2026-04-19T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('aec59bb9-0d42-5c04-98c5-28780afacdd9', 'edb38444-3105-4d3e-88e7-395e6df54383', '52298d12-da3c-4862-9b81-003a61da7636', 'Serum Creatinine', '2160-0', '1.06', 1.06, 'mg/dL', FALSE, 'completed', '2026-04-19T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('bc93f3c9-5b1a-534a-8081-4015dc3fe53a', 'edb38444-3105-4d3e-88e7-395e6df54383', '108ec811-3ef3-4d92-9a1b-35c8132b25d7', 'Fasting Blood Glucose', '1558-6', '138.6', 138.6, 'mg/dL', FALSE, 'completed', '2026-02-25T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('8ca4c7f7-d5c1-56c5-bdc2-13fc82395ac9', 'edb38444-3105-4d3e-88e7-395e6df54383', '108ec811-3ef3-4d92-9a1b-35c8132b25d7', 'Hemoglobin A1c', '4548-4', '6.6', 6.6, '%', FALSE, 'completed', '2026-02-25T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('cfea6219-38f6-5988-b5ec-1db31050d888', 'edb38444-3105-4d3e-88e7-395e6df54383', '108ec811-3ef3-4d92-9a1b-35c8132b25d7', 'Total Cholesterol', '2093-3', '215.8', 215.8, 'mg/dL', FALSE, 'completed', '2026-02-25T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('11fb9ade-98ea-59e2-ab55-412472166ad6', 'edb38444-3105-4d3e-88e7-395e6df54383', '108ec811-3ef3-4d92-9a1b-35c8132b25d7', 'Serum Creatinine', '2160-0', '0.76', 0.76, 'mg/dL', FALSE, 'completed', '2026-02-25T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('5675a5f5-8328-5858-9127-49a63b6d1418', 'c2c3ce21-8658-4f6e-a406-deaeec0a6ab5', 'd76c7e6c-494c-4df0-93c7-d3bd16c0fb3c', 'Fasting Blood Glucose', '1558-6', '117.4', 117.4, 'mg/dL', FALSE, 'completed', '2026-03-02T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('c1eae667-c66b-5045-9f67-2c93d04cc332', 'c2c3ce21-8658-4f6e-a406-deaeec0a6ab5', 'd76c7e6c-494c-4df0-93c7-d3bd16c0fb3c', 'Hemoglobin A1c', '4548-4', '6.3', 6.3, '%', FALSE, 'completed', '2026-03-02T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('b78f0866-f1e8-5125-b473-3ce03d063aeb', 'c2c3ce21-8658-4f6e-a406-deaeec0a6ab5', 'd76c7e6c-494c-4df0-93c7-d3bd16c0fb3c', 'Total Cholesterol', '2093-3', '205.5', 205.5, 'mg/dL', FALSE, 'completed', '2026-03-02T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('753844c9-d550-59fc-a7a5-28946ff33f44', 'c2c3ce21-8658-4f6e-a406-deaeec0a6ab5', 'd76c7e6c-494c-4df0-93c7-d3bd16c0fb3c', 'Serum Creatinine', '2160-0', '0.73', 0.73, 'mg/dL', FALSE, 'completed', '2026-03-02T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('47e5869c-6d76-5481-b120-8cc2f469fb48', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'da736dbe-a47b-47ac-b96f-0273b3466da5', 'Fasting Blood Glucose', '1558-6', '99.6', 99.6, 'mg/dL', FALSE, 'completed', '2026-04-13T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('26a99500-774e-5d30-9bbf-c076d4f84c2b', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'da736dbe-a47b-47ac-b96f-0273b3466da5', 'Hemoglobin A1c', '4548-4', '5.6', 5.6, '%', FALSE, 'completed', '2026-04-13T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('4ebbcd3f-93d4-56f0-a09d-50c9a48c3247', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'da736dbe-a47b-47ac-b96f-0273b3466da5', 'Total Cholesterol', '2093-3', '164.8', 164.8, 'mg/dL', FALSE, 'completed', '2026-04-13T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('31bdfb57-c4f0-537e-8b7b-b890c1a7c6c9', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'da736dbe-a47b-47ac-b96f-0273b3466da5', 'Serum Creatinine', '2160-0', '1.1', 1.1, 'mg/dL', FALSE, 'completed', '2026-04-13T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('ffec8acd-1553-50a1-ac8c-21b837606930', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', '76a01bce-4c62-40b0-934c-0730c4299d51', 'Fasting Blood Glucose', '1558-6', '87.2', 87.2, 'mg/dL', FALSE, 'completed', '2026-05-23T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('05dbdbfd-5a59-5450-852d-5796133eaef1', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', '76a01bce-4c62-40b0-934c-0730c4299d51', 'Hemoglobin A1c', '4548-4', '6.3', 6.3, '%', FALSE, 'completed', '2026-05-23T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('bdafc836-34ac-5c82-9a52-2e2b8bfa5ba0', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', '76a01bce-4c62-40b0-934c-0730c4299d51', 'Total Cholesterol', '2093-3', '185.8', 185.8, 'mg/dL', FALSE, 'completed', '2026-05-23T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('b3703ec2-ff3e-5b36-a4e9-1d76e8179844', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', '76a01bce-4c62-40b0-934c-0730c4299d51', 'Serum Creatinine', '2160-0', '0.83', 0.83, 'mg/dL', FALSE, 'completed', '2026-05-23T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('10fff552-4978-51e8-ab51-7e199e53b92c', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'c6488526-253e-4a67-9536-9efd6409d37a', 'Fasting Blood Glucose', '1558-6', '139.8', 139.8, 'mg/dL', FALSE, 'completed', '2026-03-30T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('1708d96b-be4b-59ad-8958-1621caa86830', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'c6488526-253e-4a67-9536-9efd6409d37a', 'Hemoglobin A1c', '4548-4', '6.3', 6.3, '%', FALSE, 'completed', '2026-03-30T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('75a2adc2-cc19-5c84-87de-9fc463e469cc', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'c6488526-253e-4a67-9536-9efd6409d37a', 'Total Cholesterol', '2093-3', '225.1', 225.1, 'mg/dL', FALSE, 'completed', '2026-03-30T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('2c8ec9f9-04f7-50c8-be36-b19ad82519ab', 'dfe3c7f0-f8e3-4a3d-bd24-01ef36897f62', 'c6488526-253e-4a67-9536-9efd6409d37a', 'Serum Creatinine', '2160-0', '1.18', 1.18, 'mg/dL', FALSE, 'completed', '2026-03-30T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('812cbf97-9303-5ec8-a0a2-5ad2c3bcf258', '68ed6428-16f9-4c4a-9fde-4be821b6eb75', '2739b4d4-c6d2-47d2-947d-fd1b65bdbf83', 'Fasting Blood Glucose', '1558-6', '99.7', 99.7, 'mg/dL', FALSE, 'completed', '2026-07-18T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('4fd87527-a2f5-54bf-a8c9-5b2274e0e204', '68ed6428-16f9-4c4a-9fde-4be821b6eb75', '2739b4d4-c6d2-47d2-947d-fd1b65bdbf83', 'Hemoglobin A1c', '4548-4', '5.5', 5.5, '%', FALSE, 'completed', '2026-07-18T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('2b327acb-b446-53d9-a56f-cb747ec94d2c', '68ed6428-16f9-4c4a-9fde-4be821b6eb75', '2739b4d4-c6d2-47d2-947d-fd1b65bdbf83', 'Total Cholesterol', '2093-3', '183.0', 183.0, 'mg/dL', FALSE, 'completed', '2026-07-18T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('a3c7d641-a5ce-557a-8c8f-6d688456702d', '68ed6428-16f9-4c4a-9fde-4be821b6eb75', '2739b4d4-c6d2-47d2-947d-fd1b65bdbf83', 'Serum Creatinine', '2160-0', '1.14', 1.14, 'mg/dL', FALSE, 'completed', '2026-07-18T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('47fa116b-34e6-55af-8929-3c57a253816d', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'cd5c014b-5e7f-41ae-b6fb-22688b64c5b3', 'Fasting Blood Glucose', '1558-6', '136.4', 136.4, 'mg/dL', FALSE, 'completed', '2026-03-09T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('837e5dd5-d7b5-5963-a6c1-e7e18cd73d4a', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'cd5c014b-5e7f-41ae-b6fb-22688b64c5b3', 'Hemoglobin A1c', '4548-4', '6.5', 6.5, '%', FALSE, 'completed', '2026-03-09T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('432a4ff3-1e81-5515-9d66-1a466353536c', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'cd5c014b-5e7f-41ae-b6fb-22688b64c5b3', 'Total Cholesterol', '2093-3', '225.6', 225.6, 'mg/dL', FALSE, 'completed', '2026-03-09T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('15200718-d928-5147-88c4-55ce64bc52a3', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'cd5c014b-5e7f-41ae-b6fb-22688b64c5b3', 'Serum Creatinine', '2160-0', '0.84', 0.84, 'mg/dL', FALSE, 'completed', '2026-03-09T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('51f8c66e-8528-55d9-a8f1-4f81f01cafa4', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'e2087b73-5bc2-41b4-98c7-411cb6b89300', 'Fasting Blood Glucose', '1558-6', '136.3', 136.3, 'mg/dL', FALSE, 'completed', '2026-06-30T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('dda0d5ba-f1f5-55f5-9ea1-f06d5d76dba3', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'e2087b73-5bc2-41b4-98c7-411cb6b89300', 'Hemoglobin A1c', '4548-4', '7.5', 7.5, '%', FALSE, 'completed', '2026-06-30T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('76695c6c-270b-5dbb-b35e-bd27bbc33a28', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'e2087b73-5bc2-41b4-98c7-411cb6b89300', 'Total Cholesterol', '2093-3', '238.5', 238.5, 'mg/dL', FALSE, 'completed', '2026-06-30T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('e636c0e0-586f-5c86-b296-bdbb963c9d61', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', 'e2087b73-5bc2-41b4-98c7-411cb6b89300', 'Serum Creatinine', '2160-0', '0.82', 0.82, 'mg/dL', FALSE, 'completed', '2026-06-30T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('ddc80ea0-e37e-58a5-ba4f-7f06531e37e3', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', '7c27bb9d-e6c4-499b-a52b-9c278101d0eb', 'Fasting Blood Glucose', '1558-6', '93.4', 93.4, 'mg/dL', FALSE, 'completed', '2026-03-31T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('f45404fe-6996-51b7-9178-7c5676b05177', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', '7c27bb9d-e6c4-499b-a52b-9c278101d0eb', 'Hemoglobin A1c', '4548-4', '7.7', 7.7, '%', FALSE, 'completed', '2026-03-31T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('78b7b66a-c182-5873-a3e2-71043ab7d4fa', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', '7c27bb9d-e6c4-499b-a52b-9c278101d0eb', 'Total Cholesterol', '2093-3', '170.1', 170.1, 'mg/dL', FALSE, 'completed', '2026-03-31T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('bb8f1c07-cbdb-599d-b963-4d852abcbae5', '5d9c0f74-c28c-40fc-a7bb-8f5a8daabe19', '7c27bb9d-e6c4-499b-a52b-9c278101d0eb', 'Serum Creatinine', '2160-0', '1.18', 1.18, 'mg/dL', FALSE, 'completed', '2026-03-31T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('4cec7c45-0b97-58d8-aac0-681454fb8658', 'cda3667c-fa17-4e39-b552-ceca13750eab', 'ce7dd4aa-5f13-4a30-9100-5aeb9b60816a', 'Fasting Blood Glucose', '1558-6', '90.4', 90.4, 'mg/dL', FALSE, 'completed', '2026-07-10T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('d71b75a6-d23b-56a4-b701-c0d764347d32', 'cda3667c-fa17-4e39-b552-ceca13750eab', 'ce7dd4aa-5f13-4a30-9100-5aeb9b60816a', 'Hemoglobin A1c', '4548-4', '6.8', 6.8, '%', FALSE, 'completed', '2026-07-10T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('b8d6580e-516e-52c9-9b8a-1c5d2020e60b', 'cda3667c-fa17-4e39-b552-ceca13750eab', 'ce7dd4aa-5f13-4a30-9100-5aeb9b60816a', 'Total Cholesterol', '2093-3', '229.8', 229.8, 'mg/dL', FALSE, 'completed', '2026-07-10T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('10dad0be-0b9d-5182-bfd5-85037038f5c3', 'cda3667c-fa17-4e39-b552-ceca13750eab', 'ce7dd4aa-5f13-4a30-9100-5aeb9b60816a', 'Serum Creatinine', '2160-0', '0.92', 0.92, 'mg/dL', FALSE, 'completed', '2026-07-10T16:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('12d4cd06-32f6-5568-b6a0-bb779a75f8c1', 'cda3667c-fa17-4e39-b552-ceca13750eab', '00490143-106d-4ccb-a29e-b32ac464a7b5', 'Fasting Blood Glucose', '1558-6', '122.5', 122.5, 'mg/dL', FALSE, 'completed', '2026-02-07T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('8ab24467-317e-5bb6-891f-2b1cda94c6c4', 'cda3667c-fa17-4e39-b552-ceca13750eab', '00490143-106d-4ccb-a29e-b32ac464a7b5', 'Hemoglobin A1c', '4548-4', '5.7', 5.7, '%', FALSE, 'completed', '2026-02-07T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('95b50cf0-755e-5012-94d3-e4daddc343a7', 'cda3667c-fa17-4e39-b552-ceca13750eab', '00490143-106d-4ccb-a29e-b32ac464a7b5', 'Total Cholesterol', '2093-3', '174.0', 174.0, 'mg/dL', FALSE, 'completed', '2026-02-07T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('f4adf5d9-4df2-5ae7-b0a8-3536ed79cefb', 'cda3667c-fa17-4e39-b552-ceca13750eab', '00490143-106d-4ccb-a29e-b32ac464a7b5', 'Serum Creatinine', '2160-0', '1.0', 1.0, 'mg/dL', FALSE, 'completed', '2026-02-07T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('0d75eea0-88af-50ea-823b-6f8d4f910434', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'ea98385b-a396-40d2-98e4-aa188ea50886', 'Fasting Blood Glucose', '1558-6', '101.3', 101.3, 'mg/dL', FALSE, 'completed', '2026-05-19T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('c7dd717a-44f4-5e0c-a1f5-b8ed2156071a', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'ea98385b-a396-40d2-98e4-aa188ea50886', 'Hemoglobin A1c', '4548-4', '7.0', 7.0, '%', FALSE, 'completed', '2026-05-19T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('03378730-b39c-5d93-a56e-e5b395f50e78', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'ea98385b-a396-40d2-98e4-aa188ea50886', 'Total Cholesterol', '2093-3', '161.8', 161.8, 'mg/dL', FALSE, 'completed', '2026-05-19T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('1fb5c81c-9883-53a5-b2b4-dd8713f013bc', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'ea98385b-a396-40d2-98e4-aa188ea50886', 'Serum Creatinine', '2160-0', '1.12', 1.12, 'mg/dL', FALSE, 'completed', '2026-05-19T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('09bd720f-75c3-5e3f-a6ed-bab2903b2042', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', '9404ae72-d2b5-4140-bb1c-06f5b3b98730', 'Fasting Blood Glucose', '1558-6', '95.5', 95.5, 'mg/dL', FALSE, 'completed', '2026-04-11T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('b02003a5-0a95-58cf-8da3-54385a3b5796', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', '9404ae72-d2b5-4140-bb1c-06f5b3b98730', 'Hemoglobin A1c', '4548-4', '5.9', 5.9, '%', FALSE, 'completed', '2026-04-11T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('205a79a0-b129-5929-96c6-c6ad96c1f8a6', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', '9404ae72-d2b5-4140-bb1c-06f5b3b98730', 'Total Cholesterol', '2093-3', '220.4', 220.4, 'mg/dL', FALSE, 'completed', '2026-04-11T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('cdcedfd2-d3e7-5dcf-b694-51f3347dd065', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', '9404ae72-d2b5-4140-bb1c-06f5b3b98730', 'Serum Creatinine', '2160-0', '1.08', 1.08, 'mg/dL', FALSE, 'completed', '2026-04-11T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('628d7b42-e7b9-5de0-8980-e9bb51ffaecd', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'd899b1cb-0cd8-4295-81cd-0bd246f2c0ac', 'Fasting Blood Glucose', '1558-6', '103.0', 103.0, 'mg/dL', FALSE, 'completed', '2026-07-10T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('4fcba71d-5e39-5f14-ace1-12c29bed90ae', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'd899b1cb-0cd8-4295-81cd-0bd246f2c0ac', 'Hemoglobin A1c', '4548-4', '6.3', 6.3, '%', FALSE, 'completed', '2026-07-10T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('a97c0a10-45c6-5ed2-8593-61d567863c92', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'd899b1cb-0cd8-4295-81cd-0bd246f2c0ac', 'Total Cholesterol', '2093-3', '176.1', 176.1, 'mg/dL', FALSE, 'completed', '2026-07-10T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('5adec06b-37c6-5de0-bc8e-83d535746b62', 'b7de17e0-d8f1-4ad3-a1e8-8a0d7a7efd28', 'd899b1cb-0cd8-4295-81cd-0bd246f2c0ac', 'Serum Creatinine', '2160-0', '1.09', 1.09, 'mg/dL', FALSE, 'completed', '2026-07-10T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('0a40c80d-8591-57bd-8313-cb84bc2d2f4b', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', '747e15a2-50b5-4126-8862-9653d290467d', 'Fasting Blood Glucose', '1558-6', '106.0', 106.0, 'mg/dL', FALSE, 'completed', '2026-02-23T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('2809541c-298c-5fe3-8320-9657618d994a', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', '747e15a2-50b5-4126-8862-9653d290467d', 'Hemoglobin A1c', '4548-4', '6.9', 6.9, '%', FALSE, 'completed', '2026-02-23T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('67336a9b-7330-5c2d-82f5-8ace8b5434c9', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', '747e15a2-50b5-4126-8862-9653d290467d', 'Total Cholesterol', '2093-3', '189.7', 189.7, 'mg/dL', FALSE, 'completed', '2026-02-23T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('c0169fcf-b35a-590a-a1e2-4489e39ed319', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', '747e15a2-50b5-4126-8862-9653d290467d', 'Serum Creatinine', '2160-0', '1.04', 1.04, 'mg/dL', FALSE, 'completed', '2026-02-23T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('6f605d5b-a40e-5a3d-85be-f551b5ef07af', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', '9c86a4b9-573d-4034-bc1f-61cd3aa3b0b7', 'Fasting Blood Glucose', '1558-6', '92.7', 92.7, 'mg/dL', FALSE, 'completed', '2026-02-06T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('637eafe3-bca9-5717-9a61-795657e87104', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', '9c86a4b9-573d-4034-bc1f-61cd3aa3b0b7', 'Hemoglobin A1c', '4548-4', '7.7', 7.7, '%', FALSE, 'completed', '2026-02-06T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('3205a388-a12e-5065-80f0-d463a7f20620', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', '9c86a4b9-573d-4034-bc1f-61cd3aa3b0b7', 'Total Cholesterol', '2093-3', '184.3', 184.3, 'mg/dL', FALSE, 'completed', '2026-02-06T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('3afa3ef4-9d61-5b27-90db-fcb78cc68dcc', 'b170db3b-b9aa-42cf-8ea1-cf757fe06d68', '9c86a4b9-573d-4034-bc1f-61cd3aa3b0b7', 'Serum Creatinine', '2160-0', '0.95', 0.95, 'mg/dL', FALSE, 'completed', '2026-02-06T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('667a2892-ac16-5860-a98c-bcd5e18d7af4', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', '27c95eab-7bd4-43b9-b094-e0787459a7ff', 'Fasting Blood Glucose', '1558-6', '91.7', 91.7, 'mg/dL', FALSE, 'completed', '2026-05-24T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('db91ddf1-a32f-510d-8ee6-bd5d9ddbde49', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', '27c95eab-7bd4-43b9-b094-e0787459a7ff', 'Hemoglobin A1c', '4548-4', '7.4', 7.4, '%', FALSE, 'completed', '2026-05-24T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('1a8449de-7216-5819-9408-8c85f71cd295', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', '27c95eab-7bd4-43b9-b094-e0787459a7ff', 'Total Cholesterol', '2093-3', '196.4', 196.4, 'mg/dL', FALSE, 'completed', '2026-05-24T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('0ea88e5c-638b-5075-b7f4-a713c1205a4e', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', '27c95eab-7bd4-43b9-b094-e0787459a7ff', 'Serum Creatinine', '2160-0', '1.03', 1.03, 'mg/dL', FALSE, 'completed', '2026-05-24T12:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('adca2252-4832-59d4-985d-f80a709d5106', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', '5bf17b07-76cc-4033-8ade-25bae1e8b619', 'Fasting Blood Glucose', '1558-6', '103.1', 103.1, 'mg/dL', FALSE, 'completed', '2026-02-12T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('b2854044-790c-584d-8d30-0f8b999ec4a9', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', '5bf17b07-76cc-4033-8ade-25bae1e8b619', 'Hemoglobin A1c', '4548-4', '5.6', 5.6, '%', FALSE, 'completed', '2026-02-12T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('4c826512-cd5d-5aa1-aeac-2be527c64726', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', '5bf17b07-76cc-4033-8ade-25bae1e8b619', 'Total Cholesterol', '2093-3', '232.0', 232.0, 'mg/dL', FALSE, 'completed', '2026-02-12T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('fec17564-7b05-51a3-ba70-87366aecbf1e', '92a5b6c2-60b7-4912-ad62-4352dd2c4f6d', '5bf17b07-76cc-4033-8ade-25bae1e8b619', 'Serum Creatinine', '2160-0', '0.7', 0.7, 'mg/dL', FALSE, 'completed', '2026-02-12T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('c5b3c950-1e34-532d-9368-1ec0dfbcd831', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', '18df8c69-314b-4b98-8ca2-69251439fa48', 'Fasting Blood Glucose', '1558-6', '132.7', 132.7, 'mg/dL', FALSE, 'completed', '2026-05-25T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('434b33b5-c4d3-5239-abea-485efc3b3792', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', '18df8c69-314b-4b98-8ca2-69251439fa48', 'Hemoglobin A1c', '4548-4', '6.6', 6.6, '%', FALSE, 'completed', '2026-05-25T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('287612f4-d3cd-59c5-9d41-a1ec16501f4d', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', '18df8c69-314b-4b98-8ca2-69251439fa48', 'Total Cholesterol', '2093-3', '196.6', 196.6, 'mg/dL', FALSE, 'completed', '2026-05-25T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('e5aff816-a66f-520e-bd55-0a6e07585d72', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', '18df8c69-314b-4b98-8ca2-69251439fa48', 'Serum Creatinine', '2160-0', '1.18', 1.18, 'mg/dL', FALSE, 'completed', '2026-05-25T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('1959a05d-7fd2-5366-b612-976097e23a9a', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', '6dc9caae-dea3-4373-9506-23306e4cd155', 'Fasting Blood Glucose', '1558-6', '100.1', 100.1, 'mg/dL', FALSE, 'completed', '2026-06-02T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('2fad5a13-11c9-5404-b347-c2a32de428c7', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', '6dc9caae-dea3-4373-9506-23306e4cd155', 'Hemoglobin A1c', '4548-4', '6.8', 6.8, '%', FALSE, 'completed', '2026-06-02T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('0d9528b0-dc26-5d7c-91c6-ee1ac11f80f5', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', '6dc9caae-dea3-4373-9506-23306e4cd155', 'Total Cholesterol', '2093-3', '203.9', 203.9, 'mg/dL', FALSE, 'completed', '2026-06-02T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('6fcc61a4-bd24-5273-9558-f62116b913c8', '7547ab42-423b-4ca9-8b4f-c8fc1a11d8cd', '6dc9caae-dea3-4373-9506-23306e4cd155', 'Serum Creatinine', '2160-0', '0.86', 0.86, 'mg/dL', FALSE, 'completed', '2026-06-02T15:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('ed8cb5c2-58da-5f69-a744-4c3a01b82655', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '581f9947-17f0-4993-ad4f-c33d4b559231', 'Fasting Blood Glucose', '1558-6', '129.6', 129.6, 'mg/dL', FALSE, 'completed', '2026-04-06T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('ec0aca1b-4dfa-545b-8a99-b69e3daec990', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '581f9947-17f0-4993-ad4f-c33d4b559231', 'Hemoglobin A1c', '4548-4', '6.6', 6.6, '%', FALSE, 'completed', '2026-04-06T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('9170487f-3279-5547-b9aa-77f0ef56ab17', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '581f9947-17f0-4993-ad4f-c33d4b559231', 'Total Cholesterol', '2093-3', '206.9', 206.9, 'mg/dL', FALSE, 'completed', '2026-04-06T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('a6091cc8-c9ca-514f-905c-954ead2dae2e', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '581f9947-17f0-4993-ad4f-c33d4b559231', 'Serum Creatinine', '2160-0', '0.98', 0.98, 'mg/dL', FALSE, 'completed', '2026-04-06T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('40f2842f-36f8-5b45-83d9-7f78016bbba6', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '3bccb128-67fb-4a88-b38b-d40f8eaee608', 'Fasting Blood Glucose', '1558-6', '112.9', 112.9, 'mg/dL', FALSE, 'completed', '2026-07-21T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('9a79bcbb-f01b-58fe-bd01-651a4d8d1b90', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '3bccb128-67fb-4a88-b38b-d40f8eaee608', 'Hemoglobin A1c', '4548-4', '5.6', 5.6, '%', FALSE, 'completed', '2026-07-21T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('445b3430-3b7d-5c0f-acbd-2e9018d795ed', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '3bccb128-67fb-4a88-b38b-d40f8eaee608', 'Total Cholesterol', '2093-3', '198.6', 198.6, 'mg/dL', FALSE, 'completed', '2026-07-21T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('d6340d52-3236-548a-b872-f96667d150b0', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '3bccb128-67fb-4a88-b38b-d40f8eaee608', 'Serum Creatinine', '2160-0', '1.12', 1.12, 'mg/dL', FALSE, 'completed', '2026-07-21T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('5edeafe6-e34e-5fd9-b5d9-8af0f464b358', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '2d2ec51d-11be-4bf7-a5f3-ea4b34e56c2d', 'Fasting Blood Glucose', '1558-6', '99.7', 99.7, 'mg/dL', FALSE, 'completed', '2026-06-22T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('2582b1cb-7827-5898-a8f7-480567a3da02', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '2d2ec51d-11be-4bf7-a5f3-ea4b34e56c2d', 'Hemoglobin A1c', '4548-4', '5.7', 5.7, '%', FALSE, 'completed', '2026-06-22T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('7ae5e6dc-7877-5988-b19c-96304ac866a3', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '2d2ec51d-11be-4bf7-a5f3-ea4b34e56c2d', 'Total Cholesterol', '2093-3', '216.2', 216.2, 'mg/dL', FALSE, 'completed', '2026-06-22T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('6907c57d-dd86-5bcc-864a-71d0c6b298cb', 'ee1ebd7c-0f32-452b-b425-63b211ce686f', '2d2ec51d-11be-4bf7-a5f3-ea4b34e56c2d', 'Serum Creatinine', '2160-0', '0.85', 0.85, 'mg/dL', FALSE, 'completed', '2026-06-22T14:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('fe40734b-7a7b-5f3e-bd1d-308a8cc9c5d0', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'cd7146f9-ee1e-4239-9280-b9782f641c74', 'Fasting Blood Glucose', '1558-6', '109.3', 109.3, 'mg/dL', FALSE, 'completed', '2026-02-21T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('176c1e44-0c10-59a2-9f21-db12cb9e5535', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'cd7146f9-ee1e-4239-9280-b9782f641c74', 'Hemoglobin A1c', '4548-4', '5.9', 5.9, '%', FALSE, 'completed', '2026-02-21T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('f6ccd598-782a-54f0-8727-86e65bb6a488', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'cd7146f9-ee1e-4239-9280-b9782f641c74', 'Total Cholesterol', '2093-3', '220.4', 220.4, 'mg/dL', FALSE, 'completed', '2026-02-21T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('3371be3c-e2fe-56e0-acf4-4a289899cda8', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'cd7146f9-ee1e-4239-9280-b9782f641c74', 'Serum Creatinine', '2160-0', '0.76', 0.76, 'mg/dL', FALSE, 'completed', '2026-02-21T09:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('3c3b900e-f5a4-5fa4-96de-779aa05bdbb8', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'bf13415f-ed1c-4375-9c98-6e417bd211f7', 'Fasting Blood Glucose', '1558-6', '96.2', 96.2, 'mg/dL', FALSE, 'completed', '2026-02-28T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('a5594383-f5b0-5af4-aac7-ae1a8ad1f908', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'bf13415f-ed1c-4375-9c98-6e417bd211f7', 'Hemoglobin A1c', '4548-4', '7.7', 7.7, '%', FALSE, 'completed', '2026-02-28T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('899f8ca5-b843-59fb-95f9-4466330b2c1b', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'bf13415f-ed1c-4375-9c98-6e417bd211f7', 'Total Cholesterol', '2093-3', '221.4', 221.4, 'mg/dL', FALSE, 'completed', '2026-02-28T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('e48e2462-ad71-5c4d-810e-2cd1aae67807', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'bf13415f-ed1c-4375-9c98-6e417bd211f7', 'Serum Creatinine', '2160-0', '1.08', 1.08, 'mg/dL', FALSE, 'completed', '2026-02-28T13:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('7d2a4c3c-6d9a-5b82-8d23-7c8768b50506', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'ce537615-a054-4cbc-9a67-f4949fd22389', 'Fasting Blood Glucose', '1558-6', '115.7', 115.7, 'mg/dL', FALSE, 'completed', '2026-04-24T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('371dd05c-9fa9-5c05-bd8a-257787134cea', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'ce537615-a054-4cbc-9a67-f4949fd22389', 'Hemoglobin A1c', '4548-4', '6.9', 6.9, '%', FALSE, 'completed', '2026-04-24T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('442670ec-3fbe-55b2-9843-1d93efb13c68', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'ce537615-a054-4cbc-9a67-f4949fd22389', 'Total Cholesterol', '2093-3', '188.3', 188.3, 'mg/dL', FALSE, 'completed', '2026-04-24T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;
INSERT INTO clinical.lab_results (id, patient_id, medical_record_id, test_name, test_code, result_value, numeric_value, unit, abnormal_flag, status, performed_at, performed_by)
VALUES ('b82801e5-3e2f-5180-a71b-824ba7170af7', 'b4621545-66c4-43a4-a9cb-c42edf112d85', 'ce537615-a054-4cbc-9a67-f4949fd22389', 'Serum Creatinine', '2160-0', '0.9', 0.9, 'mg/dL', FALSE, 'completed', '2026-04-24T10:00:00+00:00', '4b3d7e5f-6a2b-4c8d-9f0e-1b2c3d4e5f6a')
ON CONFLICT (id) DO NOTHING;

COMMIT;
