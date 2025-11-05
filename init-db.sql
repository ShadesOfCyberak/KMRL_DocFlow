-- Initialize KMRL DocFlow Database
-- This file is automatically executed when the PostgreSQL container starts

-- Create the database (already created by POSTGRES_DB env var)
-- CREATE DATABASE IF NOT EXISTS kmrl_docs;

-- Connect to the database
\c kmrl_docs;

-- Enable necessary extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create a read-only user for reporting (optional)
-- CREATE USER kmrl_readonly WITH PASSWORD 'readonly_pass';
-- GRANT CONNECT ON DATABASE kmrl_docs TO kmrl_readonly;
-- GRANT USAGE ON SCHEMA public TO kmrl_readonly;
-- GRANT SELECT ON ALL TABLES IN SCHEMA public TO kmrl_readonly;
-- GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO kmrl_readonly;

-- The actual tables will be created by SQLModel when the application starts
COMMENT ON DATABASE kmrl_docs IS 'KMRL Document Management System Database';