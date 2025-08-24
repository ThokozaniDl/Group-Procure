# This file will contain model-like classes for our data.
# These are not ORM models, but simple Python classes to represent our data structures.

class User:
    def __init__(self, id, username, email, role, department_id):
        self.id = id
        self.username = username
        self.email = email
        self.role = role
        self.department_id = department_id

class PurchaseRequest:
    def __init__(self, id, requestor_id, status, created_at, updated_at):
        self.id = id
        self.requestor_id = requestor_id
        self.status = status
        self.created_at = created_at
        self.updated_at = updated_at
        self.items = []

class PurchaseRequestItem:
    def __init__(self, id, item_name, quantity, unit_price, is_stock_item):
        self.id = id
        self.item_name = item_name
        self.quantity = quantity
        self.unit_price = unit_price
        self.is_stock_item = is_stock_item
