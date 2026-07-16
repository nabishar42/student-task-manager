from flask import Flask, render_template, request, redirect, url_for
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Task

app = Flask(__name__)
app.config['SECRET_KEY'] = 'change-this-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tasks.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ---------------- AUTH ----------------

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            return render_template('register.html', error='Both fields are required')

        if User.query.filter_by(username=username).first():
            return render_template('register.html', error='Username already exists')

        new_user = User(
            username=username,
            password_hash=generate_password_hash(password)
        )
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('dashboard'))

        return render_template('login.html', error='Invalid username or password')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


# ---------------- DASHBOARD ----------------

@app.route('/')
@login_required
def dashboard():
    total = Task.query.filter_by(user_id=current_user.id).count()
    completed = Task.query.filter_by(user_id=current_user.id, status='Completed').count()
    pending = total - completed

    return render_template(
        'dashboard.html',
        total=total,
        completed=completed,
        pending=pending
    )


# ---------------- TASKS ----------------

@app.route('/tasks')
@login_required
def tasks_page():
    search = request.args.get('search', '').strip()

    query = Task.query.filter_by(user_id=current_user.id)
    if search:
        query = query.filter(Task.title.ilike(f'%{search}%'))

    tasks = query.order_by(Task.created_at.desc()).all()

    return render_template('tasks.html', tasks=tasks, search=search)


@app.route('/api/tasks', methods=['POST'])
@login_required
def create_task():
    title = request.form.get('title', '').strip()
    if not title:
        return redirect(url_for('tasks_page'))

    task = Task(
        title=title,
        description=request.form.get('description', '').strip(),
        category=request.form.get('category', '').strip() or 'General',
        user_id=current_user.id
    )
    db.session.add(task)
    db.session.commit()
    return redirect(url_for('tasks_page'))


@app.route('/api/tasks/<int:task_id>/update', methods=['POST'])
@login_required
def update_task(task_id):
    task = Task.query.get_or_404(task_id)

    if task.user_id != current_user.id:
        return "Unauthorized", 403

    task.status = request.form.get('status', task.status)
    db.session.commit()
    return redirect(url_for('tasks_page'))


@app.route('/api/tasks/<int:task_id>/delete', methods=['POST'])
@login_required
def delete_task(task_id):
    task = Task.query.get_or_404(task_id)

    if task.user_id != current_user.id:
        return "Unauthorized", 403

    db.session.delete(task)
    db.session.commit()
    return redirect(url_for('tasks_page'))


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)