import os
import psycopg2
import psycopg2.extras
import bcrypt
import jwt
import datetime
from flask import Flask, request, jsonify
from functools import wraps

app = Flask(__name__)

# Configuration
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'your-secret-key')
app.config['DB_HOST'] = os.environ.get('DB_HOST', 'localhost')
app.config['DB_NAME'] = os.environ.get('DB_NAME', 'procurement')
app.config['DB_USER'] = os.environ.get('DB_USER', 'user')
app.config['DB_PASSWORD'] = os.environ.get('DB_PASSWORD', 'password')

# --- Database Connection ---
def get_db_connection():
    conn = psycopg2.connect(
        host=app.config['DB_HOST'],
        dbname=app.config['DB_NAME'],
        user=app.config['DB_USER'],
        password=app.config['DB_PASSWORD']
    )
    return conn

# Role mapping (assuming 1: admin, 2: approver, 3: requestor from default inserts)
# A better approach for larger apps would be to query this from the DB and cache it.
ROLE_MAP = {1: 'admin', 2: 'approver', 3: 'requestor'}

# --- Token Verification Decorator ---
def token_required(required_roles=None):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            token = None
            if 'Authorization' in request.headers:
                token = request.headers['Authorization'].split(" ")[1]

            if not token:
                return jsonify({'message': 'Token is missing!'}), 401

            try:
                data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
                user_role_id = data['role_id']
                user_role_name = ROLE_MAP.get(user_role_id)

                if required_roles and user_role_name not in required_roles:
                    return jsonify({'message': 'You do not have permission to perform this action!'}), 403

                current_user = {
                    'user_id': data['user_id'],
                    'role_id': user_role_id,
                    'role_name': user_role_name,
                    'department_id': data['department_id']
                }
            except Exception as e:
                return jsonify({'message': 'Token is invalid!', 'error': str(e)}), 401

            return f(current_user, *args, **kwargs)
        return decorated_function
    return decorator


# --- Authentication ---

@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data['username']
    password = data['password'].encode('utf-8')
    email = data['email']
    department_id = data['department_id']
    role_id = data['role_id']

    hashed_password = bcrypt.hashpw(password, bcrypt.gensalt())

    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO users (username, password_hash, email, department_id, role_id) VALUES (%s, %s, %s, %s, %s)",
            (username, hashed_password.decode('utf-8'), email, department_id, role_id)
        )
        conn.commit()
        return jsonify({'message': 'User registered successfully'}), 201
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()


@app.route('/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data['username']
    password = data['password'].encode('utf-8')

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, password_hash, role_id, department_id FROM users WHERE username = %s", (username,))
    user = cur.fetchone()
    cur.close()
    conn.close()

    if user and bcrypt.checkpw(password, user[1].encode('utf-8')):
        token = jwt.encode({
            'user_id': user[0],
            'role_id': user[2],
            'department_id': user[3],
            'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
        }, app.config['SECRET_KEY'], algorithm="HS256")
        return jsonify({'token': token})

    return jsonify({'message': 'Invalid credentials'}), 401


# --- Purchase Requests ---

@app.route('/purchase-requests', methods=['POST'])
@token_required(required_roles=['requestor'])
def create_purchase_request(current_user):
    data = request.get_json()
    items = data.get('items')

    if not items:
        return jsonify({'error': 'No items provided'}), 400

    conn = get_db_connection()
    cur = conn.cursor()
    try:
        # Create the purchase request
        cur.execute(
            "INSERT INTO purchase_requests (requestor_id) VALUES (%s) RETURNING id",
            (current_user['user_id'],)
        )
        pr_id = cur.fetchone()[0]

        # Add items to the purchase request
        for item in items:
            cur.execute(
                """
                INSERT INTO purchase_request_items
                (purchase_request_id, item_name, item_description, quantity, unit_price, is_stock_item)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (pr_id, item['item_name'], item.get('item_description'), item['quantity'], item['unit_price'], item['is_stock_item'])
            )

        conn.commit()
        return jsonify({'id': pr_id, 'message': 'Purchase request created successfully.'}), 201
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()


@app.route('/purchase-requests', methods=['GET'])
@token_required(required_roles=['admin', 'approver', 'requestor'])
def get_purchase_requests(current_user):
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)

    try:
        if current_user['role_name'] == 'admin':
            cur.execute("SELECT * FROM purchase_requests")
        elif current_user['role_name'] == 'approver':
            # This is a simplified logic. A real system might have a more complex
            # mapping of approvers to departments or entities.
            # Here, we assume an approver can see all requests in their department.
            cur.execute("""
                SELECT pr.* FROM purchase_requests pr
                JOIN users u ON pr.requestor_id = u.id
                WHERE u.department_id = %s
            """, (current_user['department_id'],))
        else: # requestor
            cur.execute("SELECT * FROM purchase_requests WHERE requestor_id = %s", (current_user['user_id'],))

        requests = [dict(row) for row in cur.fetchall()]
        return jsonify(requests)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()


# --- Approval Workflow ---

@app.route('/purchase-requests/<int:pr_id>/approve', methods=['POST'])
@token_required(required_roles=['approver'])
def approve_purchase_request(current_user, pr_id):
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        # 1. Update the purchase request status
        cur.execute(
            "UPDATE purchase_requests SET status = 'approved', updated_at = CURRENT_TIMESTAMP WHERE id = %s",
            (pr_id,)
        )

        # 2. Log the approval
        comments = request.get_json().get('comments', '')
        cur.execute(
            "INSERT INTO approvals (purchase_request_id, approver_id, status, comments) VALUES (%s, %s, 'approved', %s)",
            (pr_id, current_user['user_id'], comments)
        )

        # 3. Generate a Purchase Order (PO)
        po_number = f"PO-{pr_id}-{datetime.datetime.utcnow().strftime('%Y%m%d')}"
        cur.execute(
            "INSERT INTO purchase_orders (purchase_request_id, po_number) VALUES (%s, %s)",
            (pr_id, po_number)
        )

        conn.commit()
        return jsonify({'message': 'Purchase request approved and PO generated.', 'po_number': po_number})
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()


@app.route('/purchase-requests/<int:pr_id>/reject', methods=['POST'])
@token_required(required_roles=['approver'])
def reject_purchase_request(current_user, pr_id):
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        # 1. Update the purchase request status
        cur.execute(
            "UPDATE purchase_requests SET status = 'rejected', updated_at = CURRENT_TIMESTAMP WHERE id = %s",
            (pr_id,)
        )

        # 2. Log the rejection
        comments = request.get_json().get('comments', '')
        cur.execute(
            "INSERT INTO approvals (purchase_request_id, approver_id, status, comments) VALUES (%s, %s, 'rejected', %s)",
            (pr_id, current_user['user_id'], comments)
        )

        conn.commit()
        return jsonify({'message': 'Purchase request rejected.'})
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()


# --- Main and Test Routes ---
@app.route('/')
def hello_world():
    return 'Hello, World!'

@app.route('/db_test')
def db_test():
    try:
        conn = get_db_connection()
        conn.close()
        return "Database connection successful!"
    except Exception as e:
        return f"Database connection failed: {e}"

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
