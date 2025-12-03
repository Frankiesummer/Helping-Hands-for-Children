from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import os
from functools import wraps
import json
# Chart Part
from flask import jsonify
from sqlalchemy import func


app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///donation_site.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

from sqlalchemy import event
from sqlalchemy.engine import Engine

@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    role = db.Column(db.String(20), default='donor')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships with cascade delete-orphan
    donations_made = db.relationship('Transaction', foreign_keys='Transaction.donor_id', backref='donor', cascade="all, delete-orphan")
    donations_received = db.relationship('Transaction', foreign_keys='Transaction.recipient_id', backref='recipient', cascade="all, delete-orphan")
    inventory_items = db.relationship('InventoryItem', backref='donor', cascade="all, delete-orphan")
    ratings_given = db.relationship('Rating', foreign_keys='Rating.user_id', backref='user', cascade="all, delete-orphan")

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    recipient_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    transaction_type = db.Column(db.String(20), nullable=False)  # 'monetary' or 'item'
    item_name = db.Column(db.String(200))
    message = db.Column(db.Text)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='completed')
    
    # Relationship with cascade delete-orphan
    ratings = db.relationship('Rating', backref='transaction', cascade="all, delete-orphan")

class InventoryItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    condition = db.Column(db.String(20), nullable=False)
    description = db.Column(db.Text)
    donor_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_available = db.Column(db.Boolean, default=True)

class Rating(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transaction.id', ondelete='CASCADE'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)  # 1-5 stars
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    helpful = db.Column(db.Integer, default=0)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required.', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/')
def index():

    # Gender
    gender_data = db.session.query(User.gender, func.count(User.id)) \
        .group_by(User.gender).all()
    gender_chart = [{"label": gender, "value": count} for gender, count in gender_data]

    # Role
    role_data = db.session.query(User.role, func.count(User.id)) \
        .group_by(User.role).all()
    role_chart = [{"label": role, "value": count} for role, count in role_data]

    # Age Group
    age_groups = [
        ('0-18', 0, 18),
        ('19-30', 19, 30),
        ('31-50', 31, 50),
        ('51+', 51, 200)
    ]
    age_chart = []
    for label, min_age, max_age in age_groups:
        count = User.query.filter(User.age.between(min_age, max_age)).count()
        age_chart.append({"label": label, "value": count})


    recent_donations = Transaction.query.order_by(Transaction.date.desc()).limit(5).all()
    total_donations = db.session.query(db.func.sum(Transaction.amount)).scalar() or 0
    total_users = User.query.filter_by(is_active=True).count()
    return render_template('index.html', 
                        recent_donations=recent_donations,
                        total_donations=total_donations,
                        total_users=total_users,
                        genderChart=gender_chart,
                        roleChart=role_chart,
                        ageChart=age_chart)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        age = int(request.form['age'])
        gender = request.form['gender']
        role = request.form.get('role', 'donor')
        
        if User.query.filter_by(email=email).first():
            flash('Email already exists!', 'error')
            return render_template('register.html')
        
        user = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            age=age,
            gender=gender,
            role=role
        )
        
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful!', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        user = User.query.filter_by(email=email, is_active=True).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password!', 'error')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'admin':
        return redirect(url_for('admin_dashboard'))
    

    user_donations = Transaction.query.filter_by(donor_id=current_user.id).all()
    user_received = Transaction.query.filter_by(recipient_id=current_user.id).all()
    user_items = InventoryItem.query.filter_by(donor_id=current_user.id).all()
    
    return render_template('dashboard.html',
                         donations=user_donations,
                         received=user_received,
                         items=user_items)

@app.route('/profile')
@login_required
def profile():
    return render_template('profile.html')

@app.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    if request.method == 'POST':
        current_user.name = request.form['name']
        current_user.age = int(request.form['age'])
        current_user.gender = request.form['gender']
        
        # Check if email is being changed and if it's unique
        new_email = request.form['email']
        if new_email != current_user.email:
            if User.query.filter_by(email=new_email).first():
                flash('Email already exists!', 'error')
                return render_template('edit_profile.html')
            current_user.email = new_email
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('profile'))
    
    return render_template('edit_profile.html')

