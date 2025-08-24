# API Specification for the Centralized Procurement System

This document outlines the API for the Centralized Procurement System.

## Authentication

### POST /auth/login
- **Description:** Authenticates a user and returns a JWT token.
- **Request Body:**
  ```json
  {
    "username": "user1",
    "password": "password123"
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "token": "your.jwt.token"
  }
  ```

### POST /auth/logout
- **Description:** Logs out the current user (requires token).
- **Response (200 OK):**
  ```json
  {
    "message": "Successfully logged out."
  }
  ```

## Users

### GET /users/me
- **Description:** Gets the profile of the currently authenticated user.
- **Response (200 OK):**
  ```json
  {
    "id": 1,
    "username": "user1",
    "email": "user1@example.com",
    "role": "requestor",
    "department": {
      "id": 1,
      "name": "Sales"
    },
    "entity": {
      "id": 1,
      "name": "Entity A"
    }
  }
  ```

## Purchase Requests

### GET /purchase-requests
- **Description:** Retrieves a list of purchase requests.
  - **Admins:** See all requests.
  - **Approvers:** See requests for their entity/departments.
  - **Requestors:** See only their own requests.
- **Query Parameters:**
  - `status` (optional): Filter by status (e.g., `pending`, `approved`, `rejected`).
- **Response (200 OK):**
  ```json
  [
    {
      "id": 1,
      "requestor": "user1",
      "status": "pending",
      "created_at": "2023-10-27T10:00:00Z"
    }
  ]
  ```

### POST /purchase-requests
- **Description:** Creates a new purchase request.
- **Request Body:**
  ```json
  {
    "items": [
      {
        "item_name": "Laptop",
        "item_description": "A new laptop for a new hire.",
        "quantity": 1,
        "unit_price": 1200.00,
        "is_stock_item": true
      }
    ]
  }
  ```
- **Response (201 Created):**
  ```json
  {
    "id": 2,
    "status": "pending",
    "message": "Purchase request created successfully."
  }
  ```

### GET /purchase-requests/{id}
- **Description:** Retrieves a single purchase request by its ID. Access is restricted based on user role.
- **Response (200 OK):**
  ```json
  {
    "id": 1,
    "requestor": "user1",
    "status": "pending",
    "created_at": "2023-10-27T10:00:00Z",
    "items": [
      {
        "item_name": "Laptop",
        "quantity": 1,
        "unit_price": 1200.00,
        "is_stock_item": true,
        "total_price": 1440.00, // Includes VAT for stock items
        "vat_applied": 240.00
      }
    ]
  }
  ```

## Approvals

### POST /purchase-requests/{id}/approve
- **Description:** Approves a purchase request. (Approver role required)
- **Request Body:**
  ```json
  {
    "comments": "This purchase is approved."
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "status": "approved",
    "message": "Purchase request approved."
  }
  ```

### POST /purchase-requests/{id}/reject
- **Description:** Rejects a purchase request. (Approver role required)
- **Request Body:**
  ```json
  {
    "comments": "This purchase is not within the budget."
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "status": "rejected",
    "message": "Purchase request rejected."
  }
  ```

## Purchase Orders

### GET /purchase-orders
- **Description:** Retrieves a list of purchase orders. Access is restricted based on user role.
- **Response (200 OK):**
  ```json
  [
    {
      "id": 1,
      "po_number": "PO-2023-001",
      "purchase_request_id": 1,
      "created_at": "2023-10-27T12:00:00Z"
    }
  ]
  ```

### GET /purchase-orders/{id}
- **Description:** Retrieves a single purchase order by its ID.
- **Response (200 OK):**
  ```json
  {
    "id": 1,
    "po_number": "PO-2023-001",
    "purchase_request_id": 1,
    "created_at": "2023-10-27T12:00:00Z",
    "vendor_details": "To be added",
    "items": [
        // ... items from the original request
    ]
  }
  ```

## Admin (Admin role required)

### POST /admin/users
- **Description:** Creates a new user.
- **Request Body:**
  ```json
  {
    "username": "newuser",
    "password": "strongpassword",
    "email": "newuser@example.com",
    "role_id": 1, // ID of the role
    "department_id": 1 // ID of the department
  }
  ```

### PUT /admin/users/{id}
- **Description:** Updates a user's details.

### DELETE /admin/users/{id}
- **Description:** Deletes a user.

(Similar CRUD endpoints would exist for `entities` and `departments` under an `/admin` path)
