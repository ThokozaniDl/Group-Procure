-- PostgreSQL Schema for the Centralized Procurement System

-- Entities Table: Stores information about the companies in the group.
CREATE TABLE entities (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE
);

-- Departments Table: Stores information about departments within an entity.
CREATE TABLE departments (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    entity_id INTEGER NOT NULL,
    FOREIGN KEY (entity_id) REFERENCES entities(id) ON DELETE CASCADE,
    UNIQUE (name, entity_id)
);

-- Roles Table: Stores user roles (e.g., "requestor", "approver", "admin").
CREATE TABLE roles (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

-- Users Table: Stores user information.
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    department_id INTEGER NOT NULL,
    role_id INTEGER NOT NULL,
    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE CASCADE,
    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE RESTRICT
);

-- Purchase Requests Table: Stores the main information about a purchase request.
CREATE TABLE purchase_requests (
    id SERIAL PRIMARY KEY,
    requestor_id INTEGER NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'pending', -- pending, approved, rejected
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (requestor_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Purchase Request Items Table: Stores the items within a purchase request.
CREATE TABLE purchase_request_items (
    id SERIAL PRIMARY KEY,
    purchase_request_id INTEGER NOT NULL,
    item_name VARCHAR(255) NOT NULL,
    item_description TEXT,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(10, 2) NOT NULL CHECK (unit_price >= 0),
    is_stock_item BOOLEAN NOT NULL,
    -- VAT is handled at the application level based on is_stock_item
    FOREIGN KEY (purchase_request_id) REFERENCES purchase_requests(id) ON DELETE CASCADE
);

-- Approvals Table: Stores the approval history for purchase requests.
CREATE TABLE approvals (
    id SERIAL PRIMARY KEY,
    purchase_request_id INTEGER NOT NULL,
    approver_id INTEGER NOT NULL,
    status VARCHAR(50) NOT NULL, -- approved, rejected
    comments TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (purchase_request_id) REFERENCES purchase_requests(id) ON DELETE CASCADE,
    FOREIGN KEY (approver_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Purchase Orders Table: Stores information about generated purchase orders.
CREATE TABLE purchase_orders (
    id SERIAL PRIMARY KEY,
    purchase_request_id INTEGER NOT NULL,
    po_number VARCHAR(255) NOT NULL UNIQUE,
    vendor_details TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (purchase_request_id) REFERENCES purchase_requests(id) ON DELETE CASCADE
);

-- Insert default roles
INSERT INTO roles (name) VALUES ('requestor'), ('approver'), ('admin');