@app.route('/delete_profile', methods=['POST'])
@login_required
def delete_profile():
    # Soft delete - mark as inactive
    user = User.query.get(current_user.id)
    logout_user()
    db.session.delete(user)
    db.session.commit()
    flash('Your account and all related data have been permanently deleted.', 'info')
    return redirect(url_for('index'))

@app.route('/donate', methods=['GET', 'POST'])
@login_required
def donate():
    if request.method == 'POST':
        recipient_id = int(request.form['recipient_id'])
        # amount = float(request.form['amount'])
        amount = request.form.get('amount', 0)
        transaction_type = request.form['type']
        # item_name = (request.form['item_name'])
        item_name = request.form.get('item_name', '')
        message = request.form.get('message', '')
        

        transaction = Transaction(
            donor_id=current_user.id,
            recipient_id=recipient_id,
            amount=amount,
            transaction_type=transaction_type,
            item_name=item_name,
            message=message
        )
        
        
        db.session.add(transaction)
        db.session.commit()
        
        flash('Donation submitted successfully!', 'success')
        return redirect(url_for('dashboard'))
    
    
    recipients = User.query.filter_by(role='recipient', is_active=True).all()
    
    
    

    data = db.session.query(
        func.strftime('%Y-%m-%d', Transaction.date),  # 每天
        func.sum(Transaction.amount)
    ).filter(Transaction.transaction_type == 'monetary') \
     .group_by(func.strftime('%Y-%m-%d', Transaction.date)) \
     .order_by(func.strftime('%Y-%m-%d', Transaction.date)) \
     .all()

    chart_data = [{"label": date, "value": float(amount)} for date, amount in data]
    
    return render_template('donate.html', recipients=recipients, chart_data=chart_data)

@app.route('/inventory')
@login_required
def inventory():
    items = InventoryItem.query.filter_by(is_available=True).all()


    data = db.session.query(
        InventoryItem.category,
        func.sum(InventoryItem.quantity)
    ).filter(InventoryItem.is_available == True) \
     .group_by(InventoryItem.category) \
     .all()

    chart_data = [{"label": category, "value": quantity} for category, quantity in data]

    return render_template('inventory.html', items=items, chart_data=chart_data)

@app.route('/add_inventory', methods=['GET', 'POST'])
@login_required
def add_inventory():
    if request.method == 'POST':
        item = InventoryItem(
            name=request.form['name'],
            category=request.form['category'],
            quantity=int(request.form['quantity']),
            condition=request.form['condition'],
            description=request.form.get('description', ''),
            donor_id=current_user.id
        )
        
        db.session.add(item)
        db.session.commit()
        
        flash('Inventory item added successfully!', 'success')
        return redirect(url_for('inventory'))
    
    return render_template('add_inventory.html')

@app.route('/edit_inventory/<int:item_id>', methods=['GET', 'POST'])
@login_required
def edit_inventory(item_id):
    item = InventoryItem.query.get_or_404(item_id)
    
    if item.donor_id != current_user.id and current_user.role != 'admin':
        flash('Access denied!', 'error')
        return redirect(url_for('inventory'))
    
    if request.method == 'POST':
        item.name = request.form['name']
        item.category = request.form['category']
        item.quantity = int(request.form['quantity'])
        item.condition = request.form['condition']
        item.description = request.form.get('description', '')
        
        db.session.commit()
        flash('Inventory item updated successfully!', 'success')
        return redirect(url_for('inventory'))
    
    return render_template('edit_inventory.html', item=item)

@app.route('/delete_inventory/<int:item_id>', methods=['POST'])
@login_required
def delete_inventory(item_id):
    item = InventoryItem.query.get_or_404(item_id)
    
    if item.donor_id != current_user.id and current_user.role != 'admin':
        flash('Access denied!', 'error')
        return redirect(url_for('inventory'))
    
    db.session.delete(item)
    db.session.commit()
    flash('Inventory item deleted successfully!', 'success')
    return redirect(url_for('inventory'))

