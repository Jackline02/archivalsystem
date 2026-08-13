from flask import Flask, render_template, request, redirect, url_for, jsonify, session
from flask_sqlalchemy import SQLAlchemy
# Import desc and asc for dynamic sorting
from sqlalchemy import desc, asc, or_, func
from models import db, User, Project
from forms import LoginForm, SignupForm
import webbrowser
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-super-secret-key-here'

# --- App Configuration ---
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize the database with the app
db.init_app(app)

# Create tables if they don't exist
with app.app_context():
    db.create_all()

# --- Utility Function ---
def get_project_by_id(project_id):
    """Fetches a project from the database by its ID."""
    return Project.query.get(project_id)

def extract_year_from_batch(batch_string):
    """Safely extracts the completion year from a batch string like 'YYYY-YYYY'."""
    if not batch_string:
        return 'N/A'
    parts = batch_string.split('-')
    # Return the second year (e.g., '2025' from '2024-2025')
    return parts[-1].strip() if len(parts) > 1 else batch_string.strip()

# --- Routes ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data, password=form.password.data).first()
        if user:
            session['logged_in'] = True
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', form=form, error='Invalid username or password.')
    return render_template('login.html', form=form)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    form = SignupForm()
    if form.validate_on_submit():
        new_user = User(username=form.username.data, password=form.password.data)
        db.session.add(new_user)
        db.session.commit()
        session['logged_in'] = True
        return redirect(url_for('dashboard'))
    return render_template('signup.html', form=form)

@app.route('/dashboard')
def dashboard():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    # Projects are loaded dynamically via JS for the table, but required here for template context
    return render_template('dashboard.html')

@app.route('/add_project', methods=['POST'])
def add_project():
    if not session.get('logged_in'):
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    
    data = request.json
    new_project = Project(
        reg_no=data['reg_no'],
        student_name=data['student_name'],
        student_class=data['student_class'],
        batch=data['batch'],
        semester=data['semester'],
        category=data['category'],
        title=data['title'],
        description=data['description'],
        guide_name=data['guide_name']
    )
    db.session.add(new_project)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Project added successfully!'})

@app.route('/get_projects', methods=['GET'])
def get_projects():
    if not session.get('logged_in'):
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    
    # 1. Get query parameters
    search_query = request.args.get('query', '').strip()
    sort_order = request.args.get('sort', 'desc') # Default: newest first
    
    # Start with the base query
    query = Project.query
    
    # 2. Apply Search Filtering (Filtering by search_query)
    if search_query:
        search_pattern = f'%{search_query}%'
        query = query.filter(
            or_(
                Project.title.ilike(search_pattern),
                Project.student_name.ilike(search_pattern),
                Project.category.ilike(search_pattern),
                Project.batch.ilike(search_pattern), # Allow searching by batch/year
                Project.reg_no.ilike(search_pattern) # Allow searching by reg_no
            )
        )
    
    # 3. Apply Sorting (Sorting by year/batch)
    # The 'batch' field stores the year information (e.g., '2024-2025').
    # Sorting lexicographically by the batch string is the practical way to sort by year here.
    sort_func = desc if sort_order == 'desc' else asc

    query = query.order_by(sort_func(Project.batch))
    
    # 4. Execute the final query
    projects = query.all()
    
    # 5. Format the results for JSON response
    projects_list = []
    for project in projects:
        # Extract the year for the front-end to display correctly
        project_year = extract_year_from_batch(project.batch)
        
        projects_list.append({
            'id': project.id,
            'reg_no': project.reg_no,
            'student_name': project.student_name,
            'student_class': project.student_class,
            'batch': project.batch,
            'semester': project.semester,
            'category': project.category,
            'title': project.title,
            'description': project.description,
            'guide_name': project.guide_name,
            'year': project_year # Included for display in the table
        })
    return jsonify(projects_list)

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('index'))

@app.route('/delete_project/<int:project_id>', methods=['DELETE'])
def delete_project(project_id):
    if not session.get('logged_in'):
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    try:
        project = Project.query.get(project_id)
        if not project:
            return jsonify({'success': False, 'message': 'Project not found'}), 404
        db.session.delete(project)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Project deleted successfully'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

# This is the dedicated view-only route
@app.route('/view_project/<int:project_id>')
def view_project(project_id):
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    
    project = get_project_by_id(project_id)
    if not project:
        return "Project not found", 404
        
    return render_template('view_project_details.html', project=project)

@app.route('/edit_project/<int:project_id>', methods=['GET', 'PUT'])
def edit_project_route(project_id):
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    
    project = get_project_by_id(project_id)
    if not project:
        return "Project not found", 404
    
    if request.method == 'GET':
        return render_template('edit_project.html', project=project)

    elif request.method == 'PUT':
        data = request.json
        project.reg_no = data['reg_no']
        project.student_name = data['student_name']
        project.student_class = data['student_class']
        project.batch = data['batch']
        project.semester = data['semester']
        project.category = data['category']
        project.title = data['title']
        project.description = data['description']
        
        project.guide_name = data['guide_name']
        
        db.session.commit()
        return jsonify({'success': True, 'message': 'Project updated successfully!'})
      
if __name__ == '__main__':
    url = "http://127.0.0.1:5000"
    
    # Check if the environment variable is set by Werkzeug for the main thread
    # This ensures webbrowser.open() only runs once in the parent process.
    if os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        webbrowser.open(url) 

    # START THE FLASK APP (This must remain outside the if-block)
    app.run(debug=True)