@app.route('/ratings')
@login_required
def ratings():
    user_ratings = Rating.query.filter_by(user_id=current_user.id).all()


    # 统计每个星级的数量
    data = db.session.query(
        Rating.rating,
        func.count(Rating.rating)
    ).group_by(Rating.rating).all()

    # 保证1-5星都显示，哪怕某个星级没有评分
    rating_counts = {i: 0 for i in range(1, 6)}
    for rating, count in data:
        rating_counts[rating] = count

    chart_data = [{"label": str(rating), "value": count} for rating, count in sorted(rating_counts.items())]


    return render_template('ratings.html', ratings=user_ratings, chart_data=chart_data)

@app.route('/add_rating/<int:transaction_id>', methods=['GET', 'POST'])
@login_required
def add_rating(transaction_id):
    transaction = Transaction.query.get_or_404(transaction_id)
    
    if transaction.recipient_id != current_user.id:
        flash('You can only rate donations you received!', 'error')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        rating = Rating(
            user_id=current_user.id,
            transaction_id=transaction_id,
            rating=int(request.form['rating']),
            comment=request.form.get('comment', '')
        )
        
        print("Form rating:", request.form['rating'])  # 看实际传什么
        print("All form:", request.form)  # 全部内容

        db.session.add(rating)
        db.session.commit()
        
        flash('Rating submitted successfully!', 'success')
        return redirect(url_for('ratings'))
    
    return render_template('add_rating.html', transaction=transaction)

@app.route('/view_ratings/<int:transaction_id>')
def view_ratings(transaction_id):
    transaction = Transaction.query.get_or_404(transaction_id)
    ratings = Rating.query.filter_by(transaction_id=transaction_id).all()
    avg_rating = db.session.query(db.func.avg(Rating.rating)).filter_by(transaction_id=transaction_id).scalar()
    
    return render_template('view_ratings.html', 
                         transaction=transaction, 
                         ratings=ratings, 
                         avg_rating=avg_rating)

# Admin Routes
@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    total_users = User.query.filter_by(is_active=True).count()
    total_transactions = Transaction.query.count()
    total_inventory = InventoryItem.query.filter_by(is_available=True).count()
    total_ratings = Rating.query.count()
    
    return render_template('admin/dashboard.html',
                         total_users=total_users,
                         total_transactions=total_transactions,
                         total_inventory=total_inventory,
                         total_ratings=total_ratings)

@app.route('/admin/users')
@login_required
@admin_required
def admin_users():
    users = User.query.filter_by(is_active=True).all()
    return render_template('admin/users.html', users=users)

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def admin_delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You cannot delete yourself!", "danger")
        return redirect(url_for('admin_users'))
    db.session.delete(user)
    db.session.commit()
    flash(f"User {user.name} deleted successfully!", "success")
    return redirect(url_for('admin_users'))

@app.route('/admin/transactions')
@login_required
@admin_required
def admin_transactions():
    transactions = Transaction.query.order_by(Transaction.date.desc()).all()
    return render_template('admin/transactions.html', transactions=transactions)

@app.route('/admin/edit_transaction/<int:transaction_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_edit_transaction(transaction_id):
    transaction = Transaction.query.get_or_404(transaction_id)
    
    if request.method == 'POST':
        transaction.amount = float(request.form['amount'])
        transaction.message = request.form.get('message', '')
        transaction.status = request.form['status']
        
        db.session.commit()
        flash('Transaction updated successfully!', 'success')
        return redirect(url_for('admin_transactions'))
    
    return render_template('admin/edit_transaction.html', transaction=transaction)

@app.route('/admin/delete_transaction/<int:transaction_id>', methods=['POST'])
@login_required
@admin_required
def admin_delete_transaction(transaction_id):
    transaction = Transaction.query.get_or_404(transaction_id)
    db.session.delete(transaction)
    db.session.commit()
    flash('Transaction deleted successfully!', 'success')
    return redirect(url_for('admin_transactions'))


# @app.route('/admin/edit_rating/<int:rating_id>', methods=['GET', 'POST'])
# @login_required
# @admin_required
# def admin_edit_rating(rating_id):
#     rating = Rating.query.get_or_404(rating_id)
#     if request.method == 'POST':
#         rating.rating = request.form['rating']
#         rating.comment = request.form['comment']
#         db.session.commit()
#         flash('Rating updated successfully!', 'success')
#         return redirect(url_for('admin_ratings'))
#     return render_template('admin/edit_ratings.html', rating=rating)


@app.route('/admin/edit_rating/<int:rating_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_edit_rating(rating_id):
    rating = Rating.query.get_or_404(rating_id)

    if request.method == 'POST':
        try:
            # 获取表单数据
            new_rating = int(request.form['rating'])
            new_comment = request.form.get('comment', '').strip()

            # 简单验证：评分必须在1-5之间
            if not (1 <= new_rating <= 5):
                flash('Rating must be between 1 and 5.', 'danger')
                return redirect(request.url)

            # 更新
            rating.rating = new_rating
            rating.comment = new_comment

            db.session.commit()
            flash('Rating updated successfully!', 'success')
            return redirect(url_for('rating_stats'))

        except ValueError:
            flash('Invalid input for rating.', 'danger')
            return redirect(request.url)

    return render_template('admin/edit_ratings.html', rating=rating)



@app.route('/admin/delete_rating/<int:rating_id>', methods=['POST'])
@login_required
@admin_required
def admin_delete_rating(rating_id):
    rating = Rating.query.get_or_404(rating_id)
    db.session.delete(rating)
    db.session.commit()
    flash('Rating deleted successfully!', 'success')
    return redirect(url_for('rating_stats'))  










# Statistics and Charts Routes
@app.route('/admin/user_stats')
@login_required
@admin_required
def user_stats():
    # Gender distribution
    gender_stats = db.session.query(
        User.gender, db.func.count(User.id)
    ).filter_by(is_active=True).group_by(User.gender).all()

    age_stats = db.session.query(
        db.case(
            (User.age < 18, 'Under 18'),
            (User.age < 30, '18-29'),
            (User.age < 50, '30-49'),
            (User.age >= 50, '50+')
        ).label('age_group'),
        db.func.count(User.id)
    ).filter_by(is_active=True).group_by('age_group').all()
    # Role distribution（新加）
    role_stats = db.session.query(
        User.role, db.func.count(User.id)
    ).filter_by(is_active=True).group_by(User.role).all()

    gender_data = [{'label': gender, 'value': count} for gender, count in gender_stats]
    age_data = [{'label': age_group, 'value': count} for age_group, count in age_stats]
    role_data = [{'label': role.title(), 'value': count} for role, count in role_stats]

    return render_template('admin/user_stats.html',
                           gender_data=gender_data,
                           age_data=age_data,
                           role_data=role_data)

@app.route('/admin/transaction_stats')
@login_required
@admin_required
def transaction_stats():
    # 统计每月交易数量和金额总和
    monthly_stats_vis = db.session.query(
        db.func.strftime('%Y-%m', Transaction.date).label('month'),
        db.func.count(Transaction.id).label('count'),
        db.func.coalesce(db.func.sum(Transaction.amount), 0).label('total')  # 防止None
    ).group_by('month').order_by('month').all()

    # 统计交易类型及数量
    type_stats_vis = db.session.query(
        Transaction.transaction_type,
        db.func.count(Transaction.id)
    ).group_by(Transaction.transaction_type).all()

    # 转换为前端容易使用的格式（list of dict）
    monthly_stats_vis = [
        {'label': month, 'count': count, 'total': total}
        for month, count, total in monthly_stats_vis
    ]

    type_stats_vis = [
        {'label': t_type, 'value': count}
        for t_type, count in type_stats_vis
    ]

    type_stats = db.session.query(
        Transaction.transaction_type,
        db.func.count(Transaction.id)
    ).group_by(Transaction.transaction_type).all()

    monthly_stats = db.session.query(
        db.func.strftime('%Y-%m', Transaction.date).label('month'),
        db.func.count(Transaction.id).label('count'),
        db.func.sum(Transaction.amount).label('total')
    ).group_by('month').order_by('month').all()

    return render_template('admin/transaction_stats.html',
                           type_stats = type_stats,
                           monthly_stats = monthly_stats,
                           monthly_stats_vis = monthly_stats_vis,
                           type_stats_vis = type_stats_vis)

@app.route('/admin/inventory_stats')
@login_required
@admin_required
def inventory_stats():
    # Category distribution
    category_stats = db.session.query(
        InventoryItem.category,
        db.func.count(InventoryItem.id),
        db.func.sum(InventoryItem.quantity)
    ).filter_by(is_available=True).group_by(InventoryItem.category).all()
    
    # Condition distribution
    condition_stats = db.session.query(
        InventoryItem.condition,
        db.func.count(InventoryItem.id)
    ).filter_by(is_available=True).group_by(InventoryItem.condition).all()
    

    # Category distribution（类别、物品数、总数量）
    category_stats_query = db.session.query(
        InventoryItem.category,
        db.func.count(InventoryItem.id),
        db.func.coalesce(db.func.sum(InventoryItem.quantity), 0)
    ).filter_by(is_available=True).group_by(InventoryItem.category).all()

    # Condition distribution（新旧程度、物品数）
    condition_stats_query = db.session.query(
        InventoryItem.condition,
        db.func.count(InventoryItem.id)
    ).filter_by(is_available=True).group_by(InventoryItem.condition).all()

    # 转成FusionCharts能用的格式
    category_stats_vis = [
        {'label': category, 'count': item_count, 'total_quantity': total_quantity}
        for category, item_count, total_quantity in category_stats_query
    ]

    condition_stats_vis = [
        {'label': condition, 'value': count}
        for condition, count in condition_stats_query
    ]


    return render_template('admin/inventory_stats.html',
                        category_stats=category_stats,
                        condition_stats=condition_stats,
                        category_stats_vis=category_stats_vis,
                        condition_stats_vis=condition_stats_vis
                        )

@app.route('/admin/rating_stats')
@login_required
@admin_required
def rating_stats():
    # Rating distribution
    rating_distribution = db.session.query(
        Rating.rating,
        db.func.count(Rating.id)
    ).group_by(Rating.rating).all()
    
    # Daily rating stats
    daily_stats = db.session.query(
        db.func.date(Rating.created_at).label('date'),
        db.func.count(Rating.id).label('count')
    ).group_by('date').order_by('date').limit(30).all()
    

    # Rating distribution - count of each rating (1-5)
    rating_distribution_vis = db.session.query(
        Rating.rating,
        db.func.count(Rating.id).label('count')
    ).group_by(Rating.rating).order_by(Rating.rating).all()
    
    # Ensure we have all ratings 1-5 even if count is 0
    rating_vis = []
    for i in range(1, 6):
        count = next((cnt for rt, cnt in rating_distribution_vis if rt == i), 0)
        rating_vis.append({'label': f"{i} Star", 'value': count})
    
    # Daily rating stats - last 30 days
    daily_stats_vis = db.session.query(
        db.func.date(Rating.created_at).label('date'),
        db.func.count(Rating.id).label('count'),
        db.func.round(db.func.avg(Rating.rating), 2).label('avg_rating')
    ).group_by(db.func.date(Rating.created_at)).order_by(db.func.date(Rating.created_at).desc()).limit(30).all()
    
    # Process daily stats - ensure proper date format and ordering
    daily_stats_sorted = sorted(daily_stats_vis, key=lambda x: x.date)
    daily_count_vis = []
    daily_avg_vis = []
    
    for stat in daily_stats_sorted:
        date_str = stat.date.strftime('%Y-%m-%d') if hasattr(stat.date, 'strftime') else stat.date
        daily_count_vis.append({'label': date_str, 'value': stat.count})
        daily_avg_vis.append({'label': date_str, 'value': float(stat.avg_rating) if stat.avg_rating else 0})


    all_ratings = Rating.query.all()


    return render_template('admin/rating_stats.html',
                        all_ratings=all_ratings,
                        rating_vis=rating_vis,
                        daily_count_vis=daily_count_vis,
                        daily_avg_vis=daily_avg_vis,
                        rating_distribution=rating_distribution,
                        daily_stats=daily_stats)







@app.route('/search_ratings', methods=['GET', 'POST'])
@login_required
def search_ratings():
    search_results = []
    ratings = []

    if request.method == 'POST':
        search_name = request.form.get('name_search')
        user_matches = User.query.filter(User.name.ilike(f"%{search_name}%")).all()

        selected_user_id = request.form.get('user_id')
        if selected_user_id:
            ratings = Rating.query.filter_by(user_id=selected_user_id).all()

        return render_template('search_ratings.html', search_results=user_matches, ratings=ratings)

    return render_template('search_ratings.html', search_results=search_results, ratings=ratings)









# # 批量插入数据
# from app import app, db, User, Transaction, InventoryItem, Rating
# from faker import Faker
# from datetime import datetime
# import random
# import pandas as pd

# fake = Faker()



# def create_users(n=40):
#     users = []
#     for _ in range(n):
#         user = User(
#             name=fake.name(),
#             email=fake.unique.email(),
#             password_hash=fake.sha256(),
#             age=random.randint(18, 65),
#             gender=random.choice(['male', 'female']),
#             role=random.choice(['donor', 'recipient']),
#             created_at=fake.date_time_this_decade(),
#             is_active=True
#         )
#         db.session.add(user)
#         users.append(user)
#     db.session.commit()
#     return users

# def create_inventory(users, n=40):
#     donors = [u for u in users if u.role == 'donor']
#     for _ in range(n):
#         donor = random.choice(donors)
#         item = InventoryItem(
#             name=fake.word().title(),
#             category=random.choice(['Clothing', 'Books', 'Toys', 'Electronics']),
#             quantity=random.randint(1, 10),
#             condition=random.choice(['New', 'Used - Like New', 'Used']),
#             description=fake.sentence(),
#             donor_id=donor.id,
#             created_at=fake.date_time_this_year(),
#             is_available=True
#         )
#         db.session.add(item)
#     db.session.commit()

# def create_transactions(users, n=60):
#     donors = [u for u in users if u.role == 'donor']
#     recipients = [u for u in users if u.role == 'recipient']
#     for _ in range(n):
#         donor = random.choice(donors)
#         recipient = random.choice(recipients)
#         tx = Transaction(
#             donor_id=donor.id,
#             recipient_id=recipient.id,
#             amount=round(random.uniform(10, 500), 2),
#             transaction_type=random.choice(['monetary', 'item']),
#             item_name=fake.word() if random.choice([True, False]) else None,
#             message=fake.sentence(),
#             date=fake.date_time_this_year(),
#             status=random.choice(['completed', 'pending'])
#         )
#         db.session.add(tx)
#     db.session.commit()

# def create_ratings(users, transactions, n=40):
#     raters = [u for u in users if u.role == 'donor']
#     for _ in range(n):
#         user = random.choice(raters)
#         transaction = random.choice(transactions)
#         rating = Rating(
#             user_id=user.id,
#             transaction_id=transaction.id,
#             rating=random.randint(1, 5),
#             comment=fake.sentence(),
#             created_at=fake.date_time_this_year(),
#             helpful=random.randint(0, 10)
#         )
#         db.session.add(rating)
#     db.session.commit()

# def export_users_to_excel():
#     users = User.query.all()
#     data = []
#     for u in users:
#         data.append({
#             'ID': u.id,
#             'Name': u.name,
#             'Email': u.email,
#             'Age': u.age,
#             'Gender': u.gender,
#             'Role': u.role,
#             'Created At': u.created_at.strftime('%Y-%m-%d %H:%M:%S'),
#             'Is Active': u.is_active
#         })
#     df = pd.DataFrame(data)
#     df.to_excel('users_export.xlsx', index=False)
#     print('Exported users to users_export.xlsx')









if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        
        # Create admin user if doesn't exist
        admin = User.query.filter_by(email='admin@example.com').first()
        if not admin:
            admin = User(
                name='Administrator',
                email='admin@example.com',
                password_hash=generate_password_hash('admin123'),
                age=30,
                gender='other',
                role='admin'
            )
            db.session.add(admin)
            db.session.commit()
    
        # # 批量插入数据  
        # print('Creating users...')
        # users = create_users()

        # print('Creating inventory items...')
        # create_inventory(users)

        # print('Creating transactions...')
        # create_transactions(users)

        # print('Fetching all transactions...')
        # transactions = Transaction.query.all()

        # print('Creating ratings...')
        # create_ratings(users, transactions)

        # print('Exporting users to Excel...')
        # export_users_to_excel()

        # print('All done!')

    app.run(debug=True)